---
title: "Deployment · One disposable pod per attempt"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-deployment
permalink: /ver4.x/deployment/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

**Target architecture.** BMOps provides K3s and a MariaDB Galera endpoint. This describes the requested environment. The [local experiment]({{ '/ver4.x/implementation/' | relative_url }}#checking-the-current-simulator) exercises the existing CPU runtime outside this environment. [D-42–D-48 and D-70–D-75]({{ '/ver4.x/decisions/' | relative_url }}) define the execution and persistence boundaries.

## Target demonstration

**Scope for 4.x.** Use [bmops.json](https://github.com/NadimGhaznavi/snake-lab/blob/main/bmops.json) with the `snakelab4/dev` owner role. Leave Snake Lab 3.x and the running Ax3l 5.x experiment alone. Never run the native upgrade or reuse their credentials or research data for this demonstration.

**Owner check.** Use the [history-aware owner procedure](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md#owner-operation) with the standing grant after the [DBA handoff](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/e3/README.md). Registration, control and persistence have separate identities. The learner has no database delivery.

On 27 December 2026 UTC the owner verified protocol 1 discovery and inventory. Event 200 reserved `bmdevsnakelab4` and event 206 recorded it as ready. BMOps verified the TLS login after revoking temporary vault creation rights. The database was empty at handoff. Review the release migration separately. Keep the recorded enrollment and check its latest state before requesting any change. [BMOps issue #12][bmops-lca] tracks the remaining managed checks. A database inspection verifies the BMOps login path. Delivery and recovery through the managed endpoint remain open.

**Umbu publication · 27 December 2026 UTC.** The owner matched request 337 to verified event 373 for [v4.0.3][umbu-release]. Its combined owner and database process would require a Kerberos ticket in each database account. The [split placement](#runtime-placement) requires a fresh verified application release for the trial.

**Earlier discovery.** With Maple 0.5.0 the manifest, catalog, detailed status and inventory agreed on the 4.x development enrollment. The database and credential both showed ready at event 206. Publication and workload history were empty. The catalog offered registry publication, activation submission and progress, and deployment or rollback for prepared workloads. It exposed no per-attempt start, observation or retirement operation.

**Quince publication · 27 December 2026 UTC.** [Request 326][quince-1] entered publication at event 329 and replication at 332. At 07:20 UTC event **335** verified [v4.0.2][quince-2]. [BMOps iteration 54][quince-3] reports identical copies on Wintermute and Neuromancer. The owner's history and inventory agreed on the [commit and digest](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/quince-release.json). This supersedes the publication status in the earlier [local rehearsal](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/e3-pine.json).

**Quince preflight · 27 December 2026 UTC.** The clean Quince checkout matched the tag and passed all eight input checks for that tag. [Pine][bmops-attempt] 0.6.0 reported protocol 1 and ready enrollment 206. The catalog omitted the attempt service. The [owner procedure](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md) stopped before submission with `Missing snakelab4/dev offer for start-attempt` (exit 2). No managed registration, migration or pod ran.

[quadrans-release]: https://github.com/NadimGhaznavi/snake-lab/tree/v4.0.6
[umbu-release]: https://github.com/NadimGhaznavi/snake-lab/tree/v4.0.3
[quince-1]: https://github.com/NadimGhaznavi/bmops/issues/12#issuecomment-8114332522
[quince-2]: https://github.com/NadimGhaznavi/snake-lab/tree/v4.0.2
[quince-3]: https://github.com/NadimGhaznavi/bmops/blob/dabadf3fa129ecf8ed4aa11793558034ec813751df9f4e8aa707024d0df4c980/docs/up/UC-033.md#iteration-54--publish-quince
[bmops-lca]: https://github.com/NadimGhaznavi/bmops/issues/12
[bmops-attempt]: https://github.com/NadimGhaznavi/bmops/issues/12#issuecomment-8111150699

1. **Establish scope.** With the assigned role, verify protocol 1, application, environment and operations in the catalog. Reconcile inventory, existing enrollment and the approved workload path. Confirm an isolated database, migration owner, verified image digests and an authorized management channel.
2. **T03 · Inspect the running boundary.** Record the pod namespace, UID, container image identities and effective limits. Verify the learner can use the shared Unix socket and cannot access the sidecar's credential mount, workload tokens or unauthorized destinations. Test with reviewed modules. Distinguish an assigned resource limit from infrastructure loss.
3. **T04 and T06a · Reconnect.** Use the trusted provider's namespace and UID when binding a disposable attempt. Restart the controller at epoch 400. Reconcile the current binding and committed state before taking any action. A missing observation, changed UID or unknown health keeps recovery pending. An independent reader must see no partial dataset.
4. **T05 and T06b–f · Recover.** Exercise a known client error, then confirmed eviction in a separate run. Observe a new UID and a restart at epoch one under the original simulation ID. Reject late writes. Interrupt only the demonstration connection on each side of commit. Confirm the sidecar survives normal learner exit, and independently verify the result through the assigned Galera endpoint. Exercise the operator-only recovery path.
5. **T07 · Measure.** Repeat the 1,000, 1,500 and fresh 1,000 runs. Preserve all ten fields, runtime versions, actual CPU and memory limits, worker and sidecar peaks, startup and final commit timings. Compare against [local observations]({{ '/ver4.x/tests/' | relative_url }}#galera-demonstration). Retain diagnostics before managed cleanup of the test resources.

**Delivery gap.** The [independent processes]({{ '/ver4.x/tests/' | relative_url }}#sidecar-rehearsal) now exercise the socket protocol, commit after learner exit and connect with verified TLS in a private fixture. For K3s, check the running containers against the verified digest and confirm their identities through the approved runtime. Exercise this boundary with actual workload credentials and the assigned endpoint.

## Attempt handoff

| Responsibility | Contract for the managed demonstration |
| --- | --- |
| Controller | Recover a start by simulation ID and attempt number after a lost reply. Bind the observed namespace and UID once. Only the controller can authorize a replacement. Disable automatic container and workload retries. Retire by UID. |
| Learner | Run the [worker](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/worker.py) with `--pod`. Mount a fresh `/feed` read-only, with group access to the socket. Supply no database credentials or service account token. Verify effective egress for this container even though the two containers share a pod network. |
| Persistence sidecar | Run [the companion](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/pod.py) with the trusted attempt identity. Give it write access to the socket volume and read access to a separate, private credential directory. Preserve its lifetime through the final commit. |
| Migration owner | Review [catalogue](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/catalogue.sql) and [execution](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/execution.sql) together against an empty, isolated database. Keep schema creation and module registration separate from sidecar access. |
| Operator | Verify the digest and template, delivery ownership and permissions, current reads after reconnect, container termination reasons, enforceable limits and cleanup. Confirm that replaying the original key returns the reserved pod after an interrupted start. |

The [local fixture](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_pod_attempt.py) uses temporary accounts. The companion can read modules and pod bindings, read and update the slot, runs and attempts, and read and insert results. The [connection adapter](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/PodDb.py) expects direct private files named `value` and `ca.pem` with mode `0400` in a directory owned by the sidecar user. Verify the actual delivery format before activation.

## Local E2 boundary

The [client harness](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_live.py) submits to an independent database connection. A separate [sidecar process](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/e2_sidecar.py) opens its own connection to the disposable MariaDB instance. The worker receives a read-only mount of a temporary directory containing one Unix socket. Its private network, package installation area and cleared environment follow the E1 setup. The worker never receives the database socket. The sidecar observes the worker exit before committing success and publishes completion only after confirmation.

For the recovery exercise the harness terminates its own test sidecar after a live epoch. The supervisor waits for exit, rechecks ownership and starts a fresh attempt if eligible. [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) also exercises lost commit replies. The trial allows 900 seconds for the worker to accommodate 1,500 epochs. This is a local test limit.

A Linux process handle demonstrates local ownership. A production controller still needs to verify a K3s workload identity, distinguish an isolated controller from a dead pod, confirm authoritative reads on Galera and validate operator access. The local test assumes available infrastructure under D-73.

## Local E1 boundary

The [test launcher](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/run-database-tests.py) creates a disposable MariaDB instance. Only the test host connects to its Unix socket. Each parse, inspection and execution starts a separate [Bubblewrap worker](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/interface/LocalWorker.py) on Linux. Read-only mounts expose Python, system libraries, the project virtual environment, application sources and E1 code. The worker starts with a cleared environment, private temporary storage and separate network and process namespaces. Optional wheels come from a read-only directory. Package installation uses no index.

[The checks](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e1_runtime.py) place a synthetic credential in the parent environment and a marker in host temporary storage. Inspection and execution must see neither. The execution worker must also start without the marker left by inspection. A failed launch blocks that operation. The host has no fallback that imports supplied code.

The 60-second timeout and 8 MiB file limit protect this short local exercise. These are fixture limits only. The tests run reviewed examples. They cannot establish safe execution of arbitrary hostile code, enforce production quotas or prove K3s isolation. R3 stays open for the target pod, network policy, package supply and sidecar credential boundary. [D-48]({{ '/ver4.x/decisions/' | relative_url }}#execution-and-evidence) still applies inside the game process.

## Runtime placement


<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "deployment", "title": "K3s execution and durable storage", "nodes": [{"id": "service", "modelId": "service", "name": "Sally"}, {"id": "checker", "modelId": "checker", "name": "Wintermute"}, {"id": "pine", "modelId": "pine", "name": "BMOps Spruce"}, {"id": "pod", "modelId": "pod", "name": "K3s attempt pod"}, {"id": "storage", "modelId": "storage", "name": "MariaDB Galera"}], "artifacts": [{"id": "catalogue", "modelId": "catalogue", "name": "Owner CLI"}, {"id": "loader", "modelId": "loader", "name": "Registrar"}, {"id": "controller", "modelId": "controller", "name": "Controller runner"}, {"id": "learning", "modelId": "learning", "name": "Learner"}, {"id": "sidecar", "modelId": "sidecar", "name": "Persistence"}, {"id": "records", "modelId": "records", "name": "Run database"}], "relationships": [{"id": "link0", "source": "service", "target": "checker", "type": "communication"}, {"id": "link1", "source": "service", "target": "pine", "type": "communication"}, {"id": "link4", "source": "pine", "target": "pod", "type": "communication"}, {"id": "link2", "source": "checker", "target": "storage", "type": "communication"}, {"id": "link3", "source": "pod", "target": "storage", "type": "communication"}, {"id": "place0", "source": "service", "target": "catalogue", "type": "deploy"}, {"id": "place1", "source": "checker", "target": "loader", "type": "deploy"}, {"id": "place5", "source": "checker", "target": "controller", "type": "deploy"}, {"id": "place2", "source": "pod", "target": "learning", "type": "deploy"}, {"id": "place3", "source": "pod", "target": "sidecar", "type": "deploy"}, {"id": "place4", "source": "storage", "target": "records", "type": "deploy"}]}</script>

The [owner on Sally](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/owner.py) authenticates to Spruce. Only the [forced commands on Wintermute](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/runner.py) can use the registrar and controller database identities. Isolated registration checks discard their state. BMOps manages each fresh pod. Its two containers run different commands from a single verified image digest. Only its persistence sidecar receives database credentials. The simulation container holds neither database credentials nor cluster administration rights.

## Result flow

[![The simulation sends epoch records over a Unix socket. The sidecar buffers them in memory, publishes live telemetry and commits the complete dataset to Galera once.]({{ '/pages/images/attempt-flow.svg' | relative_url }})]({{ '/pages/images/attempt-flow.svg' | relative_url }})

The two containers share a socket volume. No results pass through a database staging table. Completion notifications follow a confirmed commit. Losing a live update has no effect on the dataset. Read the [completion sequence]({{ '/ver4.x/uc-002/' | relative_url }}#when-the-data-becomes-visible) or [open the editable diagram](https://github.com/NadimGhaznavi/snake-lab/blob/main/diagrams/attempt-flow.en.svg).

## Services requested from BMOps

| Service | Required behaviour | Demonstration |
| --- | --- | --- |
| K3s execution | Provision and identify a pod per attempt, enforce resource limits, allow status lookup and retire obsolete attempts. | Reconnect to a healthy worker after a service restart. Distinguish eviction from exceeding an assigned limit. |
| Isolated registration and packages | Inspect one file and its dependencies outside the service. Provide a working baseline and a controlled way to obtain pinned dependencies for the disposable runtime. | No import of submitted code by the server. No state from registration in the run. Record the resolved versions. |
| Durable storage | Provide a highly available Galera endpoint, credential delivery, consistent recovery reads and restoration. | Fail a connection during commit and verify one authoritative result. Keep the buffer across a dropped connection. |
| Access and operations | Restrict management operations, protect configuration and source, expose diagnostics and support operator recovery. | Verify access boundaries and prevent a client resume from clearing a system halt. |

## Failure boundaries

**Platform assumption (D-73).** Galera, FreeIPA and K3s are available. Site outages and restoration of those services are outside Snake Lab’s scope.

The [recovery design]({{ '/ver4.x/design/' | relative_url }}#reconciling-an-uncertain-outcome) depends on the observations below. This is a list of evidence to obtain from a representative environment, not a claim about an existing K3s or Galera installation.

| Failure | What may still exist | Evidence needed before action |
| --- | --- | --- |
| Server restart | A healthy pod, its buffer and a durable owner record | Match simulation, attempt and pod identity. A reused pod name alone cannot establish identity. |
| Game process ends normally | A live sidecar persisting data | Confirm the complete epoch set and final commit before cleanup. The pod lifecycle must allow the sidecar to finish. |
| Sidecar or pod lost | Operational history and possibly a completed transaction | Resolve the commit first. If the buffer is lost and no result exists, restart only after revoking the old attempt. |
| Connection lost during commit | A complete volatile buffer or a transaction whose outcome is unknown | Demonstrate how to obtain an authoritative answer after connectivity returns. Preserve the pod while possible. |
| ZeroMQ subscriber lost | An unaffected attempt and any committed observations | Reconnect by ID. No worker recovery is required. |

**Limit of the design.** A live buffer can outlast a dropped connection. It cannot outlast destruction of the pod. If both failures coincide, D-17 permits fresh computation under the same ID once the outcome is known. [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) separates these cases.

## Delivery and recovery rehearsal

Record the service and container revisions with the target environment. Submit baseline A then replacement B through an independent client. Lose a completion notification, reconnect and read both. Rehearse a service rollout with an active pod and verify that it keeps its attempt identity. Restore retained data and check source, configuration and measurements. Record failure evidence before removing disposable resources. See [T03, T06, T07 and T10]({{ '/ver4.x/tests/' | relative_url }}).

## Operator recovery scenario

**Goal.** Restore the ability to accept work without discarding a recoverable experiment. The operator intervenes after execution retries are exhausted. The following realization is proposed for D-20. Client controls remain separate.

| Step | Responsible party | Required observation |
| --- | --- | --- |
| Contain | Snake Lab | Close admission. Expose the cause, simulation ID and last known attempt where possible. Keep a healthy result buffer alive. |
| Reconcile | Snake Lab | Resolve the [commit outcome]({{ '/ver4.x/design/' | relative_url }}#reconciling-an-uncertain-outcome) and check actual pod identity. Distinguish a committed run, a surviving buffer, a healthy worker and confirmed loss. |
| Authorize recovery | Operator | Review the cause and proposed action. Authorize recovery through a controlled management path. An ordinary client cannot grant this authority. |
| Confirm | Snake Lab | Record the intervention, outcome and current owner. Resume admissible work only when the prior slot is known to be free. If a worker continues, keep its slot reserved. |

**Scope.** If the operator addresses Snake Lab directly, model that exchange as an operator goal. If the operator works solely through BMOps, document the managed signal crossing the Snake Lab boundary. Do not equate either path with [resuming a paused game]({{ '/ver4.x/uc-004/' | relative_url }}#operator-recovery). Verify the halt in [T06f]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures).

## Reporting processes

The simulation worker, report importer and MCP reader are separate
processes. The worker never receives database credentials. The importer
can append to a dedicated MariaDB schema. The reader communicates over
stdio with an authorized client and has read-only access to that schema.
The [Neuromancer installation](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/reporting/README.md) runs MariaDB,
the importer and the listener as three non-root processes in separate
containers. A systemd socket launches the trusted relay and an isolated
worker. SSH provides the client boundary. MariaDB uses a private Unix
socket. Database files, role settings, pending reports, accepted archives
and rejected evidence survive container replacement. Local systemd units
are enabled at boot and check database readiness before starting consumers.

The designer authorized a host-local development installation outside
BMOps. This leaves the managed E3 scope, native server and older clients
unchanged. See [automatic reporting acceptance]({{ '/ver4.x/tests/' | relative_url }}#automatic-reporting-acceptance).

### Quadrans on Neuromancer

On 2 January 2027 at 00:59 UTC the host-local installer replaced the
development image with [v4.0.6][quadrans-release]
at commit `7461fa41342b74d08bcbdc2e3c5c410b0f4079ff`. The importer and
MCP listener both reported 4.0.6 Quadrans. Their running image and the
worker's configured image matched the tested OCI image ID
`sha256:02fab7eb4e48ccc962f3dfe5e63170857d619043e9800931768f735ecf1f6c57`.

The worker was idle and the queue had no pending files. The installer
reused the pinned MariaDB image, schema, data and role files. All three
services and the worker socket were active and enabled after the restart.
The previous application image and a root-only database and queue backup
remain on the host. The [upgrade check]({{ '/ver4.x/tests/' | relative_url }}#quadrans-upgrade) covers
client reconnection after a planned interruption. Keep the existing
[update procedure](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/reporting/README.md#install-or-update)
for compatible application changes.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/deployment.md)
