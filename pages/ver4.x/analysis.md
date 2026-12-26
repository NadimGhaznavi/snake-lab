---
title: "Analysis · From submitted modules to recorded games"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-analysis
permalink: /ver4.x/analysis/
description: "Snake Lab Server 4.x · Unified Process draft for review"
---
{% include ver4-nav.html %}

**Inception proposal.** [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) and [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}) share one question. When a client returns tomorrow, what establishes which experiment produced the observations? The answer must survive a new client connection, a changed default and an unsuccessful run.

## Participants

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "analysis-class", "title": "One experiment and its recorded evidence", "classes": [{"id": "request", "modelId": "request", "name": "Simulation request", "stereotype": "boundary"}, {"id": "admit", "modelId": "admission", "name": "Admit experiment", "stereotype": "control"}, {"id": "set", "modelId": "selection", "name": "Module selection", "stereotype": "entity"}, {"id": "run", "modelId": "run", "name": "Simulation run", "stereotype": "entity"}, {"id": "read", "modelId": "retrieve", "name": "Retrieve run", "stereotype": "control"}, {"id": "data", "modelId": "observations", "name": "Simulation data", "stereotype": "boundary"}, {"id": "episode", "modelId": "episode", "name": "Episode record", "stereotype": "entity"}, {"id": "conduct", "modelId": "game", "name": "Conduct simulation", "stereotype": "control"}], "relationships": [{"id": "r0", "source": "request", "target": "admit", "type": "association"}, {"id": "r1", "source": "admit", "target": "set", "type": "association"}, {"id": "r2", "source": "admit", "target": "run", "type": "association"}, {"id": "r3", "source": "run", "target": "set", "type": "association"}, {"id": "r4", "source": "read", "target": "run", "type": "association"}, {"id": "r5", "source": "data", "target": "read", "type": "association"}, {"id": "r6", "source": "run", "target": "episode", "type": "association"}, {"id": "r7", "source": "conduct", "target": "run", "type": "association"}, {"id": "r8", "source": "conduct", "target": "episode", "type": "association"}]}</script>

| Kind | Responsibility |
| --- | --- |
| Boundary | **Simulation request** receives settings, contract choice and supplied roles. It returns a refusal, an unresolved request or an accepted identity. **Simulation data** receives a run reference and presents its authorized observations. |
| Control | **Admit experiment** resolves omitted roles and decides whether the interfaces fit. **Conduct simulation** applies the rules of Snake and records outcomes. **Retrieve run** checks the reader's scope and recovers the recorded evidence. |
| Entity | **Module selection** identifies one implementation per role, its origin and revision. **Simulation run** owns one fixed selection, contract, settings, seed and current state. Each **episode record** belongs to one run and has a position within it. |

The model, memory and training algorithm are parts of the experiment. The external actor is the simulation client.

## Realization of UC-001

1. In case A a researcher submits a seed and game budget. Admission resolves three defaults. For B the same client supplies replay memory. Admission retains the other two defaults and records the origin of all three roles.
2. An omitted role and a supplied but empty role have different meanings. Only the former permits a default. A role with an incompatible input has no valid selection. The client learns which interface to correct. No simulation exists.
3. Once admitted, each experiment has a distinct identity. Conducting it cannot change its selection. A later change to a built-in or another submission with the same filename leaves the previous run unchanged.
4. The simulation supplies observations, records moves and computes the official episode outcomes. The model can prefer the same action each time and the trainer can omit loss. Neither observation establishes a contract violation.
5. A malformed output discovered during play stops this run. The accepted identity and earlier observations survive with an incomplete outcome. A completed score of zero remains a measurement.

## Realization of UC-002

The client requests B, then A. Retrieval resolves each identity to its own run and original selection. The client sees the same model and trainer revisions and two different memories, provided the original defaults were unchanged between submissions. It can compare episodes even if both memories discarded the training samples. Two clients may choose different episodes from the same data. Neither records a winner in Snake Lab.

A request with no matching accessible run never substitutes another run. A run that has started and produced no episodes is different from an unknown run. Retention, visibility across clients and access to original source are still open.

## Related goals under review

| Goal | Interaction with the core | Question to settle |
| --- | --- | --- |
| [UC-003]({{ '/ver4.x/uc-003/' | relative_url }}) | A viewer joins a known run and leaves without changing progress. Live observations may be missed. Recorded episodes remain available through UC-002. | Does the client require move frames or only episode progress? |
| [UC-004]({{ '/ver4.x/uc-004/' | relative_url }}) | An authorized controller requests a change. An already completed run keeps its final outcome. Cancellation leaves partial results readable. | Who may intervene, and when is a pause or cancellation confirmed? |

## Questions raised by analysis

- **Lost acceptance.** If the client loses the reply, it has no run ID. The current [client guide]({{ '/pages/developer/' | relative_url }}) describes retries creating new work. Proposed rule for E2 — a client can recover the first decision for the same submission, while a deliberate repeat gets a new run.
- **Changed default.** Reconstructing a run from current defaults loses its identity. Record the resolved revisions at admission. Decide whether clients also need to pin an earlier default when preparing B.
- **Who records a score?** A program supplied by the client must not be able to write official results. Keep the game authority separate from the submitted learning code. Measure the cost of that separation in E2.
- **Failed preparation.** Distinguish an invalid interface from an unavailable checker. The client should revise its code only for the former.

These are candidate rules for the [iteration reviews]({{ '/ver4.x/iterations/' | relative_url }}). No prototype has established them.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/analysis.md)
