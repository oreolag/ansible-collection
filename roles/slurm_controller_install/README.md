# slurm_controller_install

Refreshes APT and installs `slurmctld`, `slurm-client`, and `munge` on the selected
hosts. No Slurm configuration or explicit service management is performed.
Package installation follows the distribution's normal service behavior.

```bash
omgmt run playbook --name slurm_controller_install --hosts slurm_controllers
```

Select the intended controller host or inventory group explicitly with `--hosts`.
The group name above is an example, not a required name. The playbook does not
select hosts from the CMDB or infer controller assignments.

Worker packages are installed separately by the Oreol CLI installer on every
odev machine. Cluster configuration and authentication are separate steps.
