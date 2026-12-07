# slurm_install

Installs packages only, selecting roles using the selected hosts' inventory groups:

| Inventory group | Role | Packages |
| --- | --- | --- |
| `slurm_controllers` | `slurm_controller_install` | `slurmctld`, `slurm-client`, `munge` |
| `slurm_workers` | `slurm_worker_install` | `slurmd`, `slurm-client`, `munge` |

```bash
omgmt run playbook --name slurm_install \
  --hosts 'slurm_controllers:slurm_workers'
```

Each role refreshes APT and installs missing packages. A host in both groups gets
both sets of packages. Hosts in neither group are rejected.

This is the package-installation step only. Slurm configuration, shared MUNGE
authentication, and explicit service enable/start tasks are not included yet.
Package installation follows the distribution's normal service behavior.
