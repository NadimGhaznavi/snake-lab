---
title: "Analysis · One simulation, many attempts"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-analysis
permalink: /ver4.x/analysis/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

A simulation identifies one experiment. An execution attempt identifies one effort to finish it. A user may lose a network reply or a worker may disappear without changing the experiment. Only one attempt can produce its dataset.

## Participants


<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "analysis-class", "title": "From selection to recorded epochs", "classes": [{"id": "request", "modelId": "request", "name": "Run request", "stereotype": "boundary"}, {"id": "admission", "modelId": "admission", "name": "Match or admit", "stereotype": "control"}, {"id": "selection", "modelId": "selection", "name": "Three versions", "stereotype": "entity"}, {"id": "run", "modelId": "run", "name": "Simulation", "stereotype": "entity"}, {"id": "attempt", "modelId": "attempt", "name": "Attempt", "stereotype": "entity"}, {"id": "records", "modelId": "records", "name": "Completed result", "stereotype": "entity"}, {"id": "episode", "modelId": "episode", "name": "Epoch", "stereotype": "entity"}, {"id": "retrieve", "modelId": "retrieve", "name": "Read result", "stereotype": "control"}, {"id": "observations", "modelId": "observations", "name": "Result query", "stereotype": "boundary"}], "relationships": [{"id": "link0", "source": "request", "target": "admission", "type": "association"}, {"id": "link1", "source": "admission", "target": "selection", "type": "association"}, {"id": "link2", "source": "admission", "target": "run", "type": "association"}, {"id": "link3", "source": "run", "target": "attempt", "type": "association"}, {"id": "link4", "source": "run", "target": "records", "type": "association"}, {"id": "link5", "source": "records", "target": "episode", "type": "association"}, {"id": "link6", "source": "observations", "target": "retrieve", "type": "association"}, {"id": "link7", "source": "retrieve", "target": "records", "type": "association"}]}</script>

| Responsibility | Collaborators |
| --- | --- |
| Identify a module | [UC-005]({{ '/ver4.x/uc-005/' | relative_url }}) compares role, syntax tree and requirements. [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}) retrieves the original version with its history. |
| Identify an experiment | Admission matches three versions, complete settings and seed. The epoch budget controls whether an existing run is sufficient. |
| Execute attempts | One simulation can have several attempts. Each has its own pod identity, state and diagnostic history. |
| Preserve observations | A successful run has one dataset with one record per epoch. Operational history survives failure independent of the dataset. |

## Responsibilities shared by the use cases

The [domain model]({{ '/ver4.x/uc-001/' | relative_url }}#domain-model) names the things Ax3l cares about. The following collaborations assign behaviour. Each row starts with an exchange the actor can observe and ends with a rule that the participants must preserve.

| Goal and boundary | Control responsibility | Entity and invariant |
| --- | --- | --- |
| [UC-005]({{ '/ver4.x/uc-005/' | relative_url }}) · Registration | Identify equivalent submissions, inspect eligibility and issue a reference. | A role and version name one immutable implementation. A rejected submission cannot be selected. |
| [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}) · Source query | Resolve the supplied pair and relate diagnostics to their original context. | A changed combination cannot rewrite an earlier registration or its history. |
| [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) · Run request | Compare previously known outcomes, then decide who can start. | A request may refer to existing work. Only one simulation can occupy the slot. |
| [UC-003]({{ '/ver4.x/uc-003/' | relative_url }}) · Status query | Relate transient progress to the current owner. | An epoch number identifies progress only within a particular attempt. |
| [UC-004]({{ '/ver4.x/uc-004/' | relative_url }}) · Control request | Check authority, order a stop against completion and report the winning outcome. | Cancellation and a committed dataset exclude each other. |
| [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}) · Result query | Resolve one ID before selecting an interval. | A dataset contains every epoch of one successful attempt. No range crosses attempts. |

### Registration and lookup

