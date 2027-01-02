"""Read the development reporting totals through SSH and MCP. No DB credentials."""

import json
import subprocess


def request(method, **params):
    return dict(jsonrpc="2.0", method=method, params=params)


def main():
    messages = [
        request("initialize", protocolVersion="2025-06-18", capabilities={},
                clientInfo=dict(name="report-check", version="1")) | {"id": 1},
        request("notifications/initialized"),
        request("tools/list") | {"id": 2},
        request("tools/call", name="query", arguments=dict(sql=(
            "SELECT s.simulation_id, s.master_seed, s.epochs, COUNT(*) AS recorded, "
            "MAX(e.score) AS peak, SUM(e.steps) AS moves FROM simulations s "
            "JOIN episodes e USING(simulation_id) "
            "GROUP BY s.simulation_id, s.master_seed, s.epochs ORDER BY s.simulation_id"
        ))) | {"id": 3},
    ]
    result = subprocess.run(["ssh", "-T", "-o", "BatchMode=yes", "neuromancer", "snakelab4-mcp"],
                            input="".join(json.dumps(m) + "\n" for m in messages),
                            text=True, stdout=subprocess.PIPE, check=True, timeout=30)
    replies = [json.loads(line) for line in result.stdout.splitlines()]
    if [item.get("id") for item in replies] != [1, 2, 3]:
        raise RuntimeError("Incomplete reporting session")
    hello, tools, answer = [item["result"] for item in replies]
    if (hello["protocolVersion"] != "2025-06-18" or answer["isError"]
            or "query" not in {tool["name"] for tool in tools["tools"]}):
        raise RuntimeError("Reporting tool unavailable")
    data = json.loads(answer["content"][0]["text"])
    if any(row["epochs"] != row["recorded"] for row in data["rows"]):
        raise RuntimeError("Incomplete simulation")
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
