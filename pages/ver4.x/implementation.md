---
title: "Implementation · Component responsibilities"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-implementation
permalink: /ver4.x/implementation/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

**Candidate component model.** These are intended responsibilities for the rewrite. The deployed server still uses the [current architecture]({{ '/pages/architecture/' | relative_url }}). E1 and E2 exercise the same learning loop through separate local fixtures.

## Inside the pod


<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "component", "title": "Dependencies during a simulation", "components": [{"id": "game", "modelId": "game", "name": "Game engine"}, {"id": "learning", "modelId": "learning", "name": "Model and trainer"}, {"id": "memory", "modelId": "memory", "name": "Replay memory"}, {"id": "sidecar", "modelId": "sidecar", "name": "Persistence sidecar"}, {"id": "storage", "modelId": "storage", "name": "MariaDB"}, {"id": "events", "modelId": "events", "name": "ZeroMQ"}], "relationships": [{"id": "link0", "source": "game", "target": "learning", "type": "dependency"}, {"id": "link1", "source": "game", "target": "memory", "type": "dependency"}, {"id": "link2", "source": "learning", "target": "memory", "type": "dependency"}, {"id": "link3", "source": "game", "target": "sidecar", "type": "dependency"}, {"id": "link4", "source": "sidecar", "target": "storage", "type": "dependency"}, {"id": "link5", "source": "sidecar", "target": "events", "type": "dependency"}]}</script>

An arrow means that a component uses the target. The engine and all three learning roles share a Python process. The trainer uses the model and replay object. A Unix domain socket carries measurements from the simulation to the sidecar. MariaDB and ZeroMQ serve different purposes. [See where components run]({{ '/ver4.x/deployment/' | relative_url }}).

## BMOps controller

