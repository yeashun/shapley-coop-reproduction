import sys,json,urllib.request,urllib.error
from pathlib import Path
key=sys.stdin.readline().strip()
base='https://api.siliconflow.cn/v1'
result={}
for name,path in [('models','/models'),('balance','/user/info')]:
    req=urllib.request.Request(base+path,headers={'Authorization':'Bearer '+key})
    try:
        with urllib.request.urlopen(req,timeout=30) as resp: data=json.load(resp)
        if name=='models': result[name]=[x['id'] for x in data.get('data',[]) if 'DeepSeek-V3' in x.get('id','')]
        else: result[name]={k:v for k,v in data.get('data',{}).items() if k in ('balance','chargeBalance','totalBalance')}
    except urllib.error.HTTPError as e: result[name]={'http_status':e.code}
    except Exception as e: result[name]={'error_type':type(e).__name__}
Path('results/preflight/siliconflow_access.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
