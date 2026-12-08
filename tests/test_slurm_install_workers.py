"""Exercise worker/MUNGE composition with disposable files and fake services."""
from pathlib import Path
import subprocess
import sys
import unittest

import yaml
import test_slurm_install_munge as munge_tests

ROOT = Path(__file__).resolve().parents[1]


class WorkerInstallTests(unittest.TestCase):
    def setUp(self):
        # Reuse the safe MUNGE fixture: no real APT, services, or /etc paths.
        self.fixture = munge_tests.MungeInstallTests('test_exact_binary_key_permissions_and_no_restart_on_repeat')
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.worker_marker = self.fixture.root / 'worker-packages'
        collection = self.fixture.root / 'ansible_collections/oreol/mgmt'
        worker_role = collection / 'roles/slurm_install_workers/tasks'
        worker_role.mkdir(parents=True)
        tasks = yaml.safe_load((ROOT / 'roles/slurm_install_workers/tasks/main.yml').read_text())
        self.assertEqual(tasks[0]['ansible.builtin.include_role'], {
            'name': 'oreol.mgmt.slurm_install_munge', 'tasks_from': 'validate'})
        package = tasks[1].pop('ansible.builtin.apt')
        self.assertEqual(package['name'], ['slurmd', 'slurm-client', 'munge'])
        self.assertEqual(package['state'], 'present')
        self.assertTrue(package['update_cache'])
        self.assertEqual(package['policy_rc_d'], 101)
        tasks[1]['ansible.builtin.copy'] = {'content': 'worker packages', 'dest': str(self.worker_marker)}
        (worker_role / 'main.yml').write_text(yaml.safe_dump(tasks, sort_keys=False))
        self.public_play = yaml.safe_load((ROOT / 'playbooks/slurm_install_workers.yml').read_text())[0]
        self.assertEqual(self.public_play['roles'], [
            'oreol.mgmt.slurm_install_workers', 'oreol.mgmt.slurm_install_munge'])
        self.assertTrue(self.public_play['any_errors_fatal'])
        play = yaml.safe_load(self.fixture.playbook.read_text())
        play[0]['roles'] = self.public_play['roles']
        self.fixture.playbook.write_text(yaml.safe_dump(play, sort_keys=False))

    def test_worker_packages_then_shared_munge_key(self):
        result = self.fixture.run_role()
        self.fixture.require_success(result)
        self.assertTrue(self.worker_marker.exists())
        self.assertEqual(self.fixture.destination.read_bytes(), self.fixture.raw_key)
        self.assertTrue(self.fixture.service_marker.exists())
        self.assertLess(result.stdout.index('Install Slurm worker packages'),
                        result.stdout.index('Install MUNGE without starting'))

    def test_missing_key_blocks_all_package_and_key_tasks(self):
        self.fixture.variables.write_text('slurm: {}\n')
        result = self.fixture.run_role()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.worker_marker.exists())
        self.assertFalse(self.fixture.package_marker.exists())
        self.assertFalse(self.fixture.destination.exists())
        self.assertIn('Define slurm.munge_key_base64', result.stdout)

    def test_invalid_key_on_one_worker_blocks_all_package_tasks(self):
        self.fixture.inventory.write_text('fixture ansible_connection=local\nother ansible_connection=local\n')
        hostvars = self.fixture.root / 'host_vars'
        hostvars.mkdir()
        (hostvars / 'other.yml').write_text('slurm:\n  munge_key_base64: bad-base64\n')
        result = self.fixture.run_role()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.worker_marker.exists())
        self.assertFalse(self.fixture.destination.exists())

    def test_repeat_does_not_restart_munge(self):
        self.fixture.require_success(self.fixture.run_role())
        self.fixture.require_success(self.fixture.run_role())
        self.assertEqual(self.fixture.restart_log.read_text(), 'restart\n')

    def test_role_alone_only_installs_packages_after_validation(self):
        play = yaml.safe_load(self.fixture.playbook.read_text())
        play[0]['roles'] = ['oreol.mgmt.slurm_install_workers']
        self.fixture.playbook.write_text(yaml.safe_dump(play, sort_keys=False))
        result = self.fixture.run_role()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.worker_marker.exists())
        self.assertFalse(self.fixture.destination.exists())
        self.assertFalse(self.fixture.service_marker.exists())

    def test_public_playbook_passes_syntax_check(self):
        result = subprocess.run([sys.executable, '-m', 'ansible.cli.playbook',
            str(ROOT / 'playbooks/slurm_install_workers.yml'), '--syntax-check',
            '-i', str(self.fixture.inventory), '-e', 'oreol_target=all'],
            env=self.fixture.env, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
