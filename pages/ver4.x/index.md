---
title: "Snake Lab 4.x · Unified Process"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-readme
permalink: /ver4.x/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

**UC-002 · [Search simulation history]({{ '/ver4.x/uc-002/' | relative_url }}#search-simulation-history).**
Snake Lab serves independent simulation clients. It owns the reporting
database and publishes a read-only MCP contract. Ax3l is the first client.
Its experiment policy, inference bridge, conversations and token accounting
stay outside Snake Lab.

**4.x design · Elaboration E3.** Ax3l wants to change one part of a learning algorithm and compare the outcome with a baseline. It registers the replacement once, runs a simulation by version number and comes back later for the results. Any simulation client can follow the same contract.

**Life Cycle Architecture remains open.** [The Galera exercise]({{ '/ver4.x/tests/' | relative_url }}#galera-demonstration) exposed a race between database writers. The [sidecar rehearsal]({{ '/ver4.x/tests/' | relative_url }}#sidecar-rehearsal) checks how a complete dataset survives learner exit. [The assessment]({{ '/ver4.x/iterations/' | relative_url }}#life-cycle-architecture) separates that evidence from the remaining [K3s and managed database checks]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration).

**E3 · One attempt under BMOps Spruce.** [The owner procedure](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md) follows a reservation through start, identity binding, result verification and retirement. Review [what passed locally]({{ '/ver4.x/tests/' | relative_url }}#quince-control-review) and [what remains]({{ '/ver4.x/iterations/' | relative_url }}#e3-assessment) before a managed run.

**E2 result.** [Recover and read]({{ '/ver4.x/iterations/' | relative_url }}#e2-assessment) follows one simulation through a lost reply, a replacement worker and a complete historical read. Review the [local measurements]({{ '/ver4.x/tests/' | relative_url }}#e2-results), [recovery decisions]({{ '/ver4.x/iterations/' | relative_url }}#after-a-lost-commit-reply) and [deployment limits]({{ '/ver4.x/deployment/' | relative_url }}#local-e2-boundary).

**E1 result.** [The replay substitution]({{ '/ver4.x/tests/' | relative_url }}#e1-replay-substitution) ran four epochs with built-ins and four with a registered replacement. The baseline matched the existing simulator exactly. The replacement supplied three training batches. See [what ran locally]({{ '/ver4.x/implementation/' | relative_url }}#e1-component-interfaces) and [the E1 assessment]({{ '/ver4.x/iterations/' | relative_url }}#e1-assessment).

These guides describe the planned rewrite. The [current server]({{ '/pages/architecture/' | relative_url }}) still uses the existing configuration and execution protocol. Read the [decision register]({{ '/ver4.x/decisions/' | relative_url }}) for D-01 through D-77 and the [iteration plan]({{ '/ver4.x/iterations/' | relative_url }}) for the evidence still needed.

Follow the domain model from [module registration]({{ '/ver4.x/uc-006/' | relative_url }}#catalogue-model) to [a simulation and its attempts]({{ '/ver4.x/uc-001/' | relative_url }}#domain-model). See the [ranked use cases]({{ '/ver4.x/iterations/' | relative_url }}#use-case-priorities), [supplementary requirements]({{ '/ver4.x/decisions/' | relative_url }}#supplementary-requirements) and [risk list]({{ '/ver4.x/iterations/' | relative_url }}#risk-list). The [T01 review]({{ '/ver4.x/tests/' | relative_url }}#t01-paper-review) walks through all eight selections and the case of a longer run failing after a shorter request has matched it.

**Can a longer experiment answer a shorter request?** In [three independent CPU runs]({{ '/ver4.x/tests/' | relative_url }}#observed-prefix-results), the first 1,000 epochs matched exactly, including loss, for the small Transformer baseline. [The admission prototype]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) checks which ID a client gets. The [archived runs]({{ '/ver4.x/analysis/' | relative_url }}#evidence-from-identical-configurations) show why comparing scores alone would miss a change.

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "use-case", "title": "Six goals of a simulation client", "subject": {"id": "server", "name": "Snake Lab Server"}, "actors": [{"id": "client", "modelId": "client", "name": "Simulation client"}], "useCases": [{"id": "UC-001", "modelId": "UC-001", "name": "Run a simulation"}, {"id": "UC-002", "modelId": "UC-002", "name": "Retrieve simulation data"}, {"id": "UC-003", "modelId": "UC-003", "name": "Observe a run"}, {"id": "UC-004", "modelId": "UC-004", "name": "Control a run"}, {"id": "UC-005", "modelId": "UC-005", "name": "Register a learning module"}, {"id": "UC-006", "modelId": "UC-006", "name": "Retrieve a learning module"}], "relationships": [{"id": "link0", "source": "client", "target": "UC-001", "type": "association"}, {"id": "link1", "source": "client", "target": "UC-002", "type": "association"}, {"id": "link2", "source": "client", "target": "UC-003", "type": "association"}, {"id": "link3", "source": "client", "target": "UC-004", "type": "association"}, {"id": "link4", "source": "client", "target": "UC-005", "type": "association"}, {"id": "link5", "source": "client", "target": "UC-006", "type": "association"}]}</script>

## System boundary

The simulation client is the primary actor. Ax3l is the first client. Its researcher chooses the experiment and interprets results. Ax3l handles deterministic orchestration, accounting and package screening. Snake Lab owns the catalogue, a single execution slot, operational history and complete experimental datasets. BMOps is the proposed provider of K3s and Galera services.

Snake Lab assumes Galera, FreeIPA and K3s are available (D-73). An operator intervenes when execution retries are exhausted (D-20). Whether that interaction occurs directly in Snake Lab or through BMOps remains an architectural boundary to settle. The diagram covers the six client goals.




## Follow one experiment

| Client goal | What the client gets |
| --- | --- |
| [UC-005 · Register a learning module]({{ '/ver4.x/uc-005/' | relative_url }}) | A stable version for one Python file and its pinned requirements, or validation diagnostics. |
| [UC-001 · Run a simulation]({{ '/ver4.x/uc-001/' | relative_url }}) | A durable ID, a duplicate response, a recorded failure or an explanation of why execution cannot start. |
| [UC-003 · Observe a run]({{ '/ver4.x/uc-003/' | relative_url }}) | Live progress and optional board frames. |
| [UC-004 · Control a run]({{ '/ver4.x/uc-004/' | relative_url }}) | A proposed way to pause, resume or cancel a particular run. |
| [UC-002 · Retrieve simulation data]({{ '/ver4.x/uc-002/' | relative_url }}) | Complete results by ID, with optional epoch ranges. |
| [UC-006 · Retrieve a learning module]({{ '/ver4.x/uc-006/' | relative_url }}) | Original source, requirements, origin and diagnostics by role and version. |

## A baseline and one change

Ax3l chooses 1,500 epochs and seed 42. A uses three registered built-ins. B keeps the model and trainer but selects a newly registered replay memory. The client submits A, waits for the slot to clear, then submits B. After reconnecting it can read B first, then A. A real zero is a score. A client exception has a diagnostic and no experimental dataset.

If Ax3l later requests the first 800 epochs of A, Snake Lab can reuse A. The client must keep behaviour over those epochs independent of the total budget. [See the matching rules]({{ '/ver4.x/uc-001/' | relative_url }}#duplicate-detection) and [the recovery design]({{ '/ver4.x/design/' | relative_url }}#recovery).

## Candidate architecture

These views follow one question. If a worker disappears, can Ax3l still tell which learning code produced a returned score?

| View | What establishes the answer |
| --- | --- |
| Use cases | [Registration]({{ '/ver4.x/uc-005/' | relative_url }}) assigns stable references. [Submission]({{ '/ver4.x/uc-001/' | relative_url }}) binds them to a simulation. [Retrieval]({{ '/ver4.x/uc-002/' | relative_url }}) keeps the requested ID. |
| Analysis | [A simulation may have several attempts]({{ '/ver4.x/analysis/' | relative_url }}). Only one supplies experimental observations. The client may ask about any retained version independently. |
| Design | [Ownership and completion]({{ '/ver4.x/design/' | relative_url }}#reconciling-an-uncertain-outcome) preserve the successful attempt across lost replies. |
| Deployment | [The pod can disappear]({{ '/ver4.x/deployment/' | relative_url }}#failure-boundaries). The catalogue, attempt records and committed data must survive it. |
| Implementation | [Component responsibilities]({{ '/ver4.x/implementation/' | relative_url }}#mapping-the-proposed-components) separate authority to finish from production of measurements. The code links describe the existing system. |

Read the [T06 procedures]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) for independent observations of that outcome. The [Inception assessment]({{ '/ver4.x/iterations/' | relative_url }}#life-cycle-objectives) identifies the remaining assumptions.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/README.md)
