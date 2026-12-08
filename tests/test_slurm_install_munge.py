"""Test key deployment in disposable paths, with fake package/service actions."""
import base64
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
ROLE = ROOT / 'roles/slurm_install_munge'


class MungeInstallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='slurm-munge-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.raw_key = bytes(range(256))
        self.key = base64.b64encode(self.raw_key).decode()
        self.directory = self.root / 'etc/munge'
        self.destination = self.directory / 'munge.key'
        self.staging = self.root / 'staging'
        self.staging.mkdir()
        self.package_marker = self.root / 'package'
        self.restart_log = self.root / 'restart-log'
        self.service_marker = self.root / 'service'
        self.inventory = self.root / 'hosts'
        self.inventory.write_text('fixture ansible_connection=local\n')
        self.variables = self.root / 'group_vars/all/main.yml'
        self.variables.parent.mkdir(parents=True)
        self.configure(self.key)
        collection = self.root / 'ansible_collections/oreol/mgmt'
        fixture_role = collection / 'roles/slurm_install_munge'
        (fixture_role / 'tasks').mkdir(parents=True)
        (fixture_role / 'handlers').mkdir()
        (fixture_role / 'tasks/validate.yml').write_bytes((ROLE / 'tasks/validate.yml').read_bytes())
        tasks = yaml.safe_load((ROLE / 'tasks/main.yml').read_text())
        for task in tasks:
            if 'ansible.builtin.apt' in task:
                del task['ansible.builtin.apt']
                task['ansible.builtin.copy'] = {'content': 'fixture', 'dest': str(self.package_marker)}
            elif 'ansible.builtin.file' in task:
                task['ansible.builtin.file'].update(path=str(self.directory), owner=str(os.getuid()), group=str(os.getgid()))
            elif 'block' in task:
                for step in task['block']:
                    if 'ansible.builtin.tempfile' in step:
                        step['ansible.builtin.tempfile']['path'] = str(self.staging)
                    elif 'ansible.builtin.copy' in step:
                        step['ansible.builtin.copy'].update(dest=str(self.destination), owner=str(os.getuid()), group=str(os.getgid()))
            elif 'ansible.builtin.systemd_service' in task:
                del task['ansible.builtin.systemd_service']
                task['ansible.builtin.copy'] = {'content': 'enabled and started', 'dest': str(self.service_marker)}
        (fixture_role / 'tasks/main.yml').write_text(yaml.safe_dump(tasks, sort_keys=False))
        handlers = yaml.safe_load((ROLE / 'handlers/main.yml').read_text())
        for handler in handlers:
            del handler['ansible.builtin.systemd_service']
            handler['ansible.builtin.shell'] = 'printf "restart\\n" >> ' + shlex.quote(str(self.restart_log))
        (fixture_role / 'handlers/main.yml').write_text(yaml.safe_dump(handlers, sort_keys=False))
        binaries = self.root / 'bin'
        binaries.mkdir()
        # Exercise the actual verification pipeline without invoking real MUNGE.
        for name, body in [('munge', 'printf "fixture-credential\\n"'),
                           ('unmunge', 'read -r credential; test "$credential" = fixture-credential')]:
            path = binaries / name
            path.write_text('#!/bin/sh\n' + body + '\n')
            path.chmod(0o755)
        self.playbook = self.root / 'test.yml'
        self.playbook.write_text(yaml.safe_dump([{
            'hosts': 'all', 'gather_facts': False, 'any_errors_fatal': True,
            'environment': {'PATH': str(binaries) + os.pathsep + os.environ['PATH']},
            'roles': ['oreol.mgmt.slurm_install_munge'],
        }], sort_keys=False))
        cfg = self.root / 'ansible.cfg'
        cfg.write_text('[defaults]\nretry_files_enabled = False\n')
        self.env = dict(os.environ, ANSIBLE_CONFIG=str(cfg), ANSIBLE_COLLECTIONS_PATH=str(self.root), ANSIBLE_NOCOLOR='1')
        self.env.pop('ANSIBLE_VAULT_PASSWORD_FILE', None)

    def configure(self, key):
        self.variables.write_text(yaml.safe_dump({'slurm': {'munge_key_base64': key}}))

    def run_role(self, *options):
        return subprocess.run([sys.executable, '-m', 'ansible.cli.playbook',
            str(self.playbook), '-i', str(self.inventory), *options], env=self.env,
            capture_output=True, text=True, timeout=30)

    def require_success(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn(self.key, result.stdout + result.stderr)
        self.assertEqual(list(self.staging.iterdir()), [])

    def test_exact_binary_key_permissions_and_no_restart_on_repeat(self):
        self.require_success(self.run_role())
        self.assertEqual(self.destination.read_bytes(), self.raw_key)
        self.assertEqual(stat.S_IMODE(self.destination.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.directory.stat().st_mode), 0o700)
        self.assertTrue(self.service_marker.exists())
        self.assertEqual(self.restart_log.read_text(), 'restart\n')
        self.require_success(self.run_role())
        self.assertEqual(self.restart_log.read_text(), 'restart\n')
        self.assertEqual(self.destination.read_bytes(), self.raw_key)

    def test_changed_key_replaces_binary_and_restarts_once(self):
        self.require_success(self.run_role())
        replacement = bytes(reversed(range(256)))
        self.configure(base64.b64encode(replacement).decode())
        self.require_success(self.run_role())
        self.assertEqual(self.destination.read_bytes(), replacement)
        self.assertEqual(self.restart_log.read_text(), 'restart\nrestart\n')

    def test_missing_key_stops_before_packages_or_key_changes(self):
        self.variables.write_text('slurm: {}\n')
        result = self.run_role()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn('Define slurm.munge_key_base64', result.stdout)
        self.assertFalse(self.package_marker.exists())
        self.assertFalse(self.destination.exists())

    def test_invalid_key_preserves_existing_key(self):
        self.directory.mkdir(parents=True)
        self.destination.write_bytes(b'preserve-existing-key')
        self.configure('not base64!')
        result = self.run_role()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(self.destination.read_bytes(), b'preserve-existing-key')
        self.assertFalse(self.package_marker.exists())
        self.assertFalse(self.restart_log.exists())

    def test_temporary_key_is_removed_on_installation_failure(self):
        # A file used as a parent makes remote_src copy fail after decoding.
        broken = self.root / 'blocked-parent'
        broken.write_bytes(b'blocked')
        tasks_path = self.root / 'ansible_collections/oreol/mgmt/roles/slurm_install_munge/tasks/main.yml'
        tasks = yaml.safe_load(tasks_path.read_text())
        for task in tasks:
            for step in task.get('block', []):
                if 'ansible.builtin.copy' in step:
                    step['ansible.builtin.copy']['dest'] = str(broken / 'munge.key')
        tasks_path.write_text(yaml.safe_dump(tasks, sort_keys=False))
        result = self.run_role()
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(list(self.staging.iterdir()), [])
        self.assertFalse(self.restart_log.exists())
        self.assertNotIn(self.key, result.stdout + result.stderr)

    def test_vault_encrypted_key_is_supported(self):
        password = self.root / 'vault-password'
        password.write_text('fixture-only-password\n')
        password.chmod(0o600)
        encrypted = subprocess.run([sys.executable, '-m', 'ansible.cli.vault',
            'encrypt_string', '--vault-password-file', str(password),
            '--stdin-name', 'munge_key_base64'], input=self.key,
            env=self.env, capture_output=True, text=True, check=True).stdout
        self.variables.write_text('slurm:\n' + textwrap.indent(encrypted, '  '))
        self.env['ANSIBLE_VAULT_PASSWORD_FILE'] = str(password)
        self.require_success(self.run_role())
        self.assertEqual(self.destination.read_bytes(), self.raw_key)

    def test_check_mode_does_not_replace_key_or_restart(self):
        self.require_success(self.run_role())
        self.configure(base64.b64encode(b'x' * 128).decode())
        self.require_success(self.run_role('--check'))
        self.assertEqual(self.destination.read_bytes(), self.raw_key)
        self.assertEqual(self.restart_log.read_text(), 'restart\n')

    def test_public_playbook_passes_syntax_check(self):
        result = subprocess.run([sys.executable, '-m', 'ansible.cli.playbook',
            str(ROOT / 'playbooks/slurm_install_munge.yml'), '--syntax-check',
            '-i', str(self.inventory), '-e', 'oreol_target=all'], env=self.env,
            capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
