# Implementation · Component responsibilities

[Use cases](README.md) · [Decisions](decisions.md) · [Design](design.md) · [Test scenarios](tests.md)

**Candidate component model.** These are intended responsibilities for the rewrite. The deployed server still uses the [current architecture](../../pages/architecture.md). E1 and E2 exercise the same learning loop through separate local fixtures.

## Inside the pod


```json bmuml
{
  "type": "component",
  "title": "Dependencies during a simulation",
  "components": [
    { "id": "game", "modelId": "game", "name": "Game engine" },
    { "id": "learning", "modelId": "learning", "name": "Model and trainer" },
    { "id": "memory", "modelId": "memory", "name": "Replay memory" },
    { "id": "sidecar", "modelId": "sidecar", "name": "Persistence sidecar" },
    { "id": "storage", "modelId": "storage", "name": "MariaDB" },
    { "id": "events", "modelId": "events", "name": "ZeroMQ" }
  ],
  "relationships": [
    { "id": "link0", "source": "game", "target": "learning", "type": "dependency" },
    { "id": "link1", "source": "game", "target": "memory", "type": "dependency" },
    { "id": "link2", "source": "learning", "target": "memory", "type": "dependency" },
    { "id": "link3", "source": "game", "target": "sidecar", "type": "dependency" },
    { "id": "link4", "source": "sidecar", "target": "storage", "type": "dependency" },
    { "id": "link5", "source": "sidecar", "target": "events", "type": "dependency" }
  ]
}
```

An arrow means that a component uses the target. The engine and all three learning roles share a Python process. The trainer uses the model and replay object. A Unix domain socket carries measurements from the simulation to the sidecar. MariaDB and ZeroMQ serve different purposes. [See where components run](deployment.md).

## BMOps controller

| Responsibility | Implementation | Evidence |
| --- | --- | --- |
| Confirm owner authority | [Owner entry point](../../prototypes/e3/owner.py) and [BMOps adapter](../../prototypes/e3/interface/Pine.py) | Check the release, scoped offer, template, image and current revision. Start echoes the revision. Every attempt response must match the recorded binding. |
| Isolate database roles | [SSH transport](../../prototypes/e3/interface/Runner.py), [protocol](../../prototypes/e3/protocol.py) and [forced command](../../prototypes/e3/runner.py) | Only Sally calls BMOps. The Wintermute account fixes the role. A reply must match the request before the owner can advance. |
| Fence writes | [Session and gate](../../prototypes/e2/interface/PodDb.py) and [BMForge DbMgr](../../prototypes/interface/DbMgr.py) | Validate target and account, serialize writes with DBA closure and deny stale delivery after reconnect. |
| Recover an attempt | [Controller](../../prototypes/e3/activity/Controller.py) and [restart lookup](../../prototypes/e3/interface/AttemptDb.py) | Observe the original key after losing a start reply. Recover the bound UID after slot release. Preserve a draining companion and reconcile before retirement. |
| Verify compute and persistence | [Offline image](../../Containerfile), [DBA package](../../deploy/e3/README.md) and [comparison](../../prototypes/e3/compare.py) | Exercise the socket under separate user identities. Compare independent CPU trials and review the separate database privileges. |

## E2 execution path

| Responsibility | Owning artifact | Observable rule |
| --- | --- | --- |
| Validate and admit | [Admission](../../prototypes/e2/activity/Admission.py) and [comparison rules](../../prototypes/admission.py) | Verify explicit versions and a complete configuration, then return a match, a refusal or one committed reservation. |
| Establish authority | [ExecutionDb](../../prototypes/e2/interface/ExecutionDb.py) and [schema](../../prototypes/e2/execution.sql) | Lock the single slot before the history lookup. A claim binds one attempt number and worker identity. |
| Recover a binding | [ExecutionDb](../../prototypes/e2/interface/ExecutionDb.py) and [matches_pod](../../prototypes/e2/entity.py) | Record the namespace and UID under the active owner. Compare trusted metadata from the same cluster with a read-only lookup after restart. The [test](../../tests/test_e2_execution.py) supplies metadata. E3 also exercises the BMOps service against a simulated Kubernetes API. |
| Manage loss | [Local supervisor](../../prototypes/e2/activity/Supervisor.py) and [bound pod recovery](../../prototypes/e2/activity/PodRecovery.py) | Local execution requires confirmed process exit. In the pod model a trusted observer must confirm eviction for the exact UID. Recheck ownership after observation. |
| Run independent processes | [Learner](../../prototypes/e1/worker.py), [pod sidecar](../../prototypes/e2/activity/PodSidecar.py) and [TLS connection](../../prototypes/e2/interface/PodDb.py) | Wait for a matching binding. Send the resolved inputs once over the private socket. Validate each measurement, the final report and end of stream. A disconnect without a report leaves the controller to determine what happened. |
| Collect measurements | [Simulation callback](../../prototypes/e1/runtime.py), [private socket writer](../../prototypes/e1/worker.py) and [sidecar](../../prototypes/e2/activity/Sidecar.py) | One ordered record per epoch. Keep measurements in memory until the worker reports success. Publish progress independently. |
| Commit and retrieve | [Dataset checks](../../prototypes/e2/entity.py) and [database operations](../../prototypes/e2/interface/ExecutionDb.py) | Validate ordinals, measurement types and summary consistency. Save the result and finish the attempt under the current owner in one transaction. |

