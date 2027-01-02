# Snake Lab 4.x reporting

[UC-002](up/UC-002.md#search-simulation-history) · [Container](container.md) · [Schema](../prototypes/reporting/schema.sql) · [Rules](../prototypes/reporting/rules.md)

The reporting prototype accepts published simulation evidence, indexes it
in MariaDB and answers MCP calls over stdio. Clients can ask their own
questions across simulations. Each instance exposes **one authorized
dataset** to everyone permitted to launch that reader. There is no HTTP
listener, client identity negotiation, per-row authorization or live feed.

## Persistent development instance

On Neuromancer, the database, importer and reader run continuously in
three network-disabled containers. A private socket activates one isolated
worker at a time. The authorized SSH account reaches the service through
two commands. Neither requires a database credential on the client.

| Purpose | Command | Input and output |
| --- | --- | --- |
| MCP stdio | `ssh -T neuromancer snakelab4-mcp` | One MCP session. Use command `ssh` and arguments `["-T","neuromancer","snakelab4-mcp"]` |
| E1 worker | `ssh -T neuromancer snakelab4-worker` | One E1 parse, inspect or run JSON request on stdin, then EOF. One JSON reply on stdout |

For unattended use add `-o BatchMode=yes` to SSH. These are development
commands for the assigned account. No public port or new authentication
service is exposed. The worker takes the same request as
[worker.py](../prototypes/e1/worker.py), with an 8 MiB request limit.
Successful runs return an additional simulation_id. Archive only results
from authorized simulation inputs. Do not send service credentials or
provider prompts. The launcher records source digests, resolved settings
and worker evidence. It never mounts the report queue or database in the
learner. Sessions using the earlier disposable launchers remain independent.

### How results arrive

The [trusted relay](../deploy/reporting/worker.py) writes the result to a
temporary file, flushes it, atomically queues the completed record and
syncs the directory before returning the ID. The [importer](../prototypes/reporting/ingest.py)
checks for work every two seconds. A successful handoff confirms durable
receipt. Query availability follows the database transaction. Reconnect
and query by ID if the first read precedes indexing. Do not resubmit a
simulation to retry a read. A new E1 execution receives a new ID.

Other local runners can supply the trusted `report_directory` argument
to Experiment or Sidecar, pointing at the pending directory of their own
instance. Sidecar confirms completion against the authoritative E2 record
before enqueueing. It preserves public attempt timing. The local E1 driver
skips a second handoff when the remote launcher has already issued an ID.
Managed E3 and existing 3.x services do not write to this host-local queue.
If an E2 process fails before handoff, recover the complete committed
history using the same simulation ID.

### Operations

Use the [host-local installation procedure](../deploy/reporting/README.md).
For service status on Neuromancer run

```sh
systemctl is-enabled snakelab4-report@{db,ingest,mcp}.service snakelab4-worker.socket
systemctl is-active snakelab4-report@{db,ingest,mcp}.service snakelab4-worker.socket
sudo journalctl -u snakelab4-report@ingest -n 20
```

The database and queue are under `/var/lib/snakelab4-report`. Pending
files survive outages. Committed deliveries move to queue/archive. The
filename contains the ID and report digest. Redelivery verifies identity.
Inspect queue/rejected for malformed or conflicting deliveries. Preserve
rejected records for diagnosis. Do not edit the original or reuse an ID
for changed evidence. The queue ignores unfinished .stage- files. If an
acknowledgement is lost after commit, the next pass recognizes the digest.
The reader has no write permissions.

## Separate the three roles

The learner receives no database connection. The importer receives only
a writer account with SELECT and INSERT on the reporting schema. The MCP
process receives only a reader with SELECT on that schema. Use an isolated
reporting instance with no other applications, private tables, routines or
client data. Use an alphanumeric lowercase schema name. Keep client access
to the process separate from operator access to its host and socket.
The SQL checks and timeouts supplement these boundaries.

For a disposable rehearsal, create an empty private, socket-only MariaDB
instance. As its administrator, create the database with CHARACTER SET
utf8mb4 COLLATE utf8mb4_unicode_ci and apply [schema.sql](../prototypes/reporting/schema.sql)
once. Give the two dedicated accounts their respective grants. Keep the
schema outside the image. Delivery to a managed database would require
separate DBA review and verified TLS. This CLI accepts a local socket only.

Mount one role-specific JSON file at /connection.json, owned by the runtime
user or root with mode 0400. Its only fields are unix_socket, database,
user and password. Use /socket/db.sock for the in-container socket path.
Mount just the socket directory, never a database data directory. Keep
both credential files out of source control, image inputs and command lines.

## Run an isolated development image manually

Build the pinned project image as described in [the runbook](container.md).
The following Bash example uses its immutable local image ID in IMAGE.
Set SOCKET_DIR, WRITER_FILE and READER_FILE to absolute private paths.
Use a separate process for each role.

```bash
report_container() {
    local file=$1
    shift
    podman run --rm -i --pull=never --network=none --read-only \
        --userns=keep-id:uid=65532,gid=65532 --user=65532:65532 \
        --cap-drop=all --security-opt=no-new-privileges \
        --sysctl='net.ipv4.ping_group_range=65532 65532' \
        --pids-limit=64 --memory=512m --cpus=1 \
        -v "$SOCKET_DIR:/socket:ro" -v "$file:/connection.json:ro" \
        "$IMAGE" -B -m prototypes.reporting --connection /connection.json "$@"
}
report_container "$WRITER_FILE" load "$SIMULATION_ID" < "$REPORT_FILE"
report_container "$READER_FILE" serve
```

The final command is the MCP client's stdio subprocess. Give the client
only that invocation through an operator-controlled launcher. A local
installation can also launch `venv/bin/python -B -m prototypes.reporting
--connection /absolute/reader.json serve` from the checkout. Do not use a
TTY. The process exits on EOF. It never starts or retries a simulation.

## Supply evidence

Use a full successful E2 history read with the matching simulation ID,
or a local E1 envelope containing the resolved request and result. For
E1, assign a stable archive identifier because E1 issues no durable ID.
Use lowercase letters, digits, dots, underscores and hyphens with a letter
or digit first, up to 128 characters. Import only evidence approved for
the dataset. Additional archive fields are readable. Never include keys,
tokens, private logs or unrelated conversations.

The [importer](../prototypes/reporting/interface/ReportDb.py) checks
completion, ordered epochs, summaries and optional traces. It retains
public attempt timing and drops internal attempt diagnostics. The
returned SHA-256 covers canonical JSON with sorted keys and compact
separators. Reimporting identical evidence succeeds without duplicates.
A conflicting ID, incomplete dataset or failed transaction cannot
replace prior evidence. If a write reply is lost, resubmit the same
record under the same identifier. E2 history remains authoritative.
Use manual load only for historical reports and recovery. The installed worker queues successful results automatically.

### Record selected moves

Pass `trace_episodes=[1, 5]` to E1 `Experiment.run` to observe episodes
1 and 5 of a run with at least five epochs. The default collects no moves.
This option and `observe_replay=True` are independent of the configuration.
Trace collection keeps the same policy calls, random draws and training.
The E1 local namespace worker has an 8 MiB output limit. Select episodes
within its capacity. The managed streaming path does not capture traces.
Older reports retain their original evidence. A new traced run has its own
identity and cannot establish the exact moves of an old one.

## Discover and read

The [server](../prototypes/reporting/interface/Mcp.py) supports
[MCP initialization](https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle),
[stdio](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports)
and [tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)
at revision 2025-06-18. After initialization, use tools/list for the
current argument schemas and tools/call for execution.

| Tool | Available evidence |
| --- | --- |
| list_tables | Public reporting relations |
| describe_table | Fields, types, nullability and key information for a table |
| simulation_contract | Current E1 movement, observation, history, action and reporting semantics |
| query | One MariaDB SELECT or WITH over the reporting dataset |
| read_artifact | Canonical JSON by simulation_id and zero-based part. Concatenate content until next_part is null |

Results use JSON text except for the human-readable contract. Queries
can join, aggregate, filter, extract JSON fields and use window functions.
Name result columns uniquely. Use single quotes for strings and doubled
quotes for embedded apostrophes. Session variables, comments, system
schemas, backslash escapes and administrative operations are excluded.
Server policy limits each statement to four seconds. The default page
size is 100 rows, maximum 1,000. Use stable ordering with limit and offset
and follow next_offset. Narrow a response over 500,000 characters. Exact
SQL decimal values are strings. Check isError before consuming a result.
A missing measurement differs from a real zero.

For example, the following query works without a client-specific metric.

```sql
SELECT s.simulation_id, s.master_seed, e.outcome, COUNT(*) AS games,
       MAX(e.score) AS peak, AVG(e.steps) AS mean_steps
FROM simulations s JOIN episodes e USING (simulation_id)
WHERE e.epsilon_injections = 0 AND e.epsilon_nice_injections = 0
GROUP BY s.simulation_id, s.master_seed, e.outcome
ORDER BY s.simulation_id, e.outcome
```

To inspect one episode, first check episodes.traced. Join moves on
simulation_id and episode, then order by step. If the flag is zero, the
actions were never recorded. A null model_action on an observed move
means ordinary exploration skipped inference. The recorded action_source
distinguishes that case from a model suggestion changed by EpsilonNice.
