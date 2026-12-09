from pathlib import Path
import tempfile, subprocess, os
import yaml
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
 p=Path(d); (p/'cmdb').mkdir()
 (p/'cmdb/slurm.yml').write_text(yaml.safe_dump({'controllers':[{'name':'controller','ip':'10.0.0.1','cluster_name':'test','workers':['worker']}]}))
 (p/'cmdb/worker.yml').write_text('devices:\n  cpu:\n    count: 2\n')
 (p/'hosts').write_text('[all]\ncontroller ansible_connection=local\nworker ansible_connection=local ansible_host=10.0.0.2\nworker.example ansible_connection=local ansible_host=127.0.0.1\n')
 tasks=yaml.safe_load((root/'roles/slurm_configure/tasks/main.yml').read_text())[:-2]
 tasks[5]['ansible.builtin.include_tasks']=str(root/'roles/slurm_configure/tasks/worker.yml')
 tasks.append({'name':'Render preview','ansible.builtin.template':{'src':str(root/'roles/slurm_configure/templates/slurm.conf.j2'),'dest':str(p/'{{ inventory_hostname }}.conf')}})
 (p/'play.yml').write_text(yaml.safe_dump([{'hosts':'controller:worker.example','gather_facts':False,'vars':yaml.safe_load((root/'playbooks/slurm_configure.yml').read_text())[0]['vars'],'tasks':tasks}]))
 env=dict(os.environ,ANSIBLE_LOCAL_TEMP=str(p/'tmp'),ANSIBLE_REMOTE_TEMP=str(p/'remote'),ANSIBLE_PYTHON_INTERPRETER='/opt/homebrew/opt/ansible/libexec/bin/python')
 def run():
  return subprocess.run(['/opt/homebrew/bin/ansible-playbook','-i',str(p/'hosts'),str(p/'play.yml')],env=env,capture_output=True,text=True)
 r=run(); assert r.returncode==0,r.stdout+r.stderr
 a=(p/'controller.conf').read_text(); assert a==(p/'worker.example.conf').read_text(); assert 'CPUs=2' in a; assert 'NodeAddr=127.0.0.1' in a
 r=run(); assert r.returncode==0 and 'changed=0' in r.stdout,r.stdout+r.stderr
 (p/'cmdb/worker.yml').write_text('devices:\n  cpu:\n    count: 0\n')
 r=run(); assert r.returncode!=0 and 'positive integer' in r.stdout,r.stdout+r.stderr
 # A new direct mapping must render without changing the role or template.
 play=yaml.safe_load((p/'play.yml').read_text())
 play[0]['vars']['slurm_worker_fields']['RealMemory']='devices.cpu.memory_mb'
 (p/'play.yml').write_text(yaml.safe_dump(play))
 (p/'cmdb/worker.yml').write_text('devices:\n  cpu:\n    count: 2\n    memory_mb: 700\n')
 r=run(); assert r.returncode==0,r.stdout+r.stderr
 assert 'CPUs=2 RealMemory=700' in (p/'controller.conf').read_text()
 # Missing mapped fields must fail before rendering a replacement.
 before=(p/'controller.conf').read_text()
 (p/'cmdb/worker.yml').write_text('devices:\n  cpu:\n    count: 2\n')
 r=run(); assert r.returncode!=0,r.stdout+r.stderr
 assert (p/'controller.conf').read_text()==before
 print('PASS: CPU mapping, extra mapping, missing-field refusal, matching configs, idempotence, invalid CPU refusal')
