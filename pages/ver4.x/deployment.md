---
title: "Deployment · Snake Lab on K3s through BMOps"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-deployment
permalink: /ver4.x/deployment/
description: "Snake Lab Server 4.x · Unified Process draft for review"
---
{% include ver4-nav.html %}

**Target from D-04.** BMOps manages release delivery to K3s. This view shows a proposed runtime arrangement. For design purposes, assume BMOps provides the services below. Their implementation and live verification remain future work.

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "deployment", "title": "Candidate placement · K3s and managed storage", "nodes": [{"id": "app", "modelId": "service", "name": "K3s service"}, {"id": "store", "modelId": "storage", "name": "Durable storage"}, {"id": "temp", "modelId": "checker", "name": "Disposable checker"}, {"id": "worker", "modelId": "learning", "name": "Isolated run"}], "artifacts": [{"id": "svc", "modelId": "service-image", "name": "Server image"}, {"id": "data", "modelId": "records", "name": "Run records"}, {"id": "loader", "modelId": "checker-image", "name": "Learning image · check"}, {"id": "exec", "modelId": "learning-image", "name": "Learning image · run"}], "relationships": [{"id": "rel0", "source": "app", "target": "store", "type": "communication"}, {"id": "rel1", "source": "app", "target": "temp", "type": "communication"}, {"id": "rel2", "source": "app", "target": "worker", "type": "communication"}, {"id": "rel3", "source": "app", "target": "svc", "type": "deploy"}, {"id": "rel4", "source": "store", "target": "data", "type": "deploy"}, {"id": "rel5", "source": "temp", "target": "loader", "type": "deploy"}, {"id": "rel6", "source": "worker", "target": "exec", "type": "deploy"}]}</script>

The two learning placements use the same immutable runtime revision in separate instances. The links represent required exchanges. The operator determines the mechanism. No client submits a workload definition or receives cluster access.

## Runtime responsibilities

| Placement | Receives and owns | Excludes |
| --- | --- | --- |
| Client application, outside Snake Lab | Contract description, request key, run ID and authorized results. | The client keeps its experiment strategy and private working state. |
| Trusted K3s service | Client access, selection, durable decisions, game authority, run ownership and private readiness. Scale only after testing competing claims. | Never imports supplied Python. No unrestricted authority to create arbitrary workloads. |
| Durable storage | Submission decisions, settings, versioned source references, run and episode records. Retain the exact source securely for as long as execution requires it. | No dependency on a pod's writable layer. No direct access for learning modules. |
| Disposable checker | One selection, contract and fixed runtime. Load and inspect interfaces, return bounded diagnostics, then discard state. | No game steps, model evaluation, replay sampling or training. |
| Fresh isolated run | Same source and runtime as the check, with a new writable workspace. Only this run's exchanges with its controller. | No checker state, unrelated submissions, database credentials, deployment rights or outward network access beyond the approved exchange. |

## Services requested from BMOps

Snake Lab assumes these capabilities for planning. Each row is a requirement for BMOps service design. The names describe the work and do not imply an existing API, a current service offer or a deployed environment.

| Capability | Request from Snake Lab | Result required from BMOps | Acceptance evidence |
| --- | --- | --- | --- |
| Release delivery | Identify the server and learning images, contract version and audience. | Verify and activate a compatible pair of immutable images on K3s. Keep the previous accepted pair available for restoration. | T10 compares both active digests with the release record before and after restoration. |
| Client access | Declare the approved audience, operations and request limits. | Provide the managed endpoint, transport protection and client identity. Keep readiness private. Snake Lab enforces access to each run. | T10 exercises allowed and denied paths using an independent client. |
| Durable data | Request persistent run storage, restricted source storage, credential delivery and recovery. | Keep data across service replacements. Grant the trusted service access and deny direct access from learning code. | T06 and T10 recover prior results without losing or duplicating episodes. |
| Isolated execution | Request a fresh environment for one check or run using an approved runtime, source reference, attempt ID and limits. | Return a scoped handle and private exchange with its controller. Enforce isolation, terminate on expiry and reclaim state after failure. | T03 confirms separation and cleanup. T07 measures startup and per-move costs. |

### Isolated execution lifecycle

1. **Allocate.** The trusted service requests a check using an attempt ID. A repeated request for the same attempt recovers its allocation. A changed request under that ID conflicts. The platform enforces time, memory, process, storage and output limits.
2. **Check.** Supply the exact submission read-only. Permit only the controller exchange. Exclude unrelated data, platform credentials and cluster access. Load and inspect the interface without exercising the algorithm. Destroy the environment after the check.
3. **Run.** Request a separate allocation with a new attempt ID and the same runtime and source identities. No files or live objects pass from the check. Record the allocation against the accepted run.
4. **Reconcile.** After a lost reply, look up the attempt before retrying. Report capacity exhaustion, timeout, policy refusal and infrastructure failure separately from a Python contract mismatch. Never load supplied Python in the trusted service.
5. **Release.** On completion, cancellation or controller loss, stop the allocation and report cleanup. Expiry bounds orphaned work. Retain operational evidence without copying supplied code into diagnostics.

Release activation happens when software changes. Individual simulations use the execution service under that activation. They never trigger a release. See the [test scenarios]({{ '/ver4.x/tests/' | relative_url }}) for the proposed observations.

## Delivery and recovery rehearsal

1. **Preparation.** Confirm the approved application scope and offers. Document the client audience, protocol, exact routes if applicable, request limits, storage, migration, private readiness and runtime requirements. Keep deployment credentials outside the source and build context.
2. **Publication.** Use the project release checkpoint and authorized BMOps publication workflow. Match the tag, repository, commit and immutable digest against verified inventory. Preserve the previous accepted runtime and plans.
3. **Activation.** Submit the reviewed nonsecret workload requirements only when authorized. The operator handles placement, credential delivery and any migration. Match delivered and verified evidence to the intended runtime. A publication receipt proves no client outcome.
4. **Owner check.** A standalone client submits A and B, reconnects and reads both outcomes. Confirm an invalid signature gives a refusal and no run. Confirm isolation loss produces a service error. Verify the deployed version and check authorized and denied access paths.
5. **Change or restore.** Stop new claims on the retiring runtime. Drain pinned runs or report explicit interruption. Keep old results readable. If restoration is necessary, reconcile the actual workload and prior accepted plan with the operator. Image rollback leaves data migrations in place. Verify schema compatibility or use the reviewed data restoration procedure. Repeat the owner check before acceptance.

**Source basis.** [BMOps adoption record](https://github.com/NadimGhaznavi/snake-lab/blob/main/.agents/skills/bmops/adoption.json), BMOps v0.4.2 `docs/delivery.md` (activation and restoration), and the pinned [containerization guidance](https://github.com/NadimGhaznavi/snake-lab/blob/main/.agents/skills/bmforge-containerization/SKILL.md). This review used local documentation only.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/deployment.md)
