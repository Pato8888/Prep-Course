# Uso: python3 -I publicar.py <slug> [cola.json] -> sube el video, crea el Reel de prueba (pase automático) en @wauconsultora y lo publica.
# La clave del conector se lee de un archivo fuera del repo (nunca va a GitHub).
import json,subprocess,sys,time,os
CUENTA='wauconsultora'
KEYFILE='/tmp/claude-0/pubsecret.txt'
Q=sys.argv[2] if len(sys.argv)>2 else '/home/user/Prep-Course/wau/frases/cola.json'; LOG=os.path.join(os.path.dirname(os.path.abspath(Q)),'publicados.json')
URL='https://ig-clientes-mcp.netlify.app/pub/'+open(KEYFILE).read().strip()
item=next(x for x in json.load(open(Q)) if x['slug']==sys.argv[1])
log=json.load(open(LOG)) if os.path.exists(LOG) else {}
if log.get(item['slug'],{}).get('status')=='publicado': sys.exit(f"ya publicado: {log[item['slug']]}")
def sh(a): return subprocess.run(a,capture_output=True,text=True).stdout
def tool(name,args):
    r=sh(['curl','-sS','-m','90','-X','POST',URL,'-H','content-type: application/json','-H','accept: application/json, text/event-stream','-d',json.dumps({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':name,'arguments':args}})])
    res=json.loads(r)['result']; txt=res['content'][0]['text']
    if res.get('isError'): raise SystemExit(f'{name} error: {txt}')
    return json.loads(txt)
u=json.loads(sh(['curl','-sS','-m','30','-X','POST','https://api.higgsfield.ai/files/generate-upload-url','-H','Authorization: Key proxy-injected','-H','Content-Type: application/json','-d','{"content_type":"video/mp4"}']))
h=sum([['-H',f'{k}: {v}'] for k,v in u['upload_headers'].items()],[])
code=sh(['curl','-sS','-m','300','-X','PUT',u['upload_url'],*h,'--upload-file',item['file'],'-w','%{http_code}'])
assert code.strip().endswith('200'), code
c=tool('create_reel',{'username':CUENTA,'video_url':u['public_url'],'caption':item['caption'],'trial':'auto','thumb_offset_ms':1000})
log[item['slug']]={'status':'creado','container_id':c['container_id']}; json.dump(log,open(LOG,'w'),indent=1)
for i in range(30):
    time.sleep(20)
    p=tool('publish_reel',{'username':CUENTA,'container_id':c['container_id']})
    if p.get('status')=='publicado':
        log[item['slug']]={**p,'hora':time.strftime('%H:%M')}; json.dump(log,open(LOG,'w'),indent=1); print('PUBLICADO',item['slug'],p.get('permalink')); break
    if p.get('status') in ('ERROR','EXPIRED'): raise SystemExit(f'falló: {p}')
else: print('timeout, container',c['container_id'])
