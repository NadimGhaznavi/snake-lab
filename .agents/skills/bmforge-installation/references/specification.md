---
title: Installation Lifecycle Component
lang: en
locale: en-US
language_name: English
component_id: "bmforge.installation"
spec_version: "0.6.0"
spec_status: "draft"
translation_key: bmforge-component-installation
---

**Component ID:** `{{ page.component_id }}` · **Specification:** `{{ page.spec_version }}` ({{ page.spec_status }})

## Purpose and scope

**This contract covers native applications and libraries.** Complete and test
install, upgrade and uninstall for every supported native role before release.
[Containerization]({{ site.baseurl }}{% link pages/component-containerization.md %})
owns image publication separately. A project may support both distributions.

Use [Installation Scripts]({{ site.baseurl }}{% link pages/installation-scripts.md %}) and [CMDB Compliance]({{ site.baseurl }}{% link pages/cmdb-compliance.md %}) as companion contracts. Publishing Git tags with `new-release.sh` is not installing a release.

## Approved runtime modules

Keep the existing source-file `templates/project/scripts/install.py` and its thin Bash wrappers for a simple source-only, library or CLI installation. Its complete reusable infrastructure imports are fixed:

| Origin | Python module | Purpose |
| --- | --- | --- |
| stdlib | `argparse` | Commands, `--help`, `--check` and validation |
| stdlib | `importlib.util` | Load the project CMDB and credential helpers by file path |
| stdlib | `json` | Manifest and other structured installation records |
| stdlib | `os` | File permissions and atomic writes |
| stdlib | `pathlib` | Paths and source/target ownership checks |
| stdlib | `shutil` | Copying and filesystem management |
| stdlib | `tempfile` | Atomic replacement of managed installation files |
| stdlib | `subprocess` | Create and synchronize the application-owned production Python environment |

For an explicitly required role-aware client/server installer, **approved optional stdlib modules** are `grp`, `ipaddress`, `re`, `secrets`, `subprocess`, `sys`, `time`, `tomllib`, `urllib.error` and `urllib.request`, as demonstrated in DevLog's pinned `deploy.py`. Import only those needed for the chosen role and lifecycle. No Flask, Click/Typer, Fabric, Ansible, new deployment daemon or third-party installer framework may be introduced without user approval and a specification revision. Installed application packages and their dependencies follow the selected application component contracts, not the installer module allowlist.

## Mandatory installation footprint

**Every successful native installation owns a directory at the application constant `D<Name>.BASE_DIR`, normally `/opt/prod/<lowercase-app-name>`.** This includes client-only machines and installations where the useful payload is only a Python module or an executable.

