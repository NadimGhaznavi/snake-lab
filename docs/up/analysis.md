# Analysis · One simulation, many attempts

[Use cases](README.md) · [Decisions](decisions.md) · [Design](design.md) · [Test scenarios](tests.md)

A simulation identifies one experiment. An execution attempt identifies one effort to finish it. A user may lose a network reply or a worker may disappear without changing the experiment. Only one attempt can produce its dataset.

## Participants


```json bmuml
{
  "type": "analysis-class",
  "title": "From selection to recorded epochs",
  "classes": [
    { "id": "request", "modelId": "request", "name": "Run request", "stereotype": "boundary" },
    { "id": "admission", "modelId": "admission", "name": "Match or admit", "stereotype": "control" },
    { "id": "selection", "modelId": "selection", "name": "Three versions", "stereotype": "entity" },
    { "id": "run", "modelId": "run", "name": "Simulation", "stereotype": "entity" },
    { "id": "attempt", "modelId": "attempt", "name": "Attempt", "stereotype": "entity" },
    { "id": "records", "modelId": "records", "name": "Completed result", "stereotype": "entity" },
    { "id": "episode", "modelId": "episode", "name": "Epoch", "stereotype": "entity" },
    { "id": "retrieve", "modelId": "retrieve", "name": "Read result", "stereotype": "control" },
    { "id": "observations", "modelId": "observations", "name": "Result query", "stereotype": "boundary" }
  ],
  "relationships": [
    { "id": "link0", "source": "request", "target": "admission", "type": "association" },
    { "id": "link1", "source": "admission", "target": "selection", "type": "association" },
    { "id": "link2", "source": "admission", "target": "run", "type": "association" },
    { "id": "link3", "source": "run", "target": "attempt", "type": "association" },
    { "id": "link4", "source": "run", "target": "records", "type": "association" },
    { "id": "link5", "source": "records", "target": "episode", "type": "association" },
    { "id": "link6", "source": "observations", "target": "retrieve", "type": "association" },
    { "id": "link7", "source": "retrieve", "target": "records", "type": "association" }
  ]
}
```

| Responsibility | Collaborators |
| --- | --- |
| Identify a module | [UC-005](UC-005.md) compares role, syntax tree and requirements. [UC-006](UC-006.md) retrieves the original version with its history. |
| Identify an experiment | Admission matches three versions, complete settings and seed. The epoch budget controls whether an existing run is sufficient. |
| Execute attempts | One simulation can have several attempts. Each has its own pod identity, state and diagnostic history. |
| Preserve observations | A successful run has one dataset with one record per epoch. Operational history survives failure independent of the dataset. |

## Realization of UC-001

In A the client explicitly names three built-in versions. In B it registers one replacement and changes only the replay version. New defaults cannot change those references. Repeating B while it runs recovers its ID. A different experiment gets `BUSY` while B holds the slot. See [admission](design.md#admission).

If B's trainer rejects a replay setting, preserve the full combination and diagnostic. With a different replay version the same trainer is eligible. When B loses a worker, preserve the failed attempt and start the next attempt at epoch 1 under the same simulation ID.

## Realization of UC-002

A fresh connection reads B and then A. Return original settings and module identities even if the client missed every live event. The reader may slice B by epoch and rank games by reward. Only complete data can be sliced. A zero-score game remains distinct from a trainer failure before the first score.

## Observation and control

[UC-003](UC-003.md) follows the current attempt independently of the stored result. [UC-004](UC-004.md) targets a specific active simulation. Neither operation may transfer unfinished observations into the historical dataset. [T04–T09](tests.md) test those distinctions.
