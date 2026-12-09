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

This initial role writes configuration only. It does not install packages,
configure MUNGE, start/restart services, create state directories, enforce
reservations, or map memory/NUMA resources. Run the installation playbooks first.
The initial `debug` partition schedules CPUs with a ten-minute job limit.
Service preparation and activation remain a separate step.
