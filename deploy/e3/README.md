# E3 · DBA review for Snake Lab 4.x development

Apply only after BMOps and DBA approval. The deployment unit is a single reviewed Git tag. Use the exact commit and tag verified for the image in `snakelab4/dev`. [The owner procedure](../../docs/e3.md) covers publication, registration and execution. No account material belongs here.

## Before changing anything

1. Compare the project, Git commit, tag and digest at both registries with the publication record. From the matching clean release root run `sha256sum -c deploy/e3/migration.sha256`. The manifest pins the two DDL files, four module sources and both configurations. Stop on drift.
2. Confirm the assigned catalog is **bmdevsnakelab4**, empty and isolated. Require a ready Primary Galera member, TLS 1.3 with server identity verification, synchronized reads, and database default `utf8mb4` with `utf8mb4_unicode_ci`. The earlier enrollment login had broader DML rights. Do not deliver it to either process. Verify effective grants including inherited roles and approved sources.
3. Record the pre-change state under the DBA change record. DDL can commit implicitly. Stop on an unexpected object, seed row or error. Preserve diagnostics and have the DBA reconcile partial application. Never drop existing data or blindly replay DDL.

## Migration order

| Step | Release input | Required state |
| --- | --- | --- |
| 1 | [Catalogue](../../prototypes/e1/catalogue.sql) | `e1_sequences` contains only model, replay and training at next version 1. `e1_modules` and `e1_rejections` are empty. |
| 2 | [Execution](../../prototypes/e2/execution.sql) | `e2_slot` contains only slot 1 with no simulation, no owner and halt off. Runs, attempts, pods, interventions and results are empty. |
| 3 | [Role grants](grants.json) | Verify nine InnoDB tables, key constraints and table collations. Preserve MariaDB's JSON binary collation. Remove temporary schema rights. Verify runtime sessions on reconnect. |
| 4 | [Registration](../../prototypes/e3/owner.py) | Use the registration identity from the reviewed checkout. Register the built-in model, replay and training at v1, then the reviewed recent replay at v2. Read back all four sources. Repeating registration must preserve versions. Next versions are 2, 3 and 2 respectively. |

The grant matrix is a review input. Its wildcard means only this empty catalog for the temporary migration identity. Apply no global grants, delegation, ALTER, DELETE or intervention rights to runtime identities. Registration, controller and sidecar accounts are distinct. The controller cannot insert results. Only the sidecar receives the restricted pod login. The DBA controls the separate intervention procedure. The controller can bind an identity once and record an eviction or assigned limit.

## Verification and recovery

Use a fresh independent reader to verify the seeded state. Verify `@@wsrep_sync_wait=1`, TLS, effective rights and current data after a member switch. Exercise denials and commit faults only in the approved demonstration. Local reproduction uses `venv/bin/python -B scripts/run-galera-tests.py --pod` with a temporary database and temporary accounts. It never applies DDL to the managed catalog.

For backout, stop new submissions, reconcile each recorded attempt and retain its history and result. The operator retires only confirmed demonstration resources by their exact identity. The DBA owns restoration of the isolated pre-change state and removal of temporary access. No change to Snake Lab 3.x or Ax3l 5.x is part of this package.
