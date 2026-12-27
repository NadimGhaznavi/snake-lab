# E3 · DBA handoff for snakelab4/dev

BMOps owns [approval and switching](https://github.com/NadimGhaznavi/bmops/blob/v0.7.0/docs/attempts.md). The DBA controls both catalogues at `db.lab.osoyalce.com:3306`. The [owner](../../docs/e3.md) has no target selector. No changes to existing histories, 3.x or Ax3l are part of initial provisioning.

## Prepare the selected catalogue

1. Match both registries to the reviewed tag, commit and digest. From that checkout run `sha256sum -c deploy/e3/migration.sha256` for both DDL files, four module sources and two configurations. Record the prior state. Apply DDL once to an empty catalogue. For partial DDL stop and reconcile with the DBA. Never clear a history or replay DDL on return.
2. Use the [migration grant](grants.json) on that catalogue alone. Apply [catalogue](../../prototypes/e1/catalogue.sql) then [execution](../../prototypes/e2/execution.sql). Verify ten InnoDB tables, keys and `utf8mb4_unicode_ci` with MariaDB JSON semantics. Expect model, replay and training sequences at 1, only slot 1 free and unhalted, remaining tables empty. Remove migration access.
3. Under DBA control populate `e3_approval` singleton 1 closed. Record the issued history, fresh 32-character lowercase hex revision, actual catalogue, cluster UUID and distinct registrar, controller and sidecar login names. Primary uses `bmdevsnakelab4`. Control uses the separately assigned suffix on this same cluster. Verify these against the private operator record and effective session identity. On return preserve all data and advance the closed row to a fresh approval.
4. Review [runtime grants](grants.json), inherited rights and sources separately per history. Deny access to the other catalogue in both directions. Exclude enrollment, migration, intervention and grant rights. Only persistence inserts results. Runtime accounts can update only `write_seq` on the approval row. Verify private delivery, TLS 1.3, server identity, `DATABASE()`, `CURRENT_USER()`, cluster UUID and synchronized reads after reconnect. Open only the matching row before BMOps activates the prepared offer. Any mismatch holds activation.

## Restricted delivery

The registrar and controller run separately with their own direct private directories under `/run/snakelab4/registrar` and `/run/snakelab4/controller`. Each directory belongs to its consumer with mode 0700. Use regular single-link 0400 files `value` (64 lowercase hexadecimal bytes), `ca.pem` and `binding.json` containing the approved `history`, `approval_revision`, `role` (registrar or controller), `database` and `user`. Revoke registration rights after source readback and stable next versions 2, 3, 2.

BMOps stages only `value` and `ca.pem` in `/private/database` for the sidecar. It supplies the approved login and immutable `BMOPS_HISTORY`, `BMOPS_APPROVAL_REVISION` and `BMOPS_DATABASE`. The learner has no database access. [Session verification](../../prototypes/e2/interface/PodDb.py) runs independently of the operator receipt.

## Close before switching

1. Record the BMOps drain event for the current revision. Compare and change that same open row to draining in a transaction. Every application write locks and updates the same row, including registration, reservation and claim. A conflicting commit requires reconciliation. Retain original delivery while the [controller](../../prototypes/e3/activity/Controller.py) resolves existing work.
2. Preserve exports and verify committed results by original ID. Confirm all BMOps UIDs retired. Begin the DBA closure transaction with a synchronized read (`wsrep_sync_wait=1`) of singleton 1 using `SELECT ... FOR UPDATE`. Require the matching draining revision, slot 1 empty and unhalted, no outstanding reservation, claim, uncertain outcome or unretired pod, then change exactly one row to closed. [Closure tests](../../tests/test_e3_controller.py) exercise this boundary. A free slot alone cannot authorize a switch.
3. Withdraw old grants, end old sessions and remove previous delivery. Provide BMOps with protected evidence for the drain event and revision, closed fence, resolved claims, reconciled UIDs, withdrawn writers and preserved results. Hold on missing evidence. Repeat preparation with a fresh revision even for the same image or a return to primary.
