"""Exercise role ordering and handlers locally; replace systemd with file markers."""
from pathlib import Path
import os
import subprocess
import tempfile
import yaml

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory:
    work = Path(directory)
    (work / 'cmdb').mkdir()
    (work / 'cmdb/slurm.yml').write_text(yaml.safe_dump({'controllers': [
        {'name': 'controller', 'ip': '10.0.0.1', 'cluster_name': 'test', 'workers': ['worker']}
    ]}))
    worker_file = work / 'cmdb/worker.yml'
    worker_file.write_text('devices:\n  cpu:\n    count: 2\n')
    (work / 'hosts').write_text('[all]\ncontroller ansible_connection=local\nworker ansible_connection=local\n')
    tasks = yaml.safe_load((root / 'roles/slurm_configure/tasks/main.yml').read_text())
    handlers = yaml.safe_load((root / 'roles/slurm_configure/handlers/main.yml').read_text())
    # Redirect all file mutations to the disposable fixture; preserve role conditions.
    for task in tasks:
        if 'ansible.builtin.include_tasks' in task:
            task['ansible.builtin.include_tasks'] = str(root / 'roles/slurm_configure/tasks/worker.yml')
        for module in ['ansible.builtin.file', 'ansible.builtin.template']:
            if module not in task:
                continue
            args = task[module]
            args.pop('owner', None)
            args.pop('group', None)
            key = 'path' if module.endswith('.file') else 'dest'
            args[key] = str(work / '{{ inventory_hostname }}') + args[key]
            if module.endswith('.template'):
                args['src'] = str(root / 'roles/slurm_configure/templates/slurm.conf.j2')
        if 'ansible.builtin.systemd_service' in task:
            args = task.pop('ansible.builtin.systemd_service')
            assert args['enabled'] is True and args['state'] == 'started'
            task['ansible.builtin.copy'] = {
                'dest': str(work / ('{{ inventory_hostname }}-' + args['name'] + '-enabled')),
                'content': 'started\n', 'mode': '0600'}
    for handler in handlers:
        args = handler.pop('ansible.builtin.systemd_service')
        assert args['state'] == 'restarted'
        marker = str(work / ('{{ inventory_hostname }}-' + args['name'] + '-restarts'))
        handler['ansible.builtin.shell'] = 'echo restart >> ' + marker
    play = [{'hosts': 'all', 'gather_facts': False,
             'vars': yaml.safe_load((root / 'playbooks/slurm_configure.yml').read_text())[0]['vars'],
             'tasks': tasks, 'handlers': handlers}]
    (work / 'play.yml').write_text(yaml.safe_dump(play))
    env = dict(os.environ, ANSIBLE_LOCAL_TEMP=str(work / 'tmp'),
               ANSIBLE_REMOTE_TEMP=str(work / 'remote'),
               ANSIBLE_PYTHON_INTERPRETER='/opt/homebrew/opt/ansible/libexec/bin/python')
    def run():
        result = subprocess.run(['/opt/homebrew/bin/ansible-playbook', '-i', str(work / 'hosts'),
                                 str(work / 'play.yml')], env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout
    run()
    for host, service, spool in [('controller', 'slurmctld', 'slurmctld'), ('worker', 'slurmd', 'slurmd')]:
        assert (work / host / 'var/spool' / spool).is_dir()
        assert (work / f'{host}-{service}-enabled').is_file()
        assert (work / f'{host}-{service}-restarts').read_text().count('restart') == 1
    assert not (work / 'controller-slurmd-enabled').exists()
    assert not (work / 'worker-slurmctld-enabled').exists()
    assert 'changed=0' in run()
    worker_file.write_text('devices:\n  cpu:\n    count: 3\n')
    run()
    for host, service in [('controller', 'slurmctld'), ('worker', 'slurmd')]:
        assert (work / f'{host}-{service}-restarts').read_text().count('restart') == 2
    print('PASS: state directories, role-specific activation, change handlers, unchanged-run idempotence')
