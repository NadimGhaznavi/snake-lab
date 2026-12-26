---
title: "Training a snake to play"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-home
permalink: /
---

How much can a snake learn in 500 games? In [one recorded run]({{ '/pages/sample-config/' | relative_url }}), a small Transformer first scored 10 in game 106 and eventually reached **39**. Change the network, rewards or exploration settings and watch what happens in your own experiment.

[Run a simulation]({{ '/pages/run-a-simulation/' | relative_url }}){: .btn}
[Explore the 4.x design]({{ '/ver4.x/' | relative_url }}){: .btn}

[![A client submits settings and gets a run ID. Snake Lab plays one run at a time and saves the outcome before announcing completion.]({{ '/pages/images/simulation-flow.svg' | relative_url }})]({{ '/pages/images/simulation-flow.svg' | relative_url }})

## Use the current server

[Install Snake Lab]({{ '/pages/install/' | relative_url }}) on Debian, open the terminal client and submit a [sample configuration]({{ '/pages/sample-config/' | relative_url }}). The server checks the settings, queues the run and records results in MariaDB. The [screenshot gallery]({{ '/pages/gallery/' | relative_url }}) shows the board, scores and training loss.

## Inside Snake Lab

| If you want to… | Start here |
| --- | --- |
| Follow a game from observation to action | [Architecture]({{ '/pages/architecture/' | relative_url }}) |
| Connect another application | [Developer integration]({{ '/pages/developer/' | relative_url }}) |
| Submit, watch or stop a run | [Control protocol]({{ '/pages/control-protocol/' | relative_url }}) · [Live telemetry]({{ '/pages/developer/' | relative_url }}#live-telemetry) · [Event protocol]({{ '/pages/event-protocol/' | relative_url }}) |
| Identify installed services and databases | [CMDB metadata and discovery]({{ '/pages/app-discovery/' | relative_url }}) |
| Work on the project | [Coding guidelines]({{ '/pages/coding-guidelines/' | relative_url }}) · [Tech stack and credits]({{ '/pages/tech-stack/' | relative_url }}) · [Source on GitHub](https://github.com/NadimGhaznavi/snake-lab) |

## The 4.x design

The [4.x use cases]({{ '/ver4.x/' | relative_url }}) show how Ax3l could [register a replay module]({{ '/ver4.x/uc-005/' | relative_url }}), select it by version and [retrieve a completed experiment]({{ '/ver4.x/uc-002/' | relative_url }}). Explore the [K3s design]({{ '/ver4.x/deployment/' | relative_url }}) and [Inception decisions]({{ '/ver4.x/decisions/' | relative_url }}). These features are still in design.

## Origins

Snake Lab builds on Patrick Loeber's [Train an AI to Play Snake tutorial](https://www.youtube.com/watch?v=L8ypSXwyBds). [Reinforcement learning](https://en.wikipedia.org/wiki/Reinforcement_learning) lets a [neural network](https://www.youtube.com/playlist?list=PLZHQObOWTQDNU6R1_67000Dx_ZCJB-3pi) learn from the rewards it earns in each game. Snake Lab was created to support [Ax3l](https://ax3l.osoyalce.com), which uses a language model to choose training settings.
