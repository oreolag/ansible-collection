# slurm_configure

Generate `/etc/slurm/slurm.conf` from the selected inventory's `cmdb/slurm.yml`
and `cmdb/<worker>.yml` files on the machine running Ansible.
Each controller catalogue entry defines an independent cluster. Each selected
host must match exactly one entry as its controller or a worker.

```yaml
controllers:
  - name: odev-slurm-01
    ip: 10.42.30.208
    cluster_name: oreol-01
    workers:
      - odev-development-01
      - odev-development-02
```

Edit the mapping list in `playbooks/slurm_configure.yml`:

```yaml
vars:
  slurm_worker_fields:
    CPUs: devices.cpu.count
```

The role resolves each dotted path in each worker's CMDB and renders the mapped
Slurm parameters automatically. Missing fields fail instead of using defaults.
`CPUs` must remain a positive integer. Additional direct mappings must resolve
to scalar values already in the units and format Slurm expects. GPU lists and
other structured data will need explicit transformations in a later step.

`NodeName` is the catalogue worker name. `NodeAddr` is the corresponding
inventory host's `ansible_host`, or its inventory name when unset. Each worker
must have one unambiguous inventory identity: a matching FQDN is preferred,
with the exact short name used as a fallback. Existing jump aliases may coexist
with the direct FQDN.

```bash
omgmt run playbook --name slurm_configure --hosts 'slurm_controllers:odev_development_servers'
```

Select the controller and all its workers to distribute identical configuration
throughout that cluster. Selecting fewer hosts only updates those hosts; worker
definitions still describe the whole cluster. Separate controller entries yield
separate configurations. Preview with Ansible `--check --diff` before applying.

The role creates `/var/spool/slurmctld` owned by `slurm:slurm` on controllers
and `/var/spool/slurmd` owned by `root:root` on workers, with mode `0755`.
It enables and starts `slurmctld` on controllers and `slurmd` on workers.
Configuration changes notify handlers that restart only the appropriate service.
An unchanged run leaves running services alone.

Run the installation playbooks first: packages and shared MUNGE authentication
must already be configured. This role does not install packages, configure
MUNGE, enforce reservations, or map memory/NUMA resources.
The initial `debug` partition schedules CPUs with a ten-minute job limit.

After applying, check `systemctl is-active slurmctld` on the controller and
`systemctl is-active slurmd` on each worker, then run `sinfo -N` to inspect
node registration. Running services alone do not prove that jobs can run.
