import csv,io,unicodedata,re
from datetime import datetime
from collections import defaultdict
from decimal import Decimal

def norm(s):
    return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s.lower()))

def report(raw):
    try: s=raw.decode('utf-8-sig')
    except UnicodeDecodeError: s=raw.decode('cp1252')
    for delimiter in [';',',','\t']:
        rows=csv.reader(io.StringIO(s),delimiter=delimiter)
        for row in rows:
            names=[norm(v) for v in row]
            dt=next((names.index(k) for k in ['abertura','dataabertura','datahora','data'] if k in names),None)
            pnl=next((names.index(k) for k in ['resoperacao','resoperacaors','resultadooperacao','resultadodaoperacao','resultado','resultadors','resultadoliquido','resoper'] if k in names),None)
            if dt!=None and pnl!=None: break
        else: continue
        break
    else: raise ValueError('Faltam colunas Abertura e Res. Operação em reais.')
    trades=[]
    ignored=0
    for r in rows:
        if not any(r): continue
        try:
            v=r[pnl].strip().replace('R$','').replace(' ','')
            if ',' in v: v=v.replace('.','').replace(',','.')
            value=Decimal(v.replace('(','-').replace(')',''))
            if not value.is_finite(): raise ValueError()
            date=r[dt].strip()
            when=next(datetime.strptime(date[:len(sample)],fmt) for fmt,sample in [
                ('%d/%m/%Y %H:%M:%S','01/02/2025 10:00:00'),('%d/%m/%Y %H:%M','01/02/2025 10:00'),('%d/%m/%Y','01/02/2025')] if matches(fmt,date[:len(sample)]))
            trades.append((when,value))
        except Exception: ignored+=1
    if not trades: raise ValueError('Nenhuma operação válida.')
    return summarize(trades,ignored)

def summarize(trades,ignored=0):
    equity=peak=dd=win=loss=Decimal(0)
    days,hours=defaultdict(int),defaultdict(int)
    wins=losses=w=l=mw=ml=0
    curve=[{'n':0,'saldo':0}]
    for date,v in sorted(trades,key=lambda x:x[0]):
        equity+=v
        peak=max(peak,equity)
        dd=max(dd,peak-equity)
        curve.append({'n':len(curve),'saldo':float(equity)})
        days['Seg Ter Qua Qui Sex Sáb Dom'.split()[date.weekday()]]+=v
        hours[date.strftime('%Hh')]+=v
        w=w+1 if v>0 else 0
        l=l+1 if v<0 else 0
        mw=max(mw,w)
        ml=max(ml,l)
        if v>0: wins+=1; win+=v
        if v<0: losses+=1; loss-=v
    return dict(curve=curve,days=days,hours=dict(sorted(hours.items())),stats={
        'Resultado (R$)':equity,'Drawdown (R$)':dd,'Operações':len(trades),'Acerto (%)':round(wins*100/len(trades),2) if trades else '—',
        'Fator de lucro':round(win/loss,2) if loss else '—','Payoff':round(win*losses/(loss*wins),2) if loss and wins else '—',
        'Ganhos seguidos':mw,'Perdas seguidas':ml,'Linhas ignoradas':ignored})

def matches(fmt,s):
    try: datetime.strptime(s,fmt); return True
    except ValueError: return False
