# slurm_install_workers

Validates `slurm.munge_key_base64`, refreshes APT, and ensures `slurmd`,
`slurm-client`, and `munge` are installed on the selected hosts. The matching
playbook then runs [slurm_install_munge](../slurm_install_munge/README.md) to
deploy the shared binary key, enable/start MUNGE, and test local credentials.

Worker packages are already included in the Oreol CLI installer. This role is
also useful for existing machines or to ensure the packages are present before
configuring authentication. APT's automatic service starts are suppressed;
this playbook does not configure Slurm or explicitly start `slurmd`.

Store the controller's Base64-encoded MUNGE key encrypted using Ansible Vault
in the selected cluster's `group_vars/all/main.yml`:

```yaml
slurm:
  munge_key_base64: !vault |
    $ANSIBLE_VAULT;1.1;AES256
    ...your encrypted Base64 value...
```

The same key must be used on the controller and assigned workers. An undefined,
empty, malformed, or incorrectly sized key stops installation before packages
are changed. The public playbook aborts all selected hosts if validation fails
on any of them. Key validation and installation suppress secret output.

After updating the installed collection, run:

```bash
omgmt run playbook --name slurm_install_workers --hosts odev_development_servers
```

Select only assigned workers, using the appropriate group or explicit hosts.
The example group name is not required, and the playbook does not infer targets
from the CMDB. MGMT's Slurm Vault integration prompts for a password unless an
explicit password source was supplied.

On each selected worker, verify:

```bash
systemctl is-enabled munge
systemctl is-active munge
sudo sha256sum /etc/munge/munge.key
munge -n | unmunge
```

Expect MUNGE to be enabled and active, the same key fingerprint as the controller,
and `STATUS: Success (0)`. These are local checks. Worker-to-controller credential
verification remains the separate shared-authentication test; Slurm service
configuration and job execution come afterward.
