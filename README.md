<p align="right">
<a href="https://github.com/oreolag/mgmt">MGMT</a>
</p>

<!-- <p align="center" style="margin-bottom: 0px;">
  <img src="https://github.com/oreolag/ansible-collection/blob/main/ansible_logo-removebg.png"
       align="center" style="width: 350px; height: auto;">
</p> -->

<h1 align="center">
  Oreol Ansible Collection
  <p align="center">
   <!--  <a href="https://galaxy.ansible.com/ui/repo/published/oreol/mgmt/"><img src="https://img.shields.io/ansible/collection/d/oreol/mgmt" alt="Ansible Collection Downloads" /></a> -->
    <a href="https://github.com/oreolag/ansible-collection/releases"><img src="https://img.shields.io/github/v/release/oreolag/ansible-collection" alt="Latest release" /></a>
    <a href="https://github.com/oreolag/ansible-collection/blob/main/LICENSE"><img src="https://img.shields.io/github/license/oreolag/ansible-collection" alt="License" /></a>
    <a href="https://github.com/oreolag/ansible-collection/graphs/contributors"><img src="https://img.shields.io/github/contributors/oreolag/ansible-collection?color=blue" alt="Contributors" /></a>
    <a href="https://github.com/oreolag/ansible-collection/stargazers"><img src="https://img.shields.io/github/stars/oreolag/ansible-collection?style=flat" alt="GitHub stars" /></a>
  </p>
</h1>

<!-- docs:ansible_collection_readme_intro:start -->
The Oreol Ansible Collection provides reusable playbooks and roles that help you set up, configure, and maintain the Linux hosts and heterogeneous computing resources in your Oreol cluster.

It brings together shared automation for software installation and system administration, while keeping each cluster’s inventory, variables, and configuration management database (CMDB) in its own repository.

The collection powers Oreol Management (`omgmt`) and can also be used directly with Ansible.
<!-- docs:ansible_collection_readme_intro:end -->

<!-- docs:ansible_collection_readme_installation:start -->
## Installation
The recommended way to use the collection is through Oreol Management (omgmt). It can also be used independently with Ansible. To install it, run:

```bash
ansible-galaxy collection install oreol.mgmt
```

### Updating the collection
To update an existing installation, run:

```bash
ansible-galaxy collection install oreol.mgmt --upgrade
```
<!-- docs:ansible_collection_readme_installation:end -->

<!-- docs:ansible_collection_readme_odev_management:start -->
## `odev` Management
The collection’s main focus is managing the lifecycle of Oreol CLI (`odev`), including installation, updates, configuration, and uninstallation through playbooks such as `odev_install`, `odev_update`, and `odev_uninstall`.

Detailed documentation and examples coming soon.
<!-- docs:ansible_collection_readme_odev_management:end -->

<!-- docs:ansible_collection_readme_cmdb_management:start -->
## CMDB Management
The configuration management database (CMDB) is an essential part of the Oreol environment. The collection provides playbooks for distributing and maintaining the cluster information used by `odev` and related tools.

Detailed documentation and examples coming soon.
<!-- docs:ansible_collection_readme_cmdb_management:end -->