# Snake Lab Server · Use case model

[Decisions](decisions.md) · [Analysis](analysis.md) · [Design](design.md) · [Implementation](implementation.md) · [Deployment](deployment.md) · [Iterations](iterations.md) · [Tests](tests.md)

**UC-002 · [Search simulation history](UC-002.md#search-simulation-history).**
Snake Lab serves independent simulation clients. It owns the reporting
database and publishes a read-only MCP contract. Ax3l is the first client.
Its experiment policy, inference bridge, conversations and token accounting
stay outside Snake Lab.

**4.x design · Elaboration E3.** Ax3l wants to change one part of a learning algorithm and compare the outcome with a baseline. It registers the replacement once, runs a simulation by version number and comes back later for the results. Any simulation client can follow the same contract.

**Life Cycle Architecture remains open.** [The Galera exercise](tests.md#galera-demonstration) exposed a race between database writers. The [sidecar rehearsal](tests.md#sidecar-rehearsal) checks how a complete dataset survives learner exit. [The assessment](iterations.md#life-cycle-architecture) separates that evidence from the remaining [K3s and managed database checks](deployment.md#target-demonstration).

**E3 · One attempt under BMOps Spruce.** [The owner procedure](../../docs/e3.md) follows a reservation through start, identity binding, result verification and retirement. Review [what passed locally](tests.md#quince-control-review) and [what remains](iterations.md#e3-assessment) before a managed run.

**E2 result.** [Recover and read](iterations.md#e2-assessment) follows one simulation through a lost reply, a replacement worker and a complete historical read. Review the [local measurements](tests.md#e2-results), [recovery decisions](iterations.md#after-a-lost-commit-reply) and [deployment limits](deployment.md#local-e2-boundary).

**E1 result.** [The replay substitution](tests.md#e1-replay-substitution) ran four epochs with built-ins and four with a registered replacement. The baseline matched the existing simulator exactly. The replacement supplied three training batches. See [what ran locally](implementation.md#e1-component-interfaces) and [the E1 assessment](iterations.md#e1-assessment).

These guides describe the planned rewrite. The [current server](../../pages/architecture.md) still uses the existing configuration and execution protocol. Read the [decision register](decisions.md) for D-01 through D-77 and the [iteration plan](iterations.md) for the evidence still needed.

Follow the domain model from [module registration](UC-006.md#catalogue-model) to [a simulation and its attempts](UC-001.md#domain-model). See the [ranked use cases](iterations.md#use-case-priorities), [supplementary requirements](decisions.md#supplementary-requirements) and [risk list](iterations.md#risk-list). The [T01 review](tests.md#t01-paper-review) walks through all eight selections and the case of a longer run failing after a shorter request has matched it.

**Can a longer experiment answer a shorter request?** In [three independent CPU runs](tests.md#observed-prefix-results), the first 1,000 epochs matched exactly, including loss, for the small Transformer baseline. [The admission prototype](tests.md#executable-admission-examples) checks which ID a client gets. The [archived runs](analysis.md#evidence-from-identical-configurations) show why comparing scores alone would miss a change.

## System boundary

The simulation client is the primary actor. Ax3l is the first client. Its researcher chooses the experiment and interprets results. Ax3l handles deterministic orchestration, accounting and package screening. Snake Lab owns the catalogue, a single execution slot, operational history and complete experimental datasets. BMOps is the proposed provider of K3s and Galera services.

Snake Lab assumes Galera, FreeIPA and K3s are available (D-73). An operator intervenes when execution retries are exhausted (D-20). Whether that interaction occurs directly in Snake Lab or through BMOps remains an architectural boundary to settle. The diagram covers the six client goals.


```json bmuml
{
  "type": "use-case",
  "title": "Six goals of a simulation client",
  "subject": { "id": "server", "name": "Snake Lab Server" },
  "actors": [
    { "id": "client", "modelId": "client", "name": "Simulation client" }
  ],
  "useCases": [
    { "id": "UC-001", "modelId": "UC-001", "name": "Run a simulation" },
    { "id": "UC-002", "modelId": "UC-002", "name": "Retrieve simulation data" },
    { "id": "UC-003", "modelId": "UC-003", "name": "Observe a run" },
    { "id": "UC-004", "modelId": "UC-004", "name": "Control a run" },
    { "id": "UC-005", "modelId": "UC-005", "name": "Register a learning module" },
    { "id": "UC-006", "modelId": "UC-006", "name": "Retrieve a learning module" }
  ],
  "relationships": [
    { "id": "link0", "source": "client", "target": "UC-001", "type": "association" },
    { "id": "link1", "source": "client", "target": "UC-002", "type": "association" },
    { "id": "link2", "source": "client", "target": "UC-003", "type": "association" },
    { "id": "link3", "source": "client", "target": "UC-004", "type": "association" },
    { "id": "link4", "source": "client", "target": "UC-005", "type": "association" },
    { "id": "link5", "source": "client", "target": "UC-006", "type": "association" }
  ]
}
```

## Follow one experiment

| Client goal | What the client gets |
| --- | --- |
| [UC-005 · Register a learning module](UC-005.md) | A stable version for one Python file and its pinned requirements, or validation diagnostics. |
| [UC-001 · Run a simulation](UC-001.md) | A durable ID, a duplicate response, a recorded failure or an explanation of why execution cannot start. |
| [UC-003 · Observe a run](UC-003.md) | Live progress and optional board frames. |
| [UC-004 · Control a run](UC-004.md) | A proposed way to pause, resume or cancel a particular run. |
| [UC-002 · Retrieve simulation data](UC-002.md) | Complete results by ID, with optional epoch ranges. |
| [UC-006 · Retrieve a learning module](UC-006.md) | Original source, requirements, origin and diagnostics by role and version. |

## A baseline and one change

Ax3l chooses 1,500 epochs and seed 42. A uses three registered built-ins. B keeps the model and trainer but selects a newly registered replay memory. The client submits A, waits for the slot to clear, then submits B. After reconnecting it can read B first, then A. A real zero is a score. A client exception has a diagnostic and no experimental dataset.

If Ax3l later requests the first 800 epochs of A, Snake Lab can reuse A. The client must keep behaviour over those epochs independent of the total budget. [See the matching rules](UC-001.md#duplicate-detection) and [the recovery design](design.md#recovery).

## Candidate architecture

These views follow one question. If a worker disappears, can Ax3l still tell which learning code produced a returned score?

| View | What establishes the answer |
| --- | --- |
| Use cases | [Registration](UC-005.md) assigns stable references. [Submission](UC-001.md) binds them to a simulation. [Retrieval](UC-002.md) keeps the requested ID. |
| Analysis | [A simulation may have several attempts](analysis.md). Only one supplies experimental observations. The client may ask about any retained version independently. |
| Design | [Ownership and completion](design.md#reconciling-an-uncertain-outcome) preserve the successful attempt across lost replies. |
| Deployment | [The pod can disappear](deployment.md#failure-boundaries). The catalogue, attempt records and committed data must survive it. |
| Implementation | [Component responsibilities](implementation.md#mapping-the-proposed-components) separate authority to finish from production of measurements. The code links describe the existing system. |

Read the [T06 procedures](tests.md#recovery-test-procedures) for independent observations of that outcome. The [Inception assessment](iterations.md#life-cycle-objectives) identifies the remaining assumptions.
