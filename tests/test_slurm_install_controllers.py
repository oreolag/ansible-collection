"""Read-only controller preflight tests; never invoke APT or real hosts."""
import base64
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / 'roles/slurm_install_controllers/tasks/main.yml'


class ControllerKeyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='slurm-controller-key-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inventory = self.root / 'hosts'
        self.inventory.write_text('controller ansible_connection=local\n')
        self.variables = self.root / 'group_vars/all/main.yml'
        self.variables.parent.mkdir(parents=True)
        self.key = base64.b64encode(bytes(range(256))).decode('ascii')
        self.marker = self.root / 'packages-would-be-installed'
        tasks = yaml.safe_load(TASKS.read_text())
        # Exercise the actual guard, replacing APT with a disposable marker.
        self.playbook = self.root / 'preflight.yml'
        self.playbook.write_text(yaml.safe_dump([{
            'hosts': 'all', 'gather_facts': False, 'any_errors_fatal': True,
            'tasks': [tasks[0], {'ansible.builtin.copy': {
                'content': 'preflight passed', 'dest': str(self.marker)}}],
        }], sort_keys=False))
        cfg = self.root / 'ansible.cfg'
        cfg.write_text('[defaults]\nretry_files_enabled = False\n')
        self.env = dict(os.environ, ANSIBLE_CONFIG=str(cfg), ANSIBLE_NOCOLOR='1')
        self.env.pop('ANSIBLE_VAULT_PASSWORD_FILE', None)

    def run_preflight(self, values):
        if self.marker.exists():
            self.marker.unlink()
        self.variables.write_text(yaml.safe_dump(values))
        return subprocess.run([sys.executable, '-m', 'ansible.cli.playbook',
                               '-i', str(self.inventory), str(self.playbook)],
                              env=self.env, capture_output=True, text=True, timeout=20)

    def test_valid_binary_key_passes(self):
        result = self.run_preflight({'slurm': {'munge_key_base64': self.key}})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.marker.exists())
        self.assertNotIn(self.key, result.stdout + result.stderr)

    def test_wrapped_base64_passes(self):
        wrapped = '\n'.join(self.key[i:i+64] for i in range(0, len(self.key), 64)) + '\n'
        result = self.run_preflight({'slurm': {'munge_key_base64': wrapped}})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(self.marker.exists())

    def test_missing_empty_and_invalid_types_stop_before_packages(self):
        cases = [{}, {'slurm': None}, {'slurm': {}}, {'slurm': []}]
        cases += [{'slurm': {'munge_key_base64': value}}
                  for value in ('', '   ', None, [], 123, True)]
        for values in cases:
            with self.subTest(values=values):
                result = self.run_preflight(values)
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertFalse(self.marker.exists())
                self.assertIn('Define slurm.munge_key_base64', result.stdout)

    def test_malformed_and_wrong_sized_keys_stop_before_packages(self):
        cases = ['not valid base64!', 'A===', 'AB==',
                 base64.b64encode(b'a' * 31).decode(),
                 base64.b64encode(b'a' * 1025).decode()]
        for key in cases:
            with self.subTest(length=len(key)):
                result = self.run_preflight({'slurm': {'munge_key_base64': key}})
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertFalse(self.marker.exists())
                self.assertNotIn(key, result.stdout + result.stderr)

    def test_invalid_key_on_one_controller_blocks_all_package_tasks(self):
        self.inventory.write_text('controller ansible_connection=local\nother ansible_connection=local\n')
        host_vars = self.root / 'host_vars'
        host_vars.mkdir()
        (host_vars / 'other.yml').write_text('slurm:\n  munge_key_base64: ""\n')
        result = self.run_preflight({'slurm': {'munge_key_base64': self.key}})
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertFalse(self.marker.exists())

    def test_renamed_public_playbook_passes_syntax_check(self):
        collection = self.root / 'ansible_collections/oreol/mgmt'
        collection.parent.mkdir(parents=True)
        collection.symlink_to(ROOT, target_is_directory=True)
        env = dict(self.env, ANSIBLE_COLLECTIONS_PATH=str(self.root))
        result = subprocess.run([sys.executable, '-m', 'ansible.cli.playbook',
            str(ROOT / 'playbooks/slurm_install_controllers.yml'),
            '-i', str(self.inventory), '--syntax-check', '-e', 'oreol_target=all'],
            env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
