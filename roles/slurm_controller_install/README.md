# slurm_controller_install

Refreshes APT and installs `slurmctld`, `slurm-client`, and `munge` on the selected
hosts. No Slurm configuration or explicit service management is performed.
Package installation follows the distribution's normal service behavior.

```bash
omgmt run playbook --name slurm_controller_install --hosts slurm_controllers
```

Run this playbook independently, or use [slurm_install](../slurm_install/README.md)
to select controller and worker roles from inventory groups.
