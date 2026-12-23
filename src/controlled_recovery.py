"""Explicit known-fault experiment; not a claim of an initial model failure."""
import argparse,json
from pathlib import Path
from model import ModelClient,load_env
from runner import ROOT,run_checks,public_task
ap=argparse.ArgumentParser();ap.add_argument('--env-file');a=ap.parse_args();load_env(a.env_file)
task=next(t for t in json.loads((ROOT/'data/tasks.json').read_text()) if t['id']=='R03')
before=run_checks(task['buggy'],task)
client=ModelClient(ROOT/'evidence/raw');answer=client.call('controlled-known-fault','Repair this original broken function from the supplied spec and failing public tests. Return {"code":"self-contained Python function, no imports"}. '+json.dumps({'task':public_task(task),'testFailure':before['stderr']},ensure_ascii=False))
after=run_checks(answer['code'],task);heldout=run_checks(answer['code'],task,True)
(ROOT/'evidence/controlled-recovery.json').write_text(json.dumps({'kind':'known_original_fault_not_model_failure','id':task['id'],'before':before,'code':answer['code'],'after':after,'heldout':heldout,'modelUsage':client.calls[-1]['usage']},ensure_ascii=False,indent=2)+'\n')
assert not before['passed'] and after['passed'] and heldout['passed']
print('Known-fault recovery passed; separate from initial model success rate')
