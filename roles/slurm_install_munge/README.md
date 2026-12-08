# slurm_install_munge

Installs MUNGE, deploys the shared authentication key, enables/starts its service,
and verifies local credential encoding/decoding. Apply it explicitly to the
controller and assigned workers in the same MUNGE security realm.

This is authentication setup only. It does not configure Slurm, start
`slurmctld`/`slurmd`, or infer targets from the CMDB. The `slurm_install_controllers`
and `slurm_install_workers` playbooks call this role after installing their
respective packages. It can also be run independently using the
`slurm_install_munge` playbook.

## Inventory key

In your cluster's `group_vars/all/main.yml`, configure the controller's existing
binary MUNGE key, Base64-encoded and encrypted with Ansible Vault:

```yaml
slurm:
  munge_key_base64: !vault |
    $ANSIBLE_VAULT;1.1;AES256
    ...your encrypted Base64 value...
```

The same key must be supplied for the controller and its workers. Missing, empty,
invalid Base64, noncanonical padding, and decoded keys outside 32-1024 bytes are
rejected before package installation or key replacement. Secret validation and
key installation suppress output, including diffs. Use one shared Vault variable
rather than different per-host keys.

### Prepare the inventory value once

Do not generate a new key on each host. Reuse the existing key on the chosen
controller. On your administration computer, this example reads it over SSH
without printing the plaintext key and produces an encrypted variable:

```bash
(
  set -eu
  munge_key_base64="$(ssh user@controller \
    'sudo -n base64 --wrap=0 /etc/munge/munge.key')"
  test -n "$munge_key_base64"
  printf '%s' "$munge_key_base64" |
    ansible-vault encrypt_string --stdin-name munge_key_base64
)
```

Replace `user@controller` with your actual SSH destination. This assumes the
remote user can read the key using noninteractive sudo; a failure stops export.
Use your inventory's Vault password (the same one as Tailscale if both share a
password source), and paste the generated block under `slurm:`. Base64 is only
an encoding; Vault provides encryption. The playbook does not generate or export
keys automatically.

## Run

After updating the installed collection, for example:

```bash
omgmt run playbook --name slurm_install_munge --hosts slurm_controllers
```

Then target the assigned workers, using their existing group or explicit host
names. MGMT versions with the Slurm Vault integration prompt for the Vault
password unless a password source was already supplied. With older MGMT, use an
existing Vault source such as a private `ANSIBLE_VAULT_PASSWORD_FILE`.

The role installs `munge` using APT with automatic package service starts
suppressed. It protects `/etc/munge` as `munge:munge` mode `0700`, restores the
exact binary key to `/etc/munge/munge.key` as `munge:munge` mode `0600`, then enables
and starts `munge`. A changed installed key or its file attributes triggers one
restart. The key is decoded through a root-private temporary file, removed even
when key installation fails. Plaintext key material is not passed as a command
argument. Existing independently generated host keys are replaced by the shared
inventory key; reruns with the same key do not restart MUNGE.

Temporary staging-file creation/removal reports changes on each normal run.
Check mode validates the key and previews package/directory/service tasks, but
skips binary key staging/replacement and credential testing. On a fresh host,
check mode may lack the package-created `munge` user needed for later previews.

## Verify

The role runs a local `munge -n | unmunge` check after startup. Cross-host
credential verification remains a separate acceptance test once the controller
and assigned workers have been configured. This role does not prove Slurm job
execution or worker-to-controller authentication by itself.

Clock synchronization and consistent user identities across the security realm
remain prerequisites. Key replacement can affect other services already using
MUNGE, so apply it only to the intended realm.

References: [MUNGE key management](https://github.com/dun/munge/wiki/Man-8-mungekey),
[MUNGE installation](https://github.com/dun/munge/wiki/Installation-Guide).
