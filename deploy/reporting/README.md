# Neuromancer development reporting

[UC-002](../../docs/up/UC-002.md#automatic-ingestion) · [Client and recovery guide](../../docs/reporting.md) · [Acceptance](../../docs/up/tests.md#neuromancer-result)

This is the owner-authorized host-local development installation. It uses
a dedicated MariaDB container, two instances of the Snake Lab image and
a systemd socket for disposable E1 workers. No registry publication,
managed database, activation or change to the native service is involved.

## Access

Use the existing authorized SSH identity on Neuromancer. The MCP launcher
passes stdio over a private Unix socket. For a client that takes an
executable and arguments, use the following configuration.

```json
{
  "command": "ssh",
  "args": ["-T", "-o", "BatchMode=yes", "neuromancer", "snakelab4-mcp"]
}
```

For E1, use `ssh -T neuromancer snakelab4-worker`. Send one worker
request, close stdin and read one JSON reply. Only the run operation
can enqueue a report. The caller still owns module registration and
settings resolution. The worker accepts a single request at a time.
On Neuromancer the learner uses logical CPUs 1–11 with an 11-CPU quota.
The relay sets `SNAKELAB_TORCH_THREADS` to 11. Workers without that
environment setting still use one PyTorch computation thread. Check the
returned `torch_threads` value separately from `interop_threads`.
The listener gives each MCP connection a fresh read-only session with
a five-minute idle timeout. Both commands require the approved SSH
account. Root privileges are only required for administration.

## Install or update

Prerequisites are systemd, Podman, Python 3, socat, the existing development
SSH account and local storage on Neuromancer. Reserve host IDs 65531 and
65532. The installer checks that neither is an existing host user. The
database maps image user mysql to 65531 because the default image UID
belongs to another application on the host. The MCP socket grants group
access to the development account's primary group. For the worker socket
the installer resolves the numeric owner before boot. Keep all other
users out of these identities.

Build the project Containerfile from reviewed sources on the build host.
Use the project's digest-pinned Python base and hashed wheel lock.
Load the resulting OCI archive into Neuromancer's system Podman storage
over the authenticated SSH channel. Obtain the MariaDB image by its
[digest](database.image). Keep both image IDs for rollback. Never point
the installer at a mutable tag. Use a private, root-owned staging directory
containing deploy/reporting, scripts/services and the reporting schema
and queue module in their original project paths. Run from its root.

```bash
sudo podman pull "$(cat deploy/reporting/database.image)"
sudo bash deploy/reporting/install.sh "$APP_IMAGE_ID"
```

On first use the installer creates a fresh database and restricted role
files. MariaDB has no TCP listener. Its own container uses local socket
authentication for the one-time schema setup. The importer receives
SELECT and INSERT. The MCP reader receives SELECT only. No role file or
mount enters the learner. During startup MariaDB adopts the default
enforcing container profile and then sets no-new-privileges before
executing the server. Setting the flag before that transition caused
AppArmor to deny the database's internal shutdown signals on this host.

The installer refuses an interrupted initialization. Preserve the data,
inspect the database service journal and review the setup before further
action. Never reset the directory to retry an installation. Subsequent
runs reuse the database and credentials and restart only this stack.
Use this path for application-only updates with the same database image
and compatible schema. A schema or database release change requires
its own migration and backup plan.

A full installation sets both `application.id` and `worker.id` in
`/usr/local/lib/snakelab4-report` to the same tested image. For an isolated
worker update, wait for the socket to have zero connections, save the
current `worker.py` and image ID, then replace `worker.id` followed by
`worker.py` with atomic renames as root. On first upgrade from 4.0.6
the previous relay reads `application.id`. Leave that
file alone. Each new connection starts the relay afresh. Restore the
previous pair if the isolated worker check fails.

## Verify and operate

Inspect the enabled units, observe the grants and run the client check.
The first development image with durable ingestion has local image ID
`sha256:59bc9d6a3e14466c6e0013e62858cc648d258e5243f8f520e36327441d98f9f2`.

```bash
systemctl is-enabled snakelab4-report@{db,ingest,mcp}.service snakelab4-worker.socket
systemctl is-active snakelab4-report@{db,ingest,mcp}.service snakelab4-worker.socket
sudo podman ps --filter name=snakelab4-report
sudo journalctl -u snakelab4-report@ingest.service -n 20
```

For a planned restart wait for the current worker to finish. The commands
below stop acceptance before closing consumers and start MariaDB first.

```sh
sudo /usr/local/lib/snakelab4-report/services stop
sudo /usr/local/lib/snakelab4-report/services start
```

From the development workstation, run `python3 -B deploy/reporting/check.py`.
It uses the actual client boundary to inspect reporting totals without
writing data. The three original archives have 4,500 episodes. Seed
90422001 is a separate single-episode availability check with 61 moves.
Count the archived simulations separately when verifying scored runs.

State lives under /var/lib/snakelab4-report. Preserve database data,
queue and private connection files through updates. Protect backups like
the live data. The deployment has no automated off-host backup. For
recovery copy an intact archived envelope into pending under a new unique
filename using an atomic rename on the same filesystem with owner 65532
and mode 0600. The importer compares canonical report digests before
accepting redelivery. Never place a partial file under a .json name.
Do not remove the original from archive during recovery.