- Record the **last successfully installed version** as plain text at `<BASE_DIR>/.deployment-version`, matching the literal `D<Name>.VERSION` (and the package's declared version, when applicable). Never advance the marker before install/upgrade verification succeeds.
- Keep a readable copy of `<app>/constants/D<Name>.py` in the installation, so CMDB can inventory the name, version and declarations without importing application modules or depending on a running service.
- Record ownership with the existing `<BASE_DIR>/.installation-manifest.json`. The installer must distinguish its managed files from configuration, credentials and user data. A minimal custom library or CLI may install only its metadata, executable/package artifact and any necessary configuration.
- If an installation has **multiple roles**, record the installed role in `<BASE_DIR>/conf/installation.json` (e.g. `{"role":"client"}` or `{"role":"server"}`). Keep that record after upgrade; do not infer role from the host or re-select the opposite role. A single-role project needs no artificial role switch.
- The application-owned installation's marker is authoritative for what was *successfully installed*, not what is currently checked out in Git, nor what was merely built. Uninstall removes active managed files and the successful-version marker; only credentials survive among owned resources. Keep a safe ownership tombstone only if unrelated files prevent directory removal.

For the smallest library-only project, use the existing installer with a focused source list, **not a second installer framework**. The `COPY_TREES` and `COPY_FILES` configuration can install just the canonical constants/marker plus a package artifact if the application's actual packaging places executable code elsewhere. Validate that the named artifact is installed and usable before writing the success marker. Avoid pretending the metadata marker itself installed an absent package.

## Python runtime isolation

**Python application baseline.** Include the PyPI package `bmuml==1.2.0` in
the application's `requirements.txt` and `bmuml` in `RUNTIME_IMPORTS`.
Use Python 3.10 or newer. The package supplies the UML browser assets.
Each application owns its installation. The installer itself uses only
the approved infrastructure imports above.

**Production is self-contained:** a checkout such as `/opt/dev/<slug>` is a deployment input, never a runtime dependency. For Python applications with third-party requirements, configure the existing installer with `REQUIREMENTS_FILE = "requirements.txt"`, `SYSTEM_PYTHON = "/usr/bin/python3"` (or another explicit host interpreter outside `/opt/dev`), and `RUNTIME_IMPORTS` covering service, client and third-party modules. Keep `REQUIREMENTS_FILE = None` for applications that need no Python package environment. Do not add another deployment framework.

### Installation and upgrades

1. Before **any** filesystem or service changes, both the real action and read-only `--check` verify the same prerequisites: the host Python interpreter, `venv` and `ensurepip` modules, valid dependency declarations, and the ownership and integrity of any existing venv. `--check` creates no directories, installs no packages, stops no services and writes no manifests. On Debian, the host may need `python3-venv`. Do **not** require PyZMQ or other application packages globally.
2. Copy the declared `requirements.txt` to `<BASE_DIR>`. Create `<BASE_DIR>/.venv` with the **host** Python, or reuse the owned environment on upgrade. Reconcile pinned requirements using `<BASE_DIR>/.venv/bin/python -m pip install --upgrade -r <BASE_DIR>/requirements.txt`, then execute `python -m pip check` and configured `RUNTIME_IMPORTS` from `<BASE_DIR>` with development `PYTHONPATH`/`PYTHONHOME` removed. Plain pip upgrade does not remove orphan packages; projects requiring strict pruning must implement and test it separately.
3. Reject editable dependencies and references to `/opt/dev` in requirement declarations. Ignore `.venv` in Git and copied source trees. Record `"venv_owned": true` in `.installation-manifest.json` **before** creating an environment so partially failed installs remain uninstallable. Refuse unowned, damaged or development-backed environments; uninstall removes the owned venv along with application configuration and data. Preserve unrelated files. No venv is created when `REQUIREMENTS_FILE = None`.
4. Prepare dependencies and validate imports **before** starting or restarting services. The application's deployed CLI/health probe and actual service health check must succeed **before** updating `.deployment-version`. A failed pip install, import, activation or health check must leave the last-successful marker unchanged. The starter file copier performs package/import checks, while actual services still need project-specific lifecycle and health work; file replacement is not a transactional rollback.

### All production entry points

Use the installed interpreter and installed code **everywhere**: systemd service, client/CLI launchers, Fail2ban actions, startup probes and health checks. For a package `<slug>`:

```ini
[Service]
WorkingDirectory=/opt/prod/<slug>
ExecStart=/opt/prod/<slug>/.venv/bin/python -B -m <slug>
```

```bash
#!/usr/bin/env bash
set -euo pipefail
cd /opt/prod/<slug>
exec /opt/prod/<slug>/.venv/bin/python -B -m <slug>.client "$@"
```

Fail2ban and health probes should call the deployed client launcher or explicitly use the same deployed Python. The system interpreter creates the environment; it **must not** run the production application. Never use `/usr/bin/python3` or bare `python3` for deployed runtime entry points, developer `PYTHONPATH`, editable packages or direct references into `/opt/dev`.

### Verification and coverage

Test installation, repeated installation, dependency upgrades, failed dependency installation and imports, read-only `--check`, manifest ownership, data removal and credential reuse. Use disposable filesystems and a **real** installed test dependency (an offline wheel or controlled package index), not just a mocked subprocess that always succeeds. Hide or move the checkout after installation, and verify deployed service/client imports, startup and health still work. Inspect generated systemd units, scripts, Fail2ban actions and documentation for lingering system-Python or development paths.

## Entry points and installation roles

Three executable entry points are **always mandatory** in the application repository:

| Entry point | Required behaviour |
| --- | --- |
| `scripts/install.sh` | Perform first installation using the explicitly selected topology and prerequisites |
| `scripts/upgrade.sh` | Upgrade an existing installation; retain role, configuration, credentials, persistent data and user-facing commands |
| `scripts/uninstall.sh` | Remove local code, links, units, schedules and owned state. Retain credentials and infrastructure |
| `scripts/uninstall.sh --decommission` | Perform the same cleanup and explicitly revoke owned non-database credentials after confirmation |

An application supporting both a client and a server on **different machines** may also provide `scripts/install-server.sh` as a fourth entry point. In that topology, follow DevLog's established names: `install.sh -server HOST` installs **only the client**, while `install-server.sh` installs the server plus any local client functionality the app explicitly requires.

- **Operation-specific dependency preflight:** before any host changes, check each external executable actually required by that operation and installed role. `--check` must use the **same prerequisite checks** without making host changes. Do not require the `mariadb` administration client for application deployment. Test both false success and false refusal paths.
- **Client install:** install only the client's declared executables, Python dependencies, endpoint configuration and version marker. Its **installed CMDB metadata must describe the client role**, not advertise server databases or local listeners absent from the client. If source constants describe the full server, generate a client-specific *installed metadata copy* while keeping the original source and canonical version/codename unchanged. It **must not** provision MariaDB, create systemd services/accounts, write server-only credentials or install server-only dependencies. Validate its `-server` host before making changes; it need not be reachable at installation time.
- **Server install:** install the server's declared services and local client only where required. Validate database permissions, service files and readiness and register owned resources for eventual uninstall. Do not copy credentials into the client package.
- **Upgrade:** inspect the existing installation identity and preserve its role. A client stays a client and a server stays a server, with no opportunistic conversion. Preserve endpoint settings, secrets and data. If a new release cannot start, retain the last-successful version marker and implement the app's required rollback or explicit recovery.
- **Uninstall** stops writers and removes only the role's local installation and exclusively owned state. Preserve infrastructure identities, enrollment, databases, grants, deliveries, volumes and data for reinstall, including with `--decommission`.
- **Decommission** through the same command with `--decommission`. Preview the entire inventory with `--check`. Verify ownership on both sides and require the operator to enter the project name before the first change. Revoke credentials last. Permit decommission after ordinary uninstall from the separate source checkout. Missing resources are already removed. Fail visibly on unverifiable ownership, failure or partial completion.

## Native resource and credential ownership

Use the [credentials skill]({{ site.baseurl }}{% link pages/component-credentials.md %})
for non-database credentials only. For [BMOps]({{ site.baseurl }}{% link pages/component-bmops.md %}) deployments,
keep delivery and persistent infrastructure outside STATE_DIRS. Require
operator verification and any approved migrations before workload activation.
Fail closed on missing delivery and verify application access before marking
success. Install provisions only declared non-database credentials. Verify existing delivery on upgrade. A plain uninstall
must work without access to Vault. Keep application credentials outside
configuration and data trees.

The native template records exclusive `STATE_DIRS` (initially `conf` and
`data`) before deployment. Do not adopt pre-existing trees or derive deletion
authority from a CMDB inventory. Validate paths, ownership, symlinks and
mounts before recursive cleanup. Implement and test any additional resources
owned by the actual application, including service units, before enabling deployment.

## Application-build workflow

1. **At bootstrap**, include `templates/project/requirements.txt` with the canonical release/lifecycle templates and this pinned skill. Verify the generated pin and deployed import list. Attachment preserves existing dependency files and reports the required package for owner-approved adoption. Keep `DEPLOYMENT_READY = False`; never execute an installer, create `/opt/prod` directories or modify the host while merely preparing a repository.
2. **When application requirements are known**, decide installation topology: single-role, library/CLI-only or client/server. Use the original `scripts/install.py` for simple file deployments. Where explicitly needed, adapt DevLog's role-aware Python `deploy.py` pattern and tiny shell wrappers, not its product-specific commands or credentials.
3. Configure the application-owned payload, `BASE_DIR`, role marker if applicable, dependency groups and the state paths owned exclusively by the application. Only then enable readiness and implement **all three** lifecycle operations and any selected `install-server.sh`.
4. Add tests for each role and each operation in disposable directories. Simulate failure after staging and before readiness, and check the marker/version and rollback boundary. For any real systemd/database changes, test in an explicitly disposable environment.
5. Before the **first release**, verify that deployment is truly enabled, source files are committed, all mandatory entry points are executable, `--help` works without privilege, and normal install/upgrade/uninstall plus `--check` semantics are tested. `new-release.sh` only checks some preflight mechanics: its success does **not** prove the installer was implemented.
6. Apply the literal `BMFORGE_COMPONENT = {"id": "bmforge.installation", "spec_version": "0.6.0"}` marker in the owning installation Python module. A marker alone does not certify readiness.

## Frozen reference examples

- **BMForge's own source-file installer**, `templates/project/scripts/install.py`, thin `install.sh`, `upgrade.sh`, `uninstall.sh` wrappers and tests in `tests/test_installation.py`: reusable managed-file ownership, safe uninstall and the successful-version marker. Use this as the normal starting point.
- **DevLog** `NadimGhaznavi/devlog` at commit `e236654caff205700b2d84531d32df51ca42cb8f`, locally frozen under `components/reference/devlog/`: `scripts/deploy.py`, `install.sh`, `install-server.sh`, `upgrade.sh`, `tests/test_deployment.py` and `docs/architecture.md`. These illustrate client/server role separation, a persisted role, release directories and a `current` pointer.

**The pinned DevLog revision does not contain `scripts/uninstall.sh`, and its role-specific installer does not implement that operation.** Treat this as an identified **gap** to prevent in new projects, not as a complete install/upgrade/uninstall template. Do not modify DevLog or copy its product-specific database provisioning into other applications.

## Acceptance checks

1. The fresh repo contains the three executable entry-point scripts plus the configured reusable helper. Bootstrapping itself changes **no installed machine state**.
2. A minimal library-only installation creates `BASE_DIR`, a readable app identity, an ownership manifest and `.deployment-version` without creating a database or service.
3. Installing twice is safe according to the application's declared policy; an upgrade preserves user data, config, credentials and the installed role.
4. Client-only `install.sh -server HOST` refuses missing/invalid hosts before side effects, installs no server-only resources, remembers the endpoint, and does not advertise local server resources in installed CMDB metadata. Refuse missing application prerequisites before mutation. A BMOps deployment requires verified delivery and workload health without administrator tools.
5. Where selected, `install-server.sh` installs the service and any local client deliberately; separate client and server dependencies and tests remain separate.
6. Upgrades retain client/server roles and record the new version only after verification. Failures do not falsely report success; an application with rolling activation verifies its rollback or recovery contract.
7. Preview both uninstall modes without changes. Prove normal and repeated uninstall erase only owned local state and configuration while retaining credentials. Reinstall with the same credentials. Reject foreign ownership and wrong confirmation before mutation. Test immediate, delayed and repeated decommission.
8. Installation metadata and `pyproject.toml` package version (when present) match the literal `D<Name>.VERSION`. The standard `new-release.sh` updates both together and rejects drift before merging. Successful installation markers never claim an uninstalled or failed version.
9. Python applications must use `<BASE_DIR>/.venv/bin/python` for **every** service, client, Fail2ban and health entry point, with no runtime references to `/opt/dev`. Verify package isolation, failure handling, manifest ownership and operation with the checkout unavailable.
10. No alternate installer framework, direct app-to-app imports or new dependencies were introduced without explicit approval. Tested installation and release processes remain separate.

---

[Installation Scripts]({{ site.baseurl }}{% link pages/installation-scripts.md %}) · [Codex Skills]({{ site.baseurl }}{% link pages/codex-skills.md %}) · [Back to BMForge]({{ site.baseurl }}{% link index.md %})
