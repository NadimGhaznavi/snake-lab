---
title: "Snake Lab 4.x · Unified Process"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-readme
permalink: /ver4.x/
description: "Snake Lab Server 4.x · Unified Process Inception review"
---
{% include ver4-nav.html %}

**4.x design · Inception iteration I2.** Ax3l wants to change one part of a learning algorithm and compare the outcome with a baseline. It registers the replacement once, runs a simulation by version number and comes back later for the results. Any simulation client can follow the same contract.

These guides describe the planned rewrite. The [current server]({{ '/pages/architecture/' | relative_url }}) still uses the existing configuration and execution protocol. Read the [decision register]({{ '/ver4.x/decisions/' | relative_url }}) for D-01 through D-75 and the [iteration plan]({{ '/ver4.x/iterations/' | relative_url }}) for the evidence still needed.

Follow the domain model from [module registration]({{ '/ver4.x/uc-006/' | relative_url }}#catalogue-model) to [a simulation and its attempts]({{ '/ver4.x/uc-001/' | relative_url }}#domain-model). The [T01 review]({{ '/ver4.x/tests/' | relative_url }}#t01-paper-review) walks through all eight selections and the case of a longer run failing after a shorter request has matched it.

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "use-case", "title": "Six goals of a simulation client", "subject": {"id": "server", "name": "Snake Lab Server"}, "actors": [{"id": "client", "modelId": "client", "name": "Simulation client"}], "useCases": [{"id": "UC-001", "modelId": "UC-001", "name": "Run a simulation"}, {"id": "UC-002", "modelId": "UC-002", "name": "Retrieve simulation data"}, {"id": "UC-003", "modelId": "UC-003", "name": "Observe a run"}, {"id": "UC-004", "modelId": "UC-004", "name": "Control a run"}, {"id": "UC-005", "modelId": "UC-005", "name": "Register a learning module"}, {"id": "UC-006", "modelId": "UC-006", "name": "Retrieve a learning module"}], "relationships": [{"id": "link0", "source": "client", "target": "UC-001", "type": "association"}, {"id": "link1", "source": "client", "target": "UC-002", "type": "association"}, {"id": "link2", "source": "client", "target": "UC-003", "type": "association"}, {"id": "link3", "source": "client", "target": "UC-004", "type": "association"}, {"id": "link4", "source": "client", "target": "UC-005", "type": "association"}, {"id": "link5", "source": "client", "target": "UC-006", "type": "association"}]}</script>

## System boundary

The client owns experiment planning, package screening and the interpretation of results. Snake Lab owns the catalogue, a single execution slot, operational history and complete experimental datasets. BMOps supplies the proposed K3s and Galera services.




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


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/README.md)
