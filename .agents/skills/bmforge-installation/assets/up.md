# UC-INSTALLATION · Install and retire an application

[Project scenarios](../README.md) · [bmforge-installation](../../../.agents/skills/bmforge-installation/references/specification.md) `__SPEC_VERSION__` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the project goal and record the decision before treating it as approved.

## Use case

An operator installs a native release, upgrades it and eventually removes owned state. A failed upgrade must not record the attempted version as successful.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

The operator selects a role. Installation checks prerequisites, applies owned resources and records success last. Credential retirement is a separate decision.

## Design

Use the project lifecycle scripts. A native install records its installation manifest. Keep infrastructure outside local state trees. Preserve databases and grants on removal. Confirm any retirement of owned non-database credentials separately.

## Acceptance

For a native install, force an upgrade failure and verify the previous version record. Check removal and credential retention separately.

For a Python application, verify the deployed interpreter imports the
project's pinned BMUml package when the development checkout is unavailable.

**Evidence** — Not run. Link tests and record the revision and observed results.

## Artifacts

Link the lifecycle tests and role configuration. Generated scripts start as stubs.
