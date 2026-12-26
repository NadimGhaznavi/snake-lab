# UC-DB-SERVER · Save a complete domain change

[Project scenarios](../README.md) · [bmforge-db-server](../../../.agents/skills/bmforge-db-server/references/specification.md) `__SPEC_VERSION__` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the project goal and record the decision before treating it as approved.

## Use case

A caller submits a change and can read the committed result. If a required write fails, the caller sees a failure and no partial change.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

An activity requests a domain operation. The data interface owns the transaction and returns domain values.

## Design

Compose the domain database interface with the unchanged DbMgr. Keep SQL and transaction handling in the data layer. Record infrastructure ownership and the separate migration identity. Verify that runtime cannot alter the schema.

**Pinned references only** — [`DbMgr.py`](../../../.agents/skills/bmforge-db-server/assets/DbMgr.py) · [`VisitDb.py`](../../../.agents/skills/bmforge-db-server/references/source/mycount/mycount/interface/VisitDb.py)

Use the cluster DNS name, trusted CA and verified TLS 1.3 for TCP.

## Acceptance

Read back a committed change. Induce a failure mid-transaction and query the previous state from a separate connection. Check the negotiated TLS session and reject untrusted, expired, wrong-host and downgrade cases.

**Evidence** — Not run. Link tests and record the revision and observed results.

## Artifacts

Link the domain operation, schema, manager and transaction tests.
