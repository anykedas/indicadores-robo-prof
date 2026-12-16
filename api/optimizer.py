"""Expanding walk-forward validation on the Studio interpreter."""
import itertools
import math
import re
from decimal import Decimal
from time import monotonic

import numpy as np

from simulator import simulate


def parameters(code):
    if len(code)>30000:
        raise ValueError('Código muito longo.')
    clean=re.sub(r'//[^\n]*|\{.*?\}|\(\*.*?\*\)',lambda m:' '*len(m[0]),code,flags=re.S)
    fields={}
    def add(name,match,index):
        token=match[index]
        entry=fields.setdefault(name,dict(default=token,spots=[]))
        entry['spots'].append(match.span(index))
    header=re.split(r'\b(?:var|begin)\b',clean,1,flags=re.I)[0]
    for m in re.finditer(r'\b([a-z_]\w*)\s*\(\s*(-?\d+(?:\.\d+)?)\s*\)\s*;',header,re.I):
        if re.search(r'\b'+re.escape(m[1])+r'\b',clean[len(header):],re.I):
            add(m[1],m,2)
    for m in re.finditer(r'\b(?:highest|lowest)\s*\(\s*\w+\s*,\s*(\d+)\s*\)|\bmedia(?:exp)?\s*\(\s*(\d+)\s*,',clean,re.I):
        i=1 if m[1] else 2
        add('Janela '+m[i],m,i)
    for m in re.finditer(r'\bbollingerbands\s*\(\s*([\w.]+)\s*,\s*(\w+)\s*,\s*(\w+)\s*\)',clean,re.I):
        for i,label in enumerate(('Desvio','Janela','Modo'),1):
            if re.fullmatch(r'\d+(?:\.\d+)?',m[i]):
                add(label+' '+m[i],m,i)
    for m in re.finditer(r'\b([a-z_]\w*)\s*(?:<=|>=|<>|<|>|=)\s*(-?\d+(?:\.\d+)?)(?![\w.])',clean,re.I):
        line=code.count('\n',0,m.start())+1
        add(f'{m[1]} · linha {line} · #{len(fields)+1}',m,2)
    combinations=1
    for name,f in fields.items():
        original=f['default']
        n=Decimal(original)
        if not math.isfinite(float(n)) or abs(n)>10**9:
            raise ValueError('Parâmetro fora do limite.')
        if 'diffval5' in clean.lower() and name in ('Janela 17','Janela 305'):
            values=[original]
        elif name.lower().split()[0]=='modo' and 'bollingerbands' in clean.lower():
            values=['0','1','2','3']
        elif re.search('qtd|quant|lote|contrat|hora|time|inicio|fim',name,re.I) or n<=1:
            values=[original]
        else:
            delta=max(Decimal(1).scaleb(n.as_tuple().exponent),round(n/5,-n.as_tuple().exponent))
            values=[str(n-delta),original,str(n+delta)]
        if combinations*len(values)>64:
            values=[original]
        combinations*=len(values)
        f['values']=values
    if not fields:
        raise ValueError('Declare parâmetros numéricos em input e use-os nas regras do robô. Também reconhecemos períodos fixos de médias e Highest/Lowest.')
    return fields


def render(code,fields,params):
    replacements=[(a,b,params[k]) for k,f in fields.items() for a,b in f['spots']]
    for a,b,value in sorted(replacements,reverse=True):
        code=code[:a]+value+code[b:]
    return code


def stats(pnl):
    curve=np.cumsum([0.,*pnl])
    if not np.isfinite(curve).all():
        raise ValueError('Resultado numérico inválido.')
    return dict(net=round(float(curve[-1]),2),dd=round(float((np.maximum.accumulate(curve)-curve).max()),2),n=len(pnl))


def monte_carlo(pnl):
    if len(pnl)<2:
        return None
    rng=np.random.default_rng(42)
    samples=[]
    for _ in range(40):
        paths=np.zeros((25,len(pnl)+1))
        paths[:,1:]=rng.choice(pnl,(25,len(pnl))).cumsum(axis=1)
        dd=(np.maximum.accumulate(paths,axis=1)-paths).max(axis=1)
        samples.extend(zip(paths[:,-1],dd))
    net,draw=np.array(samples).T
    return dict(loss=round(float((net<-.005).mean()*100),1),
                p5=round(float(np.percentile(net,5)),2),p95=round(float(np.percentile(draw,95)),2))


def optimize(code,bars,point,fee,slip,config):
    fields=parameters(code)
    if not isinstance(config,dict):
        raise ValueError('Configuração inválida.')
    grid=config.get('grid')
    folds=config.get('folds',3)
    minimum=config.get('minimum',10)
    if type(folds)!=int or not 2<=folds<=5 or type(minimum)!=int or not 1<=minimum<=10000:
        raise ValueError('Use 2 a 5 etapas e mínimo de 1 a 10.000 operações.')
    if not isinstance(grid,dict) or grid.keys()!=fields.keys():
        raise ValueError('Releia os parâmetros do código.')
    for k in fields:
        values=grid[k]
        if not isinstance(values,list) or not 1<=len(values)<=64 or any(
            not isinstance(v,str) or not re.fullmatch(r'-?\d{1,10}(?:\.\d{1,10})?',v) for v in values):
            raise ValueError(f'Confira os valores de {k}. Use ponto decimal.')
        grid[k]=list(dict.fromkeys(values))
    count=math.prod(map(len,grid.values()))
    if not 2<=count<=64 or count*len(bars)*folds>12000000:
        raise ValueError('Use entre 2 e 64 combinações. Para históricos extensos reduza a grade ou as etapas.')
    days=[i for i,row in enumerate(bars) if i==0 or row[0].date()!=bars[i-1][0].date()]
    if len(days)<2*folds or len(bars)<20:
        raise ValueError('Selecione pelo menos 20 candles e dois pregões por etapa.')
    cuts=[days[len(days)*(folds+i)//(2*folds)] for i in range(folds)]+[len(bars)]
    variants=[dict(zip(fields,vals)) for vals in itertools.product(*grid.values())]
    deadline=monotonic()+260
    def run(src,start,end):
        if monotonic()>deadline:
            raise ValueError('Tempo excedido. Reduza o histórico ou a grade.')
        return simulate(src,bars[:end],point,fee,slip,start_at=start,compact=True)
    steps=[]
    baseline=[]
    adjusted=[]
    for start,end in zip(cuts,cuts[1:]):
        reference=stats(run(code,0,start))
        ranked=[]
        for params in variants:
            src=render(code,fields,params)
            score=stats(run(src,0,start))
            if score['n']>=minimum:
                net,dd=score['net'],score['dd']
                dominates=net>reference['net'] and dd<reference['dd']
                changed=sum(float(v)!=float(fields[k]['default']) for k,v in params.items())
                ranked.append(((net>0,dominates,net/max(1,dd) if net>0 else net,net,-dd,-changed),params,score))
        if not ranked:
            raise ValueError('Nenhuma combinação atingiu o mínimo de operações no treino. Amplie o período ou diminua o mínimo.')
        _,chosen,train=max(ranked,key=lambda item:item[0])
        optimized=render(code,fields,chosen)
        old=run(code,start,end)
        new=run(optimized,start,end)
        baseline.extend(old)
        adjusted.extend(new)
        steps.append(dict(start=str(bars[start][0].date()),end=str(bars[end-1][0].date()),
                          params=chosen,train=train,original=stats(old),test=stats(new)))
    return dict(count=count,steps=steps,original=stats(baseline),test=stats(adjusted),
                mc=monte_carlo(adjusted),code=optimized,first=str(bars[0][0].date()))
