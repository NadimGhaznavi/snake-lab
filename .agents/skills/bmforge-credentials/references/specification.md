---
title: Application Credentials
lang: en
locale: en-US
language_name: English
component_id: "bmforge.credentials"
spec_version: "0.3.0"
spec_status: "draft"
translation_key: bmforge-component-credentials
---

**Every new project declares its non-database credential requirements.** An empty declaration
needs no network service. An authorized operator provisions credentials using
Kerberos and FreeIPA Vault. The application reads only the delivered files.
Neither startup nor ordinary removal needs a Vault connection.

## Manifest and ownership

Bootstrap creates `credentials.json` and the project-owned scripts from
`components/templates/credentials/`. Keep the manifest with the source
checkout so credentials can be retired even after the installed copy is gone.
Use the same project, realm, cluster context and resource owner on repeat runs.
Use a separate manifest and unique vault names for each environment and role.
If a project ships both distributions, keep each deployment's credential
inventory separate. Never decommission credentials still in use.
Never give a client the server's manifest or a provisioner keytab.

```json
{
  "project": "example",
  "credentials": {
    "signing": {"type": "secret", "vault": "example-prod-signing"},
    "token": {"type": "external", "vault": "example-prod-token"}
  }
}
```

Use unique lowercase keys. Never put values, inline passwords, arbitrary
commands or administrator credentials in the manifest. The installer rejects
duplicate keys, repeated vaults, database declarations and unknown fields.

| Type | Provisioning | Confirmed revocation |
| --- | --- | --- |
| `secret` | Generate a random 256-bit application secret once and reuse its vault | Remove delivery and dedicated vault |
| `external` | Retrieve a pre-staged issuer-owned secret such as an API token, certificate, SSH key, registry credential or service keytab | Remove only the application's delivery. The issuer owns revocation and the source vault |

An application-owned principal, certificate or token requires an explicit
issuer operation and verification in the consuming project. Do not classify
it as external merely to skip that work. Destroying a copy cannot invalidate
an issued credential. Never remove shared accounts, CA keys, registry
publisher credentials, the DBA's login or the Kerberos identity used to provision.

## Database boundary

[BMOps]({{ site.baseurl }}{% link pages/component-bmops.md %}) owns database passwords, delivery,
source policy, grants and retirement. Never declare those credentials here,
including as external secrets. Reject database entries and DBA options
before any provider calls. Preserve database access on decommission.

## Provisioning and delivery

Use an enrolled Linux provisioner with an existing ticket in the intended
realm and an operational Key Recovery Authority. Use one standard vault per
secret in FreeIPA's shared container. Restrict vault access to the responsible
provisioner. Standard vault members can archive as well as retrieve.
Use a vault-specific ownership description bound to the project, key and
declaration. Refuse an unrelated vault, unexpected type or empty secret.
Review [FreeIPA vault types and permissions](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/working_with_vaults_in_identity_management/vaults-in-idm)
before authorizing access.

- Native provisioning as root writes `/etc/<project>/credentials/<key>/value`.
  An unprivileged owner uses `~/.config/bmcredentials/<project>/<key>/value`.
  Use private directories (0700) and atomic files (0600). Provide the
  service with only its own file through the service manager or run as
  the intended credential owner. Keep all copies outside managed data trees.
- A `namespace` selects a dedicated Kubernetes Secret named `<project>-<key>`
  with one field, `value`. Verify the target context and namespace, restrict
  RBAC and enable K3s encryption at rest. Mount it read-only in just the
  consuming container. Keep workload deployment and restart separate.
- Keep all values out of arguments, logs, images, build contexts, diagnostics,
  CMDB and version control. CMDB may inventory non-secret ownership and
  expiry metadata. Never import BMForge at runtime.

## Operator commands

Run from the source checkout.

```sh
scripts/credentials.sh status
scripts/credentials.sh provision --check
scripts/credentials.sh provision
scripts/credentials.sh verify
scripts/credentials.sh rotate --key signing --check
scripts/credentials.sh revoke --key signing --check
```

`status` reports presence and delivery consistency. `verify` fails on missing
or mismatched deliveries. Test effective application access separately through
its readiness check. Provision creates only missing resources and reconciles
delivery. Upgrade verifies without rotation. Rotate and revoke require a
single key and explicit project-name confirmation. Use `--check` to preview
without confirmation or writes. Revoke only after stopping consumers and
removing dependent grants. Reissue external credentials with their issuer.

Ordinary removal retains credentials. Native uninstall with confirmed
`--decommission` retires only declared non-database credentials after
local cleanup. For a container, use explicit single-key revocation after
checking all consumers. Serialize operations and stop on ownership drift.

## Approved runtime modules

Python 3.10+ on Linux with `argparse`, `base64`, `hashlib`, `json`, `os`,
`pathlib`, `re`, `secrets`, `subprocess`, `sys` and `tempfile`. Use POSIX sh
and dirname. Require `ipa` and `kubectl` only for operations using
the corresponding system. Keep the literal `bmforge.credentials` 0.3.0
marker in the project helper. No daemon, runtime vault client or Python
package installation is required.

## Acceptance checks

1. An empty manifest works offline. Reject duplicates, embedded values,
   database accounts and administrator options before side effects.
2. Provision and verify private delivery. Simulate issuer outage, missing
   and foreign targets. Refuse conflicting ownership and redact values.
3. Preview, cancel and confirm rotation and single-key revocation.
   Preserve issuer vaults and unrelated deliveries. Verify reinstall and
   confirmed native decommission, including after ordinary removal.
