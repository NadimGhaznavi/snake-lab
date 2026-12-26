# Snake Lab Server · Use case model

**Unified Process · Inception · Draft for review**

[Iteration plan](iterations.md) · [Analysis model](analysis.md) · [Design](design.md) · [Deployment](deployment.md) · [Test scenarios](tests.md)

Any client application can ask Snake Lab to run a Snake simulation. A client can use the built-in learning modules or supply Python with its experiment. Snake Lab validates the submission, automatically runs accepted code in isolation and returns evidence of what ran and how the snake performed.

## System boundary

The **simulation client** is the external actor. It could be a researcher's script, a visual client or an orchestrator such as Ax3l. One application can play several roles. A viewer can observe a run without submitting it. The associations below describe capabilities, without granting every client control over every run.

| Goal | Observable result | Scope |
| --- | --- | --- |
| [UC-001 · Run a simulation](UC-001.md) | An accepted run has an identity and an eventual outcome. A refused request has an explanation. | Core, including supplied Python |
| [UC-002 · Retrieve simulation data](UC-002.md) | The client can inspect run and episode data and apply its own selection criteria. | Core |
| [UC-003 · Observe a run](UC-003.md) | A viewer can follow progress and game play. | Proposed carryover |
| [UC-004 · Control a run](UC-004.md) | A controller can pause, resume or cancel a selected run. | Proposed carryover |

```json bmuml
{
  "type": "use-case",
  "title": "Snake Lab Server · Actor goals",
  "subject": {
    "id": "server",
    "name": "Snake Lab Server"
  },
  "actors": [
    {"id": "client", "modelId": "client", "name": "Simulation client"}
  ],
  "useCases": [
    {"id": "UC-001", "modelId": "UC-001", "name": "Run a simulation"},
    {"id": "UC-002", "modelId": "UC-002", "name": "Retrieve simulation data"},
    {"id": "UC-003", "modelId": "UC-003", "name": "Observe a run"},
    {"id": "UC-004", "modelId": "UC-004", "name": "Control a run"}
  ],
  "relationships": [
    {"id": "link1", "type": "association", "source": "client", "target": "UC-001"},
    {"id": "link2", "type": "association", "source": "client", "target": "UC-002"},
    {"id": "link3", "type": "association", "source": "client", "target": "UC-003"},
    {"id": "link4", "type": "association", "source": "client", "target": "UC-004"}
  ]
}
```

## Release decisions and their implications

- **D-01 · Independent service.** Any application that speaks the simulation contract can participate. No Ax3l identity, prompt, conversation, model provider or Codex login is required. The client owns its experiment strategy and decides what to try next.
- **D-02 · Client-supplied Python.** The client can supply Python for any combination of model, replay memory and training. Snake Lab fills only omitted roles with built-in defaults. Human-written and generated code follow the same rules. The proposed boundary keeps game rules and official scoring under Snake Lab's control.
- **D-03 · Automatic execution.** Snake Lab checks the Python interface and supported imports, then runs accepted code in isolation automatically. The client evaluates algorithm behavior. Validation alone never authorizes execution outside isolation. This also applies to checks that import or invoke submitted code.
- **D-04 · Deployment.** Target K3s through BMOps. Assume the [requested IT services](deployment.md#services-requested-from-bmops) are available when designing Snake Lab. These requirements will guide BMOps development. Deployment is a constraint across the use cases. A proposed acceptance check is to submit a known experiment from an independent client and retrieve its result from the deployed service. No deployment has been requested.
- **D-05 · Client evaluation.** Snake Lab provides the recorded simulation data. Each client decides which games or runs it considers best and how to resolve ties.

### Where Astra 6.3 fits

Ax3l remains the external orchestrator. It will replace its local Qwen 3.5 calls with Astra 6.3 through Codex. It can send the resulting Python with a simulation request and use the outcome to plan the next experiment. A different application can submit equivalent Python without using an LLM.

The reference prototype in the utils repository separates the Codex call (`nextrel/codex_call.py`, model `gpt-6.3-astra`) from the caller's checks (`nextrel/nextrel.py`, `generate`). Generation failures, retries and token accounting belong to the calling application. Snake Lab independently checks what it receives. The Codex session's read-only setting provides no isolation for a later training run.

## First review

Start with [UC-001](UC-001.md) and [UC-002](UC-002.md). A small client runs a baseline, changes only replay memory and reads both results. If the second implementation fails, the client must be able to tell failure from a genuine score of zero. No step should require the orchestration project.

## One-week requirements evaluation

**Purpose.** Use a week of experiments with Astra 6.3 through Codex to discover missing requirements and estimate a token budget. These are planned observations. No measurements or budget have been recorded yet.

Ax3l or the evaluation harness records the conversation, generation attempts and token usage. Snake Lab receives an ordinary client submission. A missing requirement may surface before Astra can produce any Python, so keep observations even when there is no run ID.

### Proposed review procedure

1. Give Astra the experiment objective and the current [UC-001 contract](UC-001.md). Ask which inputs, support modules, limits or result fields it needs, and what it would have to guess. Record its questions before supplying clarifications.
2. Start with a built-in baseline and one replacement. Cover the remaining combinations as the week permits. Include a case where Astra needs the output from one run to prepare another.
3. For every gap, record the attempted task, the missing detail, the consequence and the smallest example that would settle it. Distinguish a contract gap from a request for a new library, an orchestration issue or an unexpected server response.
4. After a clarification, repeat the affected example. At week's end, review unresolved gaps, proposed contract changes and token use with the architect. An Astra suggestion remains a proposal until reviewed.

### Evidence to collect

| Record | Fields |
| --- | --- |
| Experiment | Experiment ID, objective, contract revision, module choices, run IDs if issued, outcome |
| Requirement gap | Experiment ID, Astra's question or assumption, missing detail, impact, owner, decision and follow-up observation |
| Codex attempt | Experiment ID, attempt number, phase, model and settings, outcome, retry reason, input tokens, output tokens, total tokens and missing counts |

### Budget decision

Use the per-call metrics pattern in `utils/nextrel/codex_call.py`. Count each Codex call once, including clarification, failures, discarded answers and retries. Add input and output once. Cached input and reasoning tokens are breakdowns already included in those counts. Flag incomplete totals and report how many calls lack usage data.

Separate one-time requirements discovery from recurring experiment work. Report total known tokens for the week, tokens per experiment including retries, and the extra tokens spent correcting submissions. For the planned experiment, estimate the number of iterations times the observed tokens per comparable iteration, plus any remaining setup calls. Show a typical case and a retry-heavy case with their sample sizes. Use those observations to propose a token cap and a point at which the orchestrator pauses for review. Budget enforcement belongs to the orchestrator.

## Current reference material

The [current architecture](../../pages/architecture.md), [control operations](../../pages/control-protocol.md) and [client integration](../../pages/developer.md) explain the existing goals. The rewrite leaves transport, storage, scheduling, client UI and backward compatibility open. Existing behavior is evidence for discussion. The acceptance examples describe the proposed release and have not been executed.