The catalogue compares [submissions]({{ '/ver4.x/uc-005/' | relative_url }}#concurrent-registration) independently of simulation settings. Two variants of a source file can share an identity. A source query returns the original file. The declared requirements describe the registration. The actual resolved dependencies belong to the execution that used them. An error belongs to the context that produced it, even when the diagnostic is reachable from several module versions.

## Realization of UC-001

In A the client explicitly names three built-in versions. In B it registers one replacement and changes only the replay version. New defaults cannot change those references. Repeating B while it runs recovers its ID. A different experiment gets `BUSY` while B holds the slot. See [admission]({{ '/ver4.x/design/' | relative_url }}#admission).

If B's trainer rejects a replay setting, preserve the full combination and diagnostic. With a different replay version the same trainer is eligible. When B loses a worker, preserve the failed attempt and start the next attempt at epoch 1 under the same simulation ID.

## Realization of UC-002

A fresh connection reads B and then A. Return original settings and module identities even if the client missed every live event. The reader may slice B by epoch and rank games by reward. Only complete data can be sliced. A zero-score game remains distinct from a trainer failure before the first score.

For [cross-run analysis]({{ '/ver4.x/uc-002/' | relative_url }}#search-simulation-history), a client
can start with a question and discover matching IDs through the reporting
contract. It decides which games to compare. Snake Lab preserves the
simulation identity and exposes what was recorded. A missing trace differs
from a recorded move that bypassed the policy. [D-76 and D-77]({{ '/ver4.x/decisions/' | relative_url }}#D-76)
cover this distinction.

## Observation and control

[UC-003]({{ '/ver4.x/uc-003/' | relative_url }}) follows the current attempt independently of the stored result. [UC-004]({{ '/ver4.x/uc-004/' | relative_url }}) targets a specific active simulation. Neither operation may transfer unfinished observations into the historical dataset. [T04–T09]({{ '/ver4.x/tests/' | relative_url }}) test those distinctions.

A viewer reconnecting after worker loss follows the [progress collaboration]({{ '/ver4.x/uc-003/' | relative_url }}#recovering-progress). A controller can request a stop but cannot declare that the worker has stopped. The [cancellation interaction]({{ '/ver4.x/uc-004/' | relative_url }}#cancellation-during-the-final-write) separates the decision to stop from proof of termination. This same distinction prevents a retired attempt from publishing over its replacement.

## Losing an acknowledgement

The actor can lose a reply in two distinct places. If the client loses the reservation reply, repeat the complete request and recover the chosen ID. If the producer loses the completion reply, inspect the outcome of that exact attempt. A repeat experiment lookup could select a different run and would give the producer no evidence that its own data committed.

[The E2 realization]({{ '/ver4.x/implementation/' | relative_url }}#e2-execution-path) assigns these decisions to admission and the sidecar respectively. A third participant, the supervisor, needs positive evidence of worker loss before invoking replacement.

## A question of identity

A lost acknowledgement exposes two different client needs. A query by ID asks what happened to a specific simulation. A repeated configuration asks which simulation satisfies that request now. For example, S completed 1,000 epochs and a later S2 completed 1,500. Repeating the 1,000-epoch request selects S2 under D-65. Only a lookup of S guarantees S's history. Preserve the returned ID when provenance matters. [T08]({{ '/ver4.x/tests/' | relative_url }}#construction-and-transition) distinguishes the two paths.

## Runtime changes

Consider two experiments with the same three registered versions, master seed, options and budget. Between requests a baseline upgrade changes a transitive package. The [catalogue]({{ '/ver4.x/uc-006/' | relative_url }}#catalogue-model) still answers the same question about source and direct pins. It cannot by itself establish equivalent runtime behaviour.

| Question | Evidence | Consequence under the current model |
| --- | --- | --- |
| Did the client register different code? | Role, syntax tree and normalized direct pins | No. D-58 leaves the registered identity unchanged. |
| What produced the earlier score? | Original configuration, runtime and resolved packages of the successful attempt | [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}) must return that provenance even after an upgrade. |
| Would a new execution behave the same? | Independent paired observations on the relevant baselines | Unproven. Comparing two reads of the same result cannot answer this. |
| What happens to an interrupted run? | Environment identity saved for the attempt and the available runtime | Replacing a lost worker should preserve the original dependencies. An unavailable pinned environment is an operational risk. |

**Proposal for R6.** Keep the current duplicate rules. Maintain a reproducible baseline for the duration of a campaign. Record a change in runtime explicitly and review equivalence before adopting the change. If a campaign needs to compare baselines as an experimental variable, revisit the configuration identity rule with the architect. Do not silently introduce a fourth module version or reinterpret an old score. See [the T07 comparison]({{ '/ver4.x/tests/' | relative_url }}#a-comparison-that-can-detect-a-bad-assumption).

## Evidence from identical configurations

Two archived Transformer runs have [the same settings](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/config.json) down to [the seed and 500-epoch budget](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-five-thread-partial/config.json). Only 24 records survive from the [partial run](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-five-thread-partial/episodes.jsonl). Comparing those with the first 24 of the [completed run](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/episodes.jsonl) gives a useful counterexample.

| Observation | Shared epochs |
| --- | --- |
| Same derived seed, score, reward, steps, termination and exploration fields | 24 of 24 |
| Same training loss | 4 of 24 |
| First different loss | Epoch 4, 2.378931760787964 in the partial run and 2.3789327144622803 in the completed run |

The [completed run](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/transformer-epsilon-nice-500-baseline/summary.json) used one Torch thread. The partial run's local log reports five. Other environmental differences are unknown. The comparison cannot isolate the cause or test the effect of changing the budget. The partial file is diagnostic evidence only under D-19.

For [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}#reading-a-result), keep the actual execution context with the winning attempt. For [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}#duplicate-detection), retain the reviewed identity rules. A repeat resolves to the original result even after a runtime upgrade. [T07]({{ '/ver4.x/tests/' | relative_url }}#local-prefix-experiment) varies the budget with the thread count held fixed.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/analysis.md)
