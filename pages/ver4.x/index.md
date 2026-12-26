---
title: "Snake Lab 4.x · Unified Process"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-readme
permalink: /ver4.x/
description: "Snake Lab Server 4.x · Unified Process draft for review"
---
{% include ver4-nav.html %}

In the proposed 4.x design, any client application can ask Snake Lab to run a Snake simulation. A client can use the built-in learning modules or supply Python with its experiment. Snake Lab validates the submission, automatically runs accepted code in isolation and returns evidence of what ran and how the snake performed.

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "use-case", "title": "Snake Lab Server · Actor goals", "subject": {"id": "server", "name": "Snake Lab Server"}, "actors": [{"id": "client", "modelId": "client", "name": "Simulation client"}], "useCases": [{"id": "UC-001", "modelId": "UC-001", "name": "Run a simulation"}, {"id": "UC-002", "modelId": "UC-002", "name": "Retrieve simulation data"}, {"id": "UC-003", "modelId": "UC-003", "name": "Observe a run"}, {"id": "UC-004", "modelId": "UC-004", "name": "Control a run"}], "relationships": [{"id": "link1", "type": "association", "source": "client", "target": "UC-001"}, {"id": "link2", "type": "association", "source": "client", "target": "UC-002"}, {"id": "link3", "type": "association", "source": "client", "target": "UC-003"}, {"id": "link4", "type": "association", "source": "client", "target": "UC-004"}]}</script>

## System boundary

The **simulation client** is the external actor. It could be a researcher's script, a visual client or an experiment orchestrator. One application can play several roles. A viewer can observe a run without submitting it. The associations below describe capabilities, without granting every client control over every run.

| Goal | Observable result | Scope |
| --- | --- | --- |
| [UC-001 · Run a simulation]({{ '/ver4.x/uc-001/' | relative_url }}) | An accepted run has an identity and an eventual outcome. A refused request has an explanation. | Core, including supplied Python |
| [UC-002 · Retrieve simulation data]({{ '/ver4.x/uc-002/' | relative_url }}) | The client can inspect run and episode data and apply its own selection criteria. | Core |
| [UC-003 · Observe a run]({{ '/ver4.x/uc-003/' | relative_url }}) | A viewer can follow progress and game play. | Proposed carryover |
| [UC-004 · Control a run]({{ '/ver4.x/uc-004/' | relative_url }}) | A controller can pause, resume or cancel a selected run. | Proposed carryover |



## Release decisions and their implications

- **D-01 · Independent service.** Any application that speaks the simulation contract can participate. The client chooses how to produce its Python and what to try next.
- **D-02 · Client-supplied Python.** The client can supply Python for any combination of model, replay memory and training. Snake Lab fills only omitted roles with built-in defaults. Human-written and generated code follow the same rules. The proposed boundary keeps game rules and official scoring under Snake Lab's control.
- **D-03 · Automatic execution.** Snake Lab checks the Python interface and supported imports, then runs accepted code in isolation automatically. The client evaluates algorithm behavior. Validation alone never authorizes execution outside isolation. This also applies to checks that import or invoke submitted code.
- **D-04 · Deployment.** Target K3s through BMOps. Assume the [requested IT services]({{ '/ver4.x/deployment/' | relative_url }}#services-requested-from-bmops) are available when designing Snake Lab. These requirements will guide BMOps development. Deployment is a constraint across the use cases. A proposed acceptance check is to submit a known experiment from an independent client and retrieve its result from the deployed service. No deployment has been requested.
- **D-05 · Client selection of results.** Snake Lab provides the recorded simulation data. Each client decides which games or runs it considers best and how to resolve ties.

## First review

Start with [UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) and [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}). A small client runs a baseline, changes only replay memory and reads both results. If the second implementation fails, the client must be able to tell failure from a genuine score of zero. No step should require the orchestration project.

## Current reference material

The [current architecture]({{ '/pages/architecture/' | relative_url }}), [control operations]({{ '/pages/control-protocol/' | relative_url }}) and [client integration]({{ '/pages/developer/' | relative_url }}) explain the existing goals. The rewrite leaves transport, storage, scheduling, client UI and backward compatibility open. Existing behavior is evidence for discussion. The acceptance examples describe the proposed release and have not been executed.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/README.md)