| Responsibility | Implementation | Evidence |
| --- | --- | --- |
| Confirm owner authority | [Owner entry point](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/owner.py) and [BMOps adapter](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/interface/Pine.py) | Check the release, scoped offer, template, image and current revision. Start echoes the revision. Every attempt response must match the recorded binding. |
| Isolate database roles | [SSH transport](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/interface/Runner.py), [protocol](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/protocol.py) and [forced command](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/runner.py) | Only Sally calls BMOps. The Wintermute account fixes the role. A reply must match the request before the owner can advance. |
| Fence writes | [Session and gate](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/PodDb.py) and [BMForge DbMgr](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/interface/DbMgr.py) | Validate target and account, serialize writes with DBA closure and deny stale delivery after reconnect. |
| Recover an attempt | [Controller](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/activity/Controller.py) and [restart lookup](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/interface/AttemptDb.py) | Observe the original key after losing a start reply. Recover the bound UID after slot release. Preserve a draining companion and reconcile before retirement. |
| Verify compute and persistence | [Offline image](https://github.com/NadimGhaznavi/snake-lab/blob/main/Containerfile), [DBA package](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/e3/README.md) and [comparison](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/compare.py) | Exercise the socket under separate user identities. Compare independent CPU trials and review the separate database privileges. |

## E2 execution path

| Responsibility | Owning artifact | Observable rule |
| --- | --- | --- |
| Validate and admit | [Admission](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/activity/Admission.py) and [comparison rules](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/admission.py) | Verify explicit versions and a complete configuration, then return a match, a refusal or one committed reservation. |
| Establish authority | [ExecutionDb](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/ExecutionDb.py) and [schema](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/execution.sql) | Lock the single slot before the history lookup. A claim binds one attempt number and worker identity. |
| Recover a binding | [ExecutionDb](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/ExecutionDb.py) and [matches_pod](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/entity.py) | Record the namespace and UID under the active owner. Compare trusted metadata from the same cluster with a read-only lookup after restart. The [test](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py) supplies metadata. E3 also exercises the BMOps service against a simulated Kubernetes API. |
| Manage loss | [Local supervisor](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/activity/Supervisor.py) and [bound pod recovery](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/activity/PodRecovery.py) | Local execution requires confirmed process exit. In the pod model a trusted observer must confirm eviction for the exact UID. Recheck ownership after observation. |
| Run independent processes | [Learner](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/worker.py), [pod sidecar](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/activity/PodSidecar.py) and [TLS connection](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/PodDb.py) | Wait for a matching binding. Send the resolved inputs once over the private socket. Validate each measurement, the final report and end of stream. A disconnect without a report leaves the controller to determine what happened. |
| Collect measurements | [Simulation callback](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/runtime.py), [private socket writer](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/worker.py) and [sidecar](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/activity/Sidecar.py) | One ordered record per epoch. Keep measurements in memory until the worker reports success. Publish progress independently. |
| Commit and retrieve | [Dataset checks](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/entity.py) and [database operations](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/interface/ExecutionDb.py) | Validate ordinals, measurement types and summary consistency. Save the result and finish the attempt under the current owner in one transaction. |

[Reproduce E2]({{ '/ver4.x/tests/' | relative_url }}#reproduce-e2) with the disposable database harness. The [local deployment]({{ '/ver4.x/deployment/' | relative_url }}#local-e2-boundary) uses the same code paths for short and long runs.

## E1 component interfaces

The [demonstration driver](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/demo.py) runs in a local test checkout. The [catalogue]({{ '/ver4.x/uc-005/' | relative_url }}#e1-catalogue) and [experiment activity](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/activity/Experiment.py) run outside the worker. The driver passes source, settings, pins and an optional [replay observation flag]({{ '/ver4.x/uc-002/' | relative_url }}#inspect-replay-batches) into the local worker. The flag stays out of the module configuration. On each validated batch the replay adapter calls the simulator to record counts before returning the same arrays to training. The [entry point](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/worker.py) prepares dependencies, loads each role and returns a report. The [runtime adapters](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/runtime.py) preserve the existing game loop.

| Boundary | Existing behaviour | E1 contract and check |
| --- | --- | --- |
| [Model](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/builtin/model.py) | A single decision supplies a two-dimensional sequence. | Add the batch dimension before calling the model. Check for one CPU float32 row of three values per sequence. |
| [Replay](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/builtin/replay.py) | The simulator sends a transition object. | Expose a mapping per move. Accept a null sample or verify five typed arrays and the action range. Count calls and usable batches. |
| [Training](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/builtin/training.py) | The existing trainer consumes a replay batch object. | Construct that object from the checked arrays, then accept a finite loss or null. A nested replay or model failure retains its originating role. |
| [Replacement](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/examples/recent_replay.py) | Built-in replay samples uniformly. | Keep the newest full windows up to the batch size. Clear the incomplete window at a game boundary. The model and trainer use the same versions in both trials. |

[The run comparison]({{ '/ver4.x/tests/' | relative_url }}#e1-replay-substitution) checks the adapters against the original simulator. [Deployment]({{ '/ver4.x/deployment/' | relative_url }}#local-e1-boundary) describes which isolation properties were exercised.

## From the current code to 4.x

| Existing responsibility | Proposed change | Evidence |
| --- | --- | --- |
| [Configuration and submission](https://github.com/NadimGhaznavi/snake-lab/blob/main/snakelab/server/SimulationServer.py) | Split registration from execution. Match three explicit versions and reserve one slot instead of queuing work. | [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}), [UC-005]({{ '/ver4.x/uc-005/' | relative_url }}), T01–T04 |
| [Game and learning loop](https://github.com/NadimGhaznavi/snake-lab/blob/main/snakelab/server/Simulator.py) | Keep direct Python calls and numerical measurements. Drop historical game capture for this design. Send epoch results to the sidecar. | [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}), T05, T07 |
| [Database operations](https://github.com/NadimGhaznavi/snake-lab/blob/main/snakelab/database/SnakeDb.py) | Separate execution history from datasets. Replace per-episode result writes with one final transaction. | [Recovery]({{ '/ver4.x/design/' | relative_url }}#recovery), T04, T06 |
| [Frame telemetry](https://github.com/NadimGhaznavi/snake-lab/blob/main/snakelab/zmq/FrameTelemetry.py) | Make viewing optional and keep delivery independent of committing results. | [UC-003]({{ '/ver4.x/uc-003/' | relative_url }}), T09 |
| Module catalogue | New role-specific version sequences and a separate rejection history. Bind original source and pins to immutable versions. | [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}), T02, T08 |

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

Two components touch the same completion boundary. Execution management owns who may finish. The sidecar submits the measurements under that authority. [The transaction]({{ '/ver4.x/design/' | relative_url }}#interfaces-and-ordering) must check both in one operation. [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) tests this boundary across components.

## Checking the current simulator

The [T07 experiment](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check_epoch_prefix.py) calls [Simulator.run](https://github.com/NadimGhaznavi/snake-lab/blob/main/snakelab/server/Simulator.py) in separate local processes. The existing simulator derives the game's seed from the master seed, the episode namespace and the ordinal. It uses the total budget to end the loop. The episode callback captures the fields a future sidecar would receive. [Comparison tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_epoch_prefix.py) include a schedule that depends on the total budget and the [archived counterexample]({{ '/ver4.x/analysis/' | relative_url }}#evidence-from-identical-configurations).

The experiment bypasses admission to guarantee independent computation. [E2]({{ '/ver4.x/tests/' | relative_url }}#e2-results) exercises duplicate replies, worker replacement and atomic results locally. Repeat the checks on [the target deployment]({{ '/ver4.x/deployment/' | relative_url }}).

## The admission prototype

[Request.resolve and decide](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/admission.py) exercise [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}#duplicate-detection) on one supplied snapshot. They take a host-validated configuration, available versions by role, relevant historical records and the current slot. The [examples](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_up_admission.py) supply those inputs. The model returns an existing ID or a decision about new work. No ID is allocated and no live service imports this code.

Sorted JSON in this experiment distinguishes booleans from integers and preserves array order. It also distinguishes integer and floating-point spellings after parsing. This is a prototype convention. Before committing a persistent key format, check the accepted numeric types of the client options. [T04]({{ '/ver4.x/tests/' | relative_url }}#inception-and-elaboration) still needs to demonstrate serialization and a lost acknowledgement.

## UC-002 reporting prototype

Follow the [reporting contract and container commands](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/reporting.md).
The [writer](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/interface/ReportDb.py) checks a
complete E1 archive or E2 history read and indexes the public evidence in
[MariaDB](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/schema.sql). The MCP
[transport](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/interface/Mcp.py) dispatches
discovery, contract, artifact and query requests to the
[reader](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/interface/ReaderDb.py). Both roles
use the unchanged DbMgr. No client-specific KPI enters these tables.

[ActionPolicy](https://github.com/NadimGhaznavi/snake-lab/blob/main/snakelab/nn/ActionPolicy.py) exposes the decision
already made for a move. [E1](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e1/runtime.py) records it
only for requested episodes. A random move can skip model evaluation.
The [rules](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/rules.md) explain null suggestions,
the move limit, observation encoding and the two exploration paths.

## Automatic reporting

A [successful worker reply](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/reporting/worker.py) reaches the
[durable handoff](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/queue.py) before the client.
The [consumer](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/ingest.py) separates valid,
invalid and pending deliveries. ReportDb commits each projection in one
transaction. The [local listener](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/reporting/interface/Listener.py)
gives each client its own MCP state and read-only connection. Follow the
[operating procedure](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/reporting.md#persistent-development-instance)
for client commands and restart recovery.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/implementation.md)
