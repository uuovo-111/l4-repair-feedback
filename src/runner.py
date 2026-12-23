"""Bounded repair loop: spec -> candidate -> subprocess tests -> feedback -> final check."""
import argparse,ast,json,subprocess,sys,tempfile,time
from pathlib import Path
from model import ModelClient,load_env
ROOT=Path(__file__).resolve().parents[1]
# This is a restricted teaching fixture, not a security sandbox for arbitrary code.
def validate_code(code):
 tree=ast.parse(code)
 for node in ast.walk(tree):
  if isinstance(node,(ast.Import,ast.ImportFrom,ast.ClassDef,ast.Global,ast.Nonlocal)):raise ValueError('Only self-contained functions are allowed')
  if isinstance(node,ast.Name) and (node.id.startswith('__') or node.id in {'open','eval','exec','compile','input','__import__'}):raise ValueError('Unsupported name')
  if isinstance(node,ast.Attribute) and node.attr.startswith('__'):raise ValueError('Unsupported attribute')
 return tree
def run_checks(code,task,hidden=False):
 try:validate_code(code)
 except (ValueError,SyntaxError) as e:return {'passed':False,'returncode':None,'stderr':'candidate_rejected: '+str(e),'seconds':0}
 key='heldout' if hidden else 'acceptance';checks=task[key];exception=task['exceptionHeldout' if hidden else 'exceptionAcceptance']
 script=code+'\n\n'
 for expression,expected in checks:script+=f'assert ({expression}) == {expected!r}, {expression!r}\n'
 if exception:script+=f'try:\n    {exception}\nexcept ValueError:\n    pass\nelse:\n    raise AssertionError("Expected ValueError")\n'
 start=time.perf_counter()
 with tempfile.TemporaryDirectory(prefix='l4-repair-') as folder:
  p=Path(folder)/'solution.py';p.write_text(script)
  try:
   proc=subprocess.run([sys.executable,'-I',str(p)],capture_output=True,text=True,timeout=3,cwd=folder)
   return {'passed':proc.returncode==0,'returncode':proc.returncode,'stderr':proc.stderr.replace(folder,'<sandbox>'),'seconds':time.perf_counter()-start}
  except subprocess.TimeoutExpired:return {'passed':False,'returncode':None,'stderr':'3s timeout','seconds':time.perf_counter()-start}
def public_task(t):return {k:t[k] for k in ['id','spec','buggy','acceptance','exceptionAcceptance']}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--env-file');args=ap.parse_args();load_env(args.env_file);client=ModelClient(ROOT/'evidence/raw');tasks=json.loads((ROOT/'data/tasks.json').read_text());records=[]
 for split in ['dev','test']:
  batch=[t for t in tasks if t['split']==split]
  prompt='Fix these small Python repositories. Return {"patches":[{"id":"...","code":"full self-contained Python function(s), no imports"}]}. Preserve the specified API and validation. No hidden tests are available. Tasks: '+json.dumps([public_task(t) for t in batch],ensure_ascii=False)
  start=len(client.calls);response=client.call(split+'-initial',prompt);initial_cost=client.calls[start:];codes={r['id']:r['code'] for r in response['patches']}
  if set(codes)!={t['id'] for t in batch}:raise ValueError('Incomplete repair response')
  failures=[];rows=[]
  for t in batch:
   code=codes[t['id']]
   try:checked=run_checks(code,t)
   except (ValueError,SyntaxError) as e:checked={'passed':False,'stderr':str(e),'seconds':0}
   row={'id':t['id'],'split':split,'baselineCode':code,'acceptanceFirst':checked};rows.append(row)
   if not checked['passed']:failures.append({**public_task(t),'currentCode':code,'feedback':checked['stderr']})
  fixed={};feedback_calls=[]
  if failures:
   start=len(client.calls);revised=client.call(split+'-feedback','Repair only these failed candidates using the visible test feedback. Return {"patches":[{"id":"...","code":"full self-contained function(s), no imports"}]}. '+json.dumps(failures,ensure_ascii=False));fixed={r['id']:r['code'] for r in revised['patches']};feedback_calls=client.calls[start:]
  for t,row in zip(batch,rows):
   code=fixed.get(t['id'],row['baselineCode']);check=run_checks(code,t)
   row.update(finalCode=code,acceptanceFinal=check,status='delivered' if check['passed'] else 'blocked',stopReason='acceptance_passed' if check['passed'] else 'two_candidate_budget_exhausted',attempts=2 if t['id'] in fixed else 1)
   # Held-out evaluation occurs after the final decision. It never feeds generation.
   row['baselineHeldout']=run_checks(row['baselineCode'],t,True);row['finalHeldout']=run_checks(code,t,True) if check['passed'] else {'passed':False,'stderr':'No deliverable'}
   row['baselineAcceptancePassed']=row['acceptanceFirst']['passed'];row['finalSuccess']=check['passed'] and row['finalHeldout']['passed'];records.append(row)
  (ROOT/'evidence'/f'{split}-costs.json').write_text(json.dumps({'initialCalls':len(initial_cost),'feedbackCalls':len(feedback_calls),'modelCalls':[{'label':c['label'],'seconds':c['elapsedSeconds'],'usage':c['usage']} for c in initial_cost+feedback_calls]},indent=2))
 (ROOT/'evidence/results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
 summary=[]
 for split in ['dev','test']:
  rows=[r for r in records if r['split']==split];summary.append({'split':split,'n':len(rows),'baselineAcceptance':sum(r['baselineAcceptancePassed'] for r in rows),'baselineComplete':sum(r['baselineAcceptancePassed'] and r['baselineHeldout']['passed'] for r in rows),'verifiedComplete':sum(r['finalSuccess'] for r in rows),'delivered':sum(r['status']=='delivered' for r in rows),'attempts':sum(r['attempts'] for r in rows)})
 (ROOT/'evidence/summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
