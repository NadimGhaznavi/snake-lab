"""The MCP process has a dedicated SELECT-only connection, never a writer."""

import re

from prototypes.interface.DbMgr import DbMgr

TABLES = ("simulations", "episodes", "moves", "replay_batches", "artifacts")
# Reserve comments, session state, administrative namespaces and side effects.
# Database grants, transaction mode and an isolated reporting schema enforce access.
FORBIDDEN = re.compile(
    r"[@;#\\\x00]|/\*|--|\b(?:mysql|sys|information_schema|performance_schema|"
    r"sleep|benchmark|get_lock|release_lock|release_all_locks|load_file|into|"
    r"procedure|for\s+update|lock|nextval|setval|master_pos_wait|master_gtid_wait)\b", re.I)
LITERAL = re.compile(r"'(?:[^']|'')*'|`(?:[^`]|``)*`")


def read_statement(sql: str) -> str:
    sql = sql.strip().removesuffix(";")
    if not re.match(r"(?i)(select|with)\b", sql) or FORBIDDEN.search(sql):
        raise ValueError("Use a single read-only SELECT or WITH on the published tables")
    # Keep nested SELECTs inside the server's outer page limit. Backslash escapes
    # are excluded above. SQL strings use doubled single quotes.
    outside = LITERAL.sub(" ", sql)
    depth = 0
    for char in outside:
        if char in "'\"`":
            raise ValueError("Use single-quoted strings and backtick identifiers")
        depth += (char == "(") - (char == ")")
        if depth < 0:
            break
    if depth:
        raise ValueError("Unbalanced parentheses")
    return sql


class ReaderDb:
    def __init__(self, db: DbMgr, database: str):
        self.db = db
        if not re.fullmatch("[a-z0-9]+", database):
            raise ValueError("Use a dedicated alphanumeric reporting schema")
        required = f"GRANT SELECT ON `{database}`.* TO "
        grants = [next(iter(row.values())) for row in db.query("SHOW GRANTS")]
        if (not any(g.startswith(required) for g in grants)
                or any(not g.startswith(("GRANT USAGE ON *.* TO ", required))
                       or "WITH GRANT OPTION" in g for g in grants)):
            raise ValueError("MCP requires a dedicated reporting SELECT account")
        db.execute("SET SESSION max_statement_time=4, max_recursive_iterations=1000")
        db.query("SELECT simulation_id FROM simulations LIMIT 1")

    def describe(self, table: str) -> list[dict]:
        if table not in TABLES:
            raise ValueError("Unknown reporting table")
        return self.db.query(
            "SELECT column_name AS name, column_type AS type, is_nullable AS nullable, column_key AS key_type "
            "FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=%s "
            "ORDER BY ordinal_position", (table,))

    def query(self, sql: str, limit: int = 100, offset: int = 0) -> dict:
        statement = read_statement(sql)
        if not (type(limit) is int and 1 <= limit <= 1000 and type(offset) is int and offset >= 0):
            raise ValueError("Invalid page bounds")
        with self.db.transaction(read_only=True):
            rows = self.db.query("SELECT * FROM (" + statement.replace("%", "%%") +
                                 ") AS page LIMIT %s OFFSET %s", (limit + 1, offset))
        return {"rows": rows[:limit], "next_offset": offset + limit if len(rows) > limit else None}

    def artifact(self, simulation_id: str, part: int = 0) -> dict:
        rows = self.db.query("SELECT part,content FROM artifacts WHERE simulation_id=%s AND part>=%s "
                             "ORDER BY part LIMIT 2", (simulation_id, part))
        if not rows:
            raise ValueError("Missing report or part")
        return dict(content=rows[0]["content"], next_part=rows[1]["part"] if len(rows) > 1 else None)
