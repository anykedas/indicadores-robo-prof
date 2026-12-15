import csv, io, json, math
from datetime import datetime
from pathlib import Path
from functools import lru_cache
from uuid import uuid4
import httpx
from report import norm

SOURCES=dict(zip(('WDO5','WIN5','WIN15','WDO15'),["cpjost/MME9-WDOFUT/be2055de2616619353b98860e9b13c9be8d41b8f/WDOFUT_F_0_5min.csv","Bielhpp/MarketPrediction_WinfutBr-CandlestickChart/461145efd167237f796179b553ea7860b05ef247/winfut_5min.xlsx","geansm2/win-arbitrage-research/af45ef161767e6cd65d8167a6bb5b80f61116dca/data/Base_WIN_15M.csv","geansm2/win-arbitrage-research/af45ef161767e6cd65d8167a6bb5b80f61116dca/data/Base_WDO_15M.csv"]))
CACHE=Path('/root/.cache/historico')
CACHE.mkdir(exist_ok=True)


def number(s):
    if isinstance(s,str) and ',' in s:
        s=s.replace('.','').replace(',','.')
    v=float(s)
    if not math.isfinite(v) or v<=0: raise ValueError('Preço inválido.')
    return v


def csv_rows(raw):
    try: text=raw.decode('utf-8-sig')
    except UnicodeDecodeError: text=raw.decode('cp1252')
    reader=csv.reader(io.StringIO(text),delimiter=';' if ';' in text[:500] else ',')
    header=[norm(v) for v in next(reader,[])]
    def column(*names):
        for k in names:
            if k in header: return header.index(k)
        raise ValueError('Coluna ausente: '+names[0])
    dt=column('data','date','datetime','datahora')
    hour=next((header.index(k) for k in ('hora','time') if k in header),None)
    cols=[column('abertura','open'),column('maxima','maximo','high'),column('minima','minimo','low'),column('fechamento','close')]
    fmt=None
    symbol=None
    for i,r in enumerate(reader,2):
        if not any(r):continue
        try:
            if 'ativo' in header:
                current=r[header.index('ativo')]
                if symbol and current!=symbol: raise ValueError('Use somente um ativo.')
                symbol=current
            stamp=r[dt].strip()+(' '+r[hour].strip() if hour is not None else '')
            if fmt is None:
                day=stamp.split()[0]
                fmt=('%Y-%m-%d' if '-' in day else '%d/%m/%Y' if len(day)==10 else '%d/%m/%y')+(' %H:%M:%S' if stamp.count(':')==2 else ' %H:%M')
            yield (datetime.strptime(stamp,fmt),*(number(r[j]) for j in cols))
        except (ValueError,IndexError) as exc:
            raise ValueError(f'Confira data, hora, ativo e preços da linha {i}.') from exc


def xlsx_rows(raw):
    from openpyxl import load_workbook
    book=load_workbook(io.BytesIO(raw),read_only=True,data_only=True)
    for row in book.worksheets[0].iter_rows(min_row=2,max_col=5,values_only=True):
        if row[0] is not None: yield (row[0],*map(number,row[1:]))
    book.close()


def normalize(rows):
    candles={}
    for dt,o,h,l,c in rows:
        if not isinstance(dt,datetime) or l>min(o,c) or h<max(o,c): raise ValueError(f'Candle inválido em {dt}.')
        if dt in candles and candles[dt]!=(o,h,l,c): raise ValueError(f'Preços conflitantes em {dt}.')
        candles[dt]=(o,h,l,c)
        if len(candles)>150000: raise ValueError('Máximo de 150 mil candles.')
    if len(candles)<2: raise ValueError('Histórico insuficiente.')
    return [(k,*candles[k]) for k in sorted(candles)]


@lru_cache(maxsize=4)
def history(key):
    path=SOURCES[key]
    dest=CACHE/(key+'-'+path.split('/')[2])
    if dest.exists():
        return [(datetime.fromisoformat(s),*r) for s,*r in json.loads(dest.read_text())]
    raw=httpx.get('https://raw.githubusercontent.com/'+path,timeout=40).raise_for_status().content
    rows=normalize(xlsx_rows(raw) if path.endswith('xlsx') else csv_rows(raw))
    tmp=CACHE/uuid4().hex
    tmp.write_text(json.dumps(rows,default=str))
    tmp.replace(dest)
    return rows


def metadata(key):
    rows=history(key)
    repo,rev=SOURCES[key].split('/',2)[:2],SOURCES[key].split('/',2)[2]
    return dict(id=key,start=str(rows[0][0].date()),end=str(rows[-1][0].date()),count=len(rows),
                url='https://github.com/'+'/'.join(repo)+'/blob/'+rev)
