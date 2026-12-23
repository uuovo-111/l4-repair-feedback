"""Small DeepSeek client. Persist response bodies and costs, never request headers."""
import json,os,time,urllib.request,urllib.error
from pathlib import Path
class ModelClient:
 def __init__(self,folder):
  self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=True);self.calls=[]
  self.key=os.environ.get('DEEPSEEK_API_KEY','');self.model=os.environ.get('DEEPSEEK_MODEL','deepseek-flash')
  if not self.key:raise RuntimeError('Configure DEEPSEEK_API_KEY before running live experiments')
 def call(self,label,prompt,temperature=0):
  body={'model':self.model,'messages':[{'role':'system','content':'Follow the task. Return valid JSON only. Do not include markdown fences.'},{'role':'user','content':prompt}], 'temperature':temperature,'max_tokens':12000,'response_format':{'type':'json_object'},'thinking':{'type':'disabled'}}
  request=urllib.request.Request('https://api.deepseek.com/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
  start=time.perf_counter()
  try:
   with urllib.request.urlopen(request,timeout=180) as response:raw=json.load(response)
  except urllib.error.HTTPError as e:
   raise RuntimeError(f'DeepSeek HTTP {e.code}; response body omitted to protect credentials') from None
  row={'label':label,'modelRequested':self.model,'modelReturned':raw.get('model'),'elapsedSeconds':time.perf_counter()-start,'usage':raw.get('usage',{}),'prompt':prompt,'response':raw}
  (self.folder/(label+'.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n');self.calls.append(row)
  choice=raw['choices'][0]
  if choice.get('finish_reason')=='length':raise RuntimeError('Truncated response; increase budget or reduce batch')
  return json.loads(choice['message']['content'])
def load_env(path):
 if path:
  for line in Path(path).read_text().splitlines():
   if line.startswith('DEEPSEEK_API_KEY='):os.environ['DEEPSEEK_API_KEY']=line.split('=',1)[1].strip()
