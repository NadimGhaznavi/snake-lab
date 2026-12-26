# Deployment · Snake Lab on K3s through BMOps

[Design](design.md) · [Test scenarios](tests.md) · [Iteration plan](iterations.md)

**Target from D-04.** BMOps manages release delivery to K3s. This view shows a proposed runtime arrangement. The project has no verified service offer, workload placement or sandbox for this release. All delivery actions remain future work.

```json bmuml
{
  "type": "deployment",
  "title": "Candidate placement · K3s and managed storage",
  "nodes": [
    {"id": "app", "name": "K3s service"},
    {"id": "store", "name": "Durable storage"},
    {"id": "temp", "name": "Disposable checker"},
    {"id": "worker", "name": "Isolated run"}
  ],
  "artifacts": [
    {"id": "svc", "name": "Server image"},
    {"id": "data", "name": "Run records"},
    {"id": "loader", "name": "Learning image · check"},
    {"id": "exec", "name": "Learning image · run"}
  ],
  "relationships": [
    {"id": "rel0", "source": "app", "target": "store", "type": "communication"},
    {"id": "rel1", "source": "app", "target": "temp", "type": "communication"},
    {"id": "rel2", "source": "app", "target": "worker", "type": "communication"},
    {"id": "rel3", "source": "app", "target": "svc", "type": "deploy"},
    {"id": "rel4", "source": "store", "target": "data", "type": "deploy"},
    {"id": "rel5", "source": "temp", "target": "loader", "type": "deploy"},
    {"id": "rel6", "source": "worker", "target": "exec", "type": "deploy"}
  ]
}
```

The two learning placements use the same immutable runtime revision in separate instances. The links represent required exchanges. The operator determines the mechanism. No client submits a workload definition or receives cluster access.

## Runtime responsibilities

| Placement | Receives and owns | Excludes |
| --- | --- | --- |
| Client application, outside Snake Lab | Contract description, request key, run ID and authorized results. Ax3l can call Astra through Codex. | No Codex credential or orchestration state travels with the experiment. |
| Trusted K3s service | Client access, selection, durable decisions, game authority, run ownership and private readiness. Scale only after testing competing claims. | Never imports supplied Python. No unrestricted authority to create arbitrary workloads. |
| Durable storage | Submission decisions, settings, versioned source references, run and episode records. Retain the exact source securely for as long as execution requires it. | No dependency on a pod's writable layer. No direct access for learning modules. |
| Disposable checker | One selection, contract and fixed runtime. Load and inspect interfaces, return bounded diagnostics, then discard state. | No game steps, model evaluation, replay sampling or training. |
| Fresh isolated run | Same source and runtime as the check, with a new writable workspace. Only this run's exchanges with its controller. | No checker state, unrelated submissions, database credentials, deployment rights or outward network access beyond the approved exchange. |

### Earliest platform decision

The [adopted BMOps skill](../../.agents/skills/bmops/SKILL.md) and the BMOps v0.4.2 delivery guide describe release publication, activation and changes to existing workloads. They do not establish an available service for launching isolated Python per request. A BMOps activation is a release operation. It must not be triggered by a simulation submission.

Before E1, ask the platform owner to confirm an approved way to allocate, bound and destroy separate execution environments on K3s. Check the permitted communication path, cleanup after crashes, per-run identity, enforced time, memory, process and output limits, and support for the runtime artifacts. Verify denied access to credentials, unrelated data and cluster controls with synthetic fixtures. A container starting successfully is insufficient evidence. If no suitable facility exists, keep supplied code disabled and resolve the gap with BMOps. Never fall back to the server process.

**Image decision.** Prefer separate server and learning images to minimize what supplied code can reach. The pinned publication recipe describes one image repository per recipe. Confirm whether both artifacts can be built, verified and activated as a compatible pair. Do not assume a second workload, an execution service or a database is available. Record both identities with the release if supported.

## Delivery and recovery rehearsal

1. **Preparation.** Confirm the approved application scope and offers. Document the client audience, protocol, exact routes if applicable, request limits, storage, migration, private readiness and runtime requirements. Keep deployment credentials outside the source and build context.
2. **Publication.** Use the project release checkpoint and authorized BMOps publication workflow. Match the tag, repository, commit and immutable digest against verified inventory. Preserve the previous accepted runtime and plans.
3. **Activation.** Submit the reviewed nonsecret workload requirements only when authorized. The operator handles placement, credential delivery and any migration. Match delivered and verified evidence to the intended runtime. A publication receipt proves no client outcome.
4. **Owner check.** A standalone client submits A and B, reconnects and reads both outcomes. Confirm an invalid signature gives a refusal and no run. Confirm isolation loss produces a service error. Verify the deployed version and check authorized and denied access paths.
5. **Change or restore.** Stop new claims on the retiring runtime. Drain pinned runs or report explicit interruption. Keep old results readable. If restoration is necessary, reconcile the actual workload and prior accepted plan with the operator. Image rollback leaves data migrations in place. Verify schema compatibility or use the reviewed data restoration procedure. Repeat the owner check before acceptance.

**Source basis.** [BMOps adoption record](../../.agents/skills/bmops/adoption.json), BMOps v0.4.2 `docs/delivery.md` (activation and restoration), and the pinned [containerization guidance](../../.agents/skills/bmforge-containerization/SKILL.md). This review used local documentation only.
