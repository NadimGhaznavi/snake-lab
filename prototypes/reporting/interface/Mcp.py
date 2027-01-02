"""Read-only MCP tools over newline-delimited JSON-RPC on stdio."""

import json
from pathlib import Path

import pymysql

from prototypes.reporting.interface.ReaderDb import ReaderDb, TABLES

VERSION = "2025-06-18"
RULES = Path(__file__).parents[1].joinpath("rules.md").read_text()
TEXT = dict(type="string", minLength=1)
OFFSET = dict(type="integer", minimum=0)


def tool(name, description, properties=None, required=()):
    schema = dict(type="object", properties=properties or {}, required=list(required), additionalProperties=False)
    return dict(name=name, description=description, inputSchema=schema, annotations=dict(readOnlyHint=True))


TOOLS = {
    t["name"]: t for t in [
        tool("list_tables", "Discover reporting tables. Join on simulation_id and episode where applicable."),
        tool("describe_table", "List fields, SQL types, nullability and keys.", {"table": TEXT}, ["table"]),
        tool("simulation_contract", "Game rules, move budget, observation layout, actions and trace semantics."),
        tool("query", "Read MariaDB SELECT or WITH. Use unique column names, single quotes and ORDER BY for "
             "stable paging. Default 100 rows. Check episodes.traced before querying moves. "
             "Exact decimal aggregates are strings.",
             dict(sql=TEXT, limit=dict(type="integer", minimum=1, maximum=1000), offset=OFFSET), ["sql"]),
        tool("read_artifact", "Read canonical simulation JSON including original metadata. Concatenate parts "
             "from zero until next_part is null.", dict(simulation_id=TEXT, part=OFFSET), ["simulation_id"]),
    ]
}


def validate(name, args):
    if not isinstance(name, str) or name not in TOOLS or not isinstance(args, dict):
        raise ValueError("Expected a known tool and an arguments object")
    schema = TOOLS[name]["inputSchema"]
    fields = schema["properties"]
    if args.keys() - fields.keys() or set(schema["required"]) - args.keys():
        raise ValueError("Unexpected or missing arguments")
    for key, value in args.items():
        spec = fields[key]
        if spec["type"] == "integer":
            if type(value) is not int or value < spec["minimum"] or value > spec.get("maximum", value):
                raise ValueError(f"Invalid {key}")
        elif not isinstance(value, str) or not value:
            raise ValueError(f"Invalid {key}")


def call(reader: ReaderDb, name, args):
    dispatch = dict(list_tables=lambda: TABLES, simulation_contract=lambda: RULES,
                    describe_table=reader.describe, query=reader.query, read_artifact=reader.artifact)
    try:
        value = dispatch[name](**args)
        text = value if isinstance(value, str) else json.dumps(value, default=str, allow_nan=False)
        if len(text) > 500000:
            raise ValueError("Page too large. Request fewer rows or narrower columns.")
        return dict(content=[dict(type="text", text=text)], isError=False)
    except (ValueError, pymysql.MySQLError) as exc:
        # Permission and connection errors can identify the runtime account.
        if isinstance(exc, ValueError):
            message = str(exc)
        elif exc.args[0] in (1052, 1054, 1060, 1064, 1146, 1969):
            message = str(exc.args[1])
        else:
            message = f"Reporting query unavailable or refused ({exc.args[0]})"
        return dict(content=[dict(type="text", text=message)], isError=True)


class Mcp:
    def __init__(self, reader: ReaderDb):
        self.reader = reader
        self.state = "new"

    def respond(self, line: str):
        reply = {"jsonrpc": "2.0", "id": None}

        def error(code, message):
            return reply | {"error": dict(code=code, message=message)}

        try:
            req = json.loads(line)
        except (ValueError, RecursionError):
            return error(-32700, "Invalid JSON")
        if (not isinstance(req, dict) or req.get("jsonrpc") != "2.0"
                or not isinstance(req.get("method"), str)):
            return error(-32600, "Invalid request")
        method, params = req["method"], req.get("params", {})
        if "id" not in req:
            if method == "notifications/initialized" and self.state == "starting":
                self.state = "ready"
            return None
        if type(req["id"]) not in (int, str):
            return error(-32600, "Invalid request id")
        reply["id"] = req["id"]
        if not isinstance(params, dict):
            return error(-32602, "Expected parameters object")
        if method == "ping":
            result = {}
        elif method == "initialize" and self.state == "new":
            if (not isinstance(params.get("protocolVersion"), str)
                    or not isinstance(params.get("capabilities"), dict)
                    or not isinstance(params.get("clientInfo"), dict)):
                return error(-32602, "Missing client initialization fields")
            self.state = "starting"
            result = dict(protocolVersion=VERSION, capabilities=dict(tools={}),
                          serverInfo=dict(name="snake-lab-reporting", version="1.0.0"))
        elif self.state != "ready":
            return error(-32002, "Initialize the MCP session first")
        elif method == "tools/list":
            result = dict(tools=list(TOOLS.values()))
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments", {})
            try:
                validate(name, args)
            except ValueError as exc:
                return error(-32602, str(exc))
            result = call(self.reader, name, args)
        else:
            return error(-32601, "Unknown method")
        return reply | {"result": result}
