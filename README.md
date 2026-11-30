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

## Install the collection

```bash
ansible-galaxy collection install oreol.mgmt
```

### Update the collection

```bash
ansible-galaxy collection install oreol.mgmt --upgrade
```