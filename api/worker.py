from db import *
from examples import refresh
import time,httpx,concurrent.futures,traceback
base='https://www.nelogica.com.br/manual-ntsl/content/pt-br/'
init()
def sync():
    put('progress','Consultando manual')
    with httpx.Client(timeout=25,follow_redirects=True,headers={'User-Agent':'Mozilla/5.0 (compatible; NTSL Studio/1.0)'}) as client:
        nav=client.get(base+'nav.json').raise_for_status().json()
        pages=[p for ch in nav['chapters'] for p in [ch,*ch['pages']]]
        def fetch(p):
            for i in range(3):
                try:
                    body=client.get(base+p['file']).raise_for_status().content.decode('utf-8-sig')
                    if body.strip() and '<!doctype' not in body.lower():
                        return (p['id'],p['title'],body)
                except Exception: pass
                time.sleep(i+1)
            raise ValueError(p['file'])
        rows=[]
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for row in pool.map(fetch,pages):
                rows.append(row)
                if len(rows)%20==0: put('progress',f'Baixando {len(rows)}/{len(pages)}')
        if not rows: raise ValueError()
        with connect() as c:
            c.execute("delete from docs where official and not(id=any(%s))",([p[0] for p in rows],))
            c.cursor().executemany("""insert into docs values(%s,%s,%s,true,null)
                on conflict(id) do update set title=excluded.title,body=excluded.body,embedding=null
                where docs.body<>excluded.body""",rows)
        put('manual',dict(version=nav['version'],date=nav['date'],synced=time.time()))
        put('progress','Atualizado')

def index():
    while rows:=query("select id,title,body from docs where embedding is null limit 32"):
        vectors=embed([r['title']+' '+r['body'][:1200] for r in rows])
        with connect() as c:
            c.cursor().executemany("update docs set embedding=%s where id=%s",[(v,r['id']) for v,r in zip(vectors,rows)])
        put('vectors',True)

retry=0
examples_retry=0
while True:
    if time.time()>examples_retry and (get('manual') or retry):
        try:
            refresh()
            examples_retry=time.time()+86400
        except Exception:
            traceback.print_exc()
            examples_retry=time.time()+600
    if get('refresh') or (time.time()>retry and time.time()-get('manual',{}).get('synced',0)>604800):
        put('refresh',False)
        try: sync()
        except Exception:
            traceback.print_exc()
            put('progress','Falha na atualização • tentar novamente')
            retry=time.time()+1800
    if time.time()>get('retryVectors',0):
        try: index()
        except Exception:
            traceback.print_exc()
            put('retryVectors',time.time()+3600)
    time.sleep(5)
