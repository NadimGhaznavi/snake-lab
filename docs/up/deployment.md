# Deployment · One disposable pod per attempt

[Use cases](README.md) · [Decisions](decisions.md) · [Design](design.md) · [Test scenarios](tests.md)

**Target architecture.** BMOps provides K3s and a MariaDB Galera endpoint. This describes the requested environment. The release publishes documentation only. [D-42–D-48 and D-70–D-75](decisions.md) define the execution and persistence boundaries.

## Runtime placement


```json bmuml
{
  "type": "deployment",
  "title": "K3s execution and durable storage",
  "nodes": [
    { "id": "service", "modelId": "service", "name": "Snake Lab service" },
    { "id": "checker", "modelId": "checker", "name": "Registration check" },
    { "id": "pod", "modelId": "pod", "name": "K3s attempt pod" },
    { "id": "storage", "modelId": "storage", "name": "MariaDB Galera" }
  ],
  "artifacts": [
    { "id": "catalogue", "modelId": "catalogue", "name": "Catalogue API" },
    { "id": "loader", "modelId": "loader", "name": "Module inspector" },
    { "id": "learning", "modelId": "learning", "name": "Simulation image" },
    { "id": "sidecar", "modelId": "sidecar", "name": "Sidecar image" },
    { "id": "records", "modelId": "records", "name": "Run database" }
  ],
  "relationships": [
    { "id": "link0", "source": "service", "target": "checker", "type": "communication" },
    { "id": "link1", "source": "service", "target": "pod", "type": "communication" },
    { "id": "link2", "source": "service", "target": "storage", "type": "communication" },
    { "id": "link3", "source": "pod", "target": "storage", "type": "communication" },
    { "id": "place0", "source": "service", "target": "catalogue", "type": "deploy" },
    { "id": "place1", "source": "checker", "target": "loader", "type": "deploy" },
    { "id": "place2", "source": "pod", "target": "learning", "type": "deploy" },
    { "id": "place3", "source": "pod", "target": "sidecar", "type": "deploy" },
    { "id": "place4", "source": "storage", "target": "records", "type": "deploy" }
  ]
}
```

The service owns registration, admission and recovery. Isolated registration checks discard their state. Each execution attempt gets a fresh pod with two containers. Only its persistence sidecar receives database credentials. The simulation container holds neither database credentials nor cluster administration rights.

## Result flow

[![The simulation sends epoch records over a Unix socket. The sidecar buffers them in memory, publishes live telemetry and commits the complete dataset to Galera once.](../../pages/images/attempt-flow.svg)](../../pages/images/attempt-flow.svg)

The two containers share a socket volume. No results pass through a database staging table. Completion notifications follow a confirmed commit. Losing a live update has no effect on the dataset. Read the [completion sequence](UC-002.md#when-the-data-becomes-visible) or [open the editable diagram](../../diagrams/attempt-flow.en.svg).

## Services requested from BMOps

| Service | Required behaviour | Demonstration |
| --- | --- | --- |
| K3s execution | Provision and identify a pod per attempt, enforce resource limits, allow status lookup and retire obsolete attempts. | Reconnect to a healthy worker after a service restart. Distinguish eviction from exceeding an assigned limit. |
| Isolated registration and packages | Inspect one file and its dependencies outside the service. Provide a working baseline and a controlled way to obtain pinned dependencies for the disposable runtime. | No import of submitted code by the server. No state from registration in the run. Record the resolved versions. |
| Durable storage | Provide a highly available Galera endpoint, credential delivery, consistent recovery reads and restoration. | Fail a connection during commit and verify one authoritative result. Keep the buffer during a transient outage. |
| Access and operations | Restrict management operations, protect configuration and source, expose diagnostics and support operator recovery. | Verify access boundaries and prevent a client resume from clearing a system halt. |

## Delivery and recovery rehearsal

Record the service and container revisions with the target environment. Submit baseline A then replacement B through an independent client. Lose a completion notification, reconnect and read both. Rehearse a service rollout with an active pod and verify that it keeps its attempt identity. Restore retained data and check source, configuration and measurements. Record failure evidence before removing disposable resources. See [T03, T06, T07 and T10](tests.md).
