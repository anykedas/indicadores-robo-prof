import re
import difflib
import unicodedata
from db import query,embed,get


def terms(text):
    text=unicodedata.normalize('NFKD',text).encode('ascii','ignore').decode().lower()
    return set(re.findall(r'\w{3,}',text))-set('robo indicador profit com uma que para sobre essa codigo criar crie este begin end var input corrija completo usando log'.split())


def lessons(projects):
    results=[]
    for project in projects:
        versions=project['versions']
        for i,v in enumerate(versions):
            if not v.get('code') or v.get('forgotten'): continue
            ok=v.get('status')=='Compilado no Profit'
            log=v.get('profitLog','')
            if not ok and not log: continue
            fix=''
            parent=v.get('fixOf')
            if ok and isinstance(parent,int) and 0<=parent<i:
                old=versions[parent]
                if old.get('profitLog') and not old.get('forgotten') and old['code']!=v['code']:
                    changes=difflib.unified_diff(old['code'].splitlines(),v['code'].splitlines(),n=1,lineterm='')
                    fix='Log anterior: '+old['profitLog'][:800]+'\nAlterações (- falha, + compilou):\n'+'\n'.join(changes)[:1800]
            state='Correção confirmada' if fix else 'Compilado' if ok else 'Erro observado'
            title=f"{state} • {project['title']} v{i+1}"
            body=fix+'\nCódigo confirmado:\n'+v['code'] if ok else 'Log do Profit, sem solução validada neste registro:\n'+log[:1200]
            results.append(dict(id=f"{project['id']}:{i}",title=title,kind=project['kind'],state=state,body=body,official=False))
    return results


def personal():
    return lessons([r['p'] for r in query("""select jsonb_build_object('id',id,'title',data->'title','kind',data->'kind','versions',data->'versions') as p
        from projects where data->'versions' @> '[{"status":"Compilado no Profit"}]' or
        jsonb_path_exists(data,'$.versions[*].profitLog') order by updated desc""")])


def retrieve(d,term):
    kind=d['kind']
    wanted=terms(term+' '+d['code'][:1200])
    hits=[]
    if get('memory',True):
        ranked=[]
        for item in personal():
            overlap=wanted & terms(item['title']+' '+item['body'])
            if item['kind']==kind and overlap:
                ranked.append((len(overlap)+(2 if item['state']=='Correção confirmada' else 0),item))
        hits.extend(x for _,x in sorted(ranked,key=lambda pair:-pair[0])[:2])
    vec=None
    if get('vectors'):
        try: vec=embed([term[:700]])[0]
        except Exception: pass
    rows=query("""select id,title,body,url, false as official from examples where kind=%s
        order by (coalesce(1-(embedding <=> %s::vector),0)+
        ts_rank(to_tsvector('portuguese',title||' '||body),to_tsquery('portuguese',%s))) desc limit 2""",
        (kind,vec,' | '.join(sorted(wanted)[:50]) or 'ntsl'))
    for row in rows:
        row['title']='GitHub • MIT • não verificado • '+row['title']
        hits.append(row)
    return hits


def library(q,kind):
    items=personal()
    rows=query("""select id,title,kind,url from examples order by title""")
    matches=[x for x in rows if (not kind or x['kind']==kind) and terms(q)<=terms(x['title'])]
    if q.strip():
        matches=query("""select id,title,kind,url from examples where (%s='' or kind=%s)
            and (title ilike %s or body ilike %s) order by title""",(kind,kind,'%'+q+'%','%'+q+'%'))
    return dict(examples=matches,robots=sum(x['kind']=='Robô' for x in rows),
                indicators=sum(x['kind']=='Indicador' for x in rows),memory=items,enabled=get('memory',True))
