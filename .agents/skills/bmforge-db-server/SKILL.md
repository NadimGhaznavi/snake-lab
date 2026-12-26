---
name: bmforge-db-server
description: Add MariaDB access to a Python application using BMForge's unchanged canonical DbMgr.py and application-owned domain *Db interfaces. Use for SQL storage, transactions and database-backed activities; never introduce an ORM.
---

# MariaDB DAL

Apply [our Unified Process](references/usdp.md).
Follow the [use-case realization](references/usdp/analysis.md#use-case-realization) to find which writes must succeed or fail together.

Read `references/specification.md`, `references/classification.md`, `references/engineering-contract.md` and `references/health-checks.md`. **Do not modify the canonical manager.**

1. Copy `assets/DbMgr.py` **byte-for-byte** into `<app>/interface/DbMgr.py`. The marker is `bmforge.db-server` spec `0.7.0`. All consuming apps using this spec have the same generic file.
2. Pin PyMySQL 1.2.0 or a reviewed later release. Resolve connection configuration outside the manager in the application, then inject those values. Use `db.lab.osoyalce.com:3306` for the cluster and supply an absolute read-only PEM CA path as `ssl_ca`. Require TLS 1.3 or later with verified chain and hostname for all TCP connections. Use `unix_socket` alone for explicitly local transport. Never downgrade or fall back. Do not insert application constants or configuration-file parsing into `DbMgr`.
3. Build only needed application-owned domain interfaces, such as `VisitorDb` or `MiningDb`, at `<app>/interface/<Name>Db.py`. Each composes a `DbMgr`, owns its own SQL and transactions, and never connects with PyMySQL independently.
4. Activities call named domain interface operations and entities carry records. SQL never goes in activities, entities, HTTP or ZMQ transport modules.
5. The health operation uses the application's configured connection, not a direct CMDB connection to MariaDB.
6. Inspect pinned examples `references/source/bmgeoip/.../GeoIpDb.py` and `references/source/mycount/.../VisitDb.py` only for the domain-interface pattern. Do not copy their schema or business logic.
7. Check the negotiated TLS version and cipher. Reject incorrect CA, hostname, expired certificate, TLS 1.2 and plaintext. Test parameters, transactions/rollback, per-worker resource lifetime and health. No ORM or alternative database driver without approval.
8. For database provisioning, follow [BMOps](references/engineering-contract.md#enterprise-it-services). Use delivered runtime credentials only. Test denied ALTER and GRANT. Keep migrations with the application and their execution with the DBA.
9. Pin `CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci` explicitly in database and table DDL. Ordinary character columns inherit that table default or explicitly name the same pair; preserve MariaDB JSON's type-defined binary collation as specified. The canonical manager pins the connection too. Audit effective database/table/column and connection settings, and test a cross-database text join without `COLLATE` workarounds. Database defaults do not convert existing columns: adoption by an existing app requires a reviewed upgrade and any necessary explicit migration, never automatic production changes.