[Reproduce E2](tests.md#reproduce-e2) with the disposable database harness. The [local deployment](deployment.md#local-e2-boundary) uses the same code paths for short and long runs.

## E1 component interfaces

The [demonstration driver](../../prototypes/e1/demo.py) runs in a local test checkout. The [catalogue](UC-005.md#e1-catalogue) and [experiment activity](../../prototypes/e1/activity/Experiment.py) run outside the worker. The driver passes source, settings, pins and an optional [replay observation flag](UC-002.md#inspect-replay-batches) into the local worker. The flag stays out of the module configuration. On each validated batch the replay adapter calls the simulator to record counts before returning the same arrays to training. The [entry point](../../prototypes/e1/worker.py) prepares dependencies, loads each role and returns a report. The [runtime adapters](../../prototypes/e1/runtime.py) preserve the existing game loop.

| Boundary | Existing behaviour | E1 contract and check |
| --- | --- | --- |
| [Model](../../prototypes/e1/builtin/model.py) | A single decision supplies a two-dimensional sequence. | Add the batch dimension before calling the model. Check for one CPU float32 row of three values per sequence. |
| [Replay](../../prototypes/e1/builtin/replay.py) | The simulator sends a transition object. | Expose a mapping per move. Accept a null sample or verify five typed arrays and the action range. Count calls and usable batches. |
| [Training](../../prototypes/e1/builtin/training.py) | The existing trainer consumes a replay batch object. | Construct that object from the checked arrays, then accept a finite loss or null. A nested replay or model failure retains its originating role. |
| [Replacement](../../prototypes/e1/examples/recent_replay.py) | Built-in replay samples uniformly. | Keep the newest full windows up to the batch size. Clear the incomplete window at a game boundary. The model and trainer use the same versions in both trials. |

[The run comparison](tests.md#e1-replay-substitution) checks the adapters against the original simulator. [Deployment](deployment.md#local-e1-boundary) describes which isolation properties were exercised.

## From the current code to 4.x

| Existing responsibility | Proposed change | Evidence |
| --- | --- | --- |
| [Configuration and submission](../../snakelab/server/SimulationServer.py) | Split registration from execution. Match three explicit versions and reserve one slot instead of queuing work. | [UC-001](UC-001.md), [UC-005](UC-005.md), T01–T04 |
| [Game and learning loop](../../snakelab/server/Simulator.py) | Keep direct Python calls and numerical measurements. Drop historical game capture for this design. Send epoch results to the sidecar. | [UC-002](UC-002.md), T05, T07 |
| [Database operations](../../snakelab/database/SnakeDb.py) | Separate execution history from datasets. Replace per-episode result writes with one final transaction. | [Recovery](design.md#recovery), T04, T06 |
| [Frame telemetry](../../snakelab/zmq/FrameTelemetry.py) | Make viewing optional and keep delivery independent of committing results. | [UC-003](UC-003.md), T09 |
| Module catalogue | New role-specific version sequences and a separate rejection history. Bind original source and pins to immutable versions. | [UC-006](UC-006.md), T02, T08 |

## Delivery contract

A proposed socket protocol tags records with run ID, attempt and epoch number. Verify the full contiguous set before committing. Bound the in-memory buffer and measure backpressure. Missing required data prevents success. Live updates may be dropped. A pod restart cannot reconstruct a lost in-memory buffer.

The sidecar records what the simulation produced. Sharing a Python process allows supplied code to affect the game and scoring. Client review is necessary for experimental integrity. Isolation from the surrounding infrastructure remains a separate requirement.

## Mapping the proposed components

The component diagram focuses on the pod. The service also has responsibilities outside it. These assignments describe a proposed organization for review. They do not establish new executables or require one process per responsibility.

| Component | Design responsibilities | Depends on | Must remain independent of |
| --- | --- | --- | --- |
| Catalogue | Register, deduplicate, retrieve source and associate rejections | Isolated inspector and durable version history | Executing a simulation to validate registration |
| Admission | Match historical and active work, reserve the single slot | Catalogue, failure records and execution state | Live subscriber availability |
| Execution management | Claim, reconnect, retire and replace attempts | Durable owner record and BMOps workload lookup | A controller's in-memory list of runs |
| Simulation and sidecar | Produce measurements, validate completeness and submit one conditional completion | Pinned environment, local exchange and the authorized writer | Direct database writes from learning code |
| Retrieval | Fetch immutable data, diagnostics and attempt history | Committed result and operational records | Re-running selection or importing historical Python |

Two components touch the same completion boundary. Execution management owns who may finish. The sidecar submits the measurements under that authority. [The transaction](design.md#interfaces-and-ordering) must check both in one operation. [T06](tests.md#recovery-test-procedures) tests this boundary across components.

## Checking the current simulator

The [T07 experiment](../../scripts/check_epoch_prefix.py) calls [Simulator.run](../../snakelab/server/Simulator.py) in separate local processes. The existing simulator derives the game's seed from the master seed, the episode namespace and the ordinal. It uses the total budget to end the loop. The episode callback captures the fields a future sidecar would receive. [Comparison tests](../../tests/test_epoch_prefix.py) include a schedule that depends on the total budget and the [archived counterexample](analysis.md#evidence-from-identical-configurations).

The experiment bypasses admission to guarantee independent computation. [E2](tests.md#e2-results) exercises duplicate replies, worker replacement and atomic results locally. Repeat the checks on [the target deployment](deployment.md).

## The admission prototype

[Request.resolve and decide](../../prototypes/admission.py) exercise [UC-001](UC-001.md#duplicate-detection) on one supplied snapshot. They take a host-validated configuration, available versions by role, relevant historical records and the current slot. The [examples](../../tests/test_up_admission.py) supply those inputs. The model returns an existing ID or a decision about new work. No ID is allocated and no live service imports this code.

Sorted JSON in this experiment distinguishes booleans from integers and preserves array order. It also distinguishes integer and floating-point spellings after parsing. This is a prototype convention. Before committing a persistent key format, check the accepted numeric types of the client options. [T04](tests.md#inception-and-elaboration) still needs to demonstrate serialization and a lost acknowledgement.

## UC-002 reporting prototype

Follow the [reporting contract and container commands](../../docs/reporting.md).
The [writer](../../prototypes/reporting/interface/ReportDb.py) checks a
complete E1 archive or E2 history read and indexes the public evidence in
[MariaDB](../../prototypes/reporting/schema.sql). The MCP
[transport](../../prototypes/reporting/interface/Mcp.py) dispatches
discovery, contract, artifact and query requests to the
[reader](../../prototypes/reporting/interface/ReaderDb.py). Both roles
use the unchanged DbMgr. No client-specific KPI enters these tables.

[ActionPolicy](../../snakelab/nn/ActionPolicy.py) exposes the decision
already made for a move. [E1](../../prototypes/e1/runtime.py) records it
only for requested episodes. A random move can skip model evaluation.
The [rules](../../prototypes/reporting/rules.md) explain null suggestions,
the move limit, observation encoding and the two exploration paths.

## Automatic reporting

A [successful worker reply](../../deploy/reporting/worker.py) reaches the
[durable handoff](../../prototypes/reporting/queue.py) before the client.
The [consumer](../../prototypes/reporting/ingest.py) separates valid,
invalid and pending deliveries. ReportDb commits each projection in one
transaction. The [local listener](../../prototypes/reporting/interface/Listener.py)
gives each client its own MCP state and read-only connection. Follow the
[operating procedure](../../docs/reporting.md#persistent-development-instance)
for client commands and restart recovery.
