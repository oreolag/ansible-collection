# slurm_install_controllers

Requires a valid shared MUNGE key before refreshing APT and installing
`slurmctld`, `slurm-client`, and `munge` on the selected hosts. Replaces the old
`slurm_controller_install` playbook and role name.

In the selected cluster's `group_vars/all/main.yml`, configure:

```yaml
slurm:
  munge_key_base64: !vault |
    $ANSIBLE_VAULT;1.1;AES256
    ...your encrypted Base64-encoded MUNGE key...
```

Commented examples do not define the key. An undefined, empty, malformed, or
incorrectly sized key stops the playbook before package installation. The
Base64 value must encode 32-1024 bytes. Whitespace from line wrapping is accepted.
Key validation suppresses secret output and reports a fixed, nonsecret error.
The same guard applies when using the role directly.

Supply Vault credentials using an existing password source, for example a private
`ANSIBLE_VAULT_PASSWORD_FILE`, then run:

```bash
omgmt run playbook --name slurm_install_controllers --hosts slurm_controllers
```

Select the intended controller host or inventory group explicitly with `--hosts`.
The group name above is an example, not a required name. The playbook does not
select hosts from the CMDB or infer controller assignments. The public playbook
aborts all selected hosts if key validation fails on any of them.

Multiple controllers in the same MUNGE security realm can and must share its
key, as do their workers. See the [MUNGE key documentation](https://github.com/dun/munge/wiki/Man-8-mungekey).
This role does not configure primary/backup Slurm controllers or choose between
them. Plural naming allows selecting multiple controller hosts for installation.

The role itself validates the inventory key and installs packages. The matching
playbook then runs [slurm_install_munge](../slurm_install_munge/README.md) to
deploy `/etc/munge/munge.key`, enable/start MUNGE, and verify local credentials.
Changed keys trigger a MUNGE restart. Slurm configuration and explicit activation
of `slurmctld` remain separate subsequent steps.
