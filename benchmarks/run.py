from simulator import *
from market import *
from db import query
from collections import Counter
import numpy as np, unicodedata, time
from functools import lru_cache
from numpy.lib.stride_tricks import sliding_window_view
np.seterr(all='ignore')
P=Lark(PARSER.source_grammar.replace('?stmt: block','?stmt: "for" NAME ":=" expr "to" expr "do" stmt -> loop\n     | block').replace('NAME ["(" [expr] ")"] -> action','NAME ["(" [expr ("," expr)*] ")"] -> action').replace('NAME "(" NAME_OR_NUM "," NAME ")" -> average','"abs" "(" expr ")" -> absolute').replace('NAME "[" INT "]"','NAME "[" expr "]"'),parser='lalr',maybe_placeholders=False)
def roll(x,n,kind='mean'):
    n=int(n)
    a=sliding_window_view(x,n)
    if kind=='wma': y=a@np.arange(1,n+1)/(n*(n+1)/2)
    elif kind=='mad': y=np.mean(abs(a-a.mean(axis=1)[:,None]),axis=1)
    else:y=getattr(np,kind)(a,axis=1)
    return np.r_[np.full(n-1,np.nan),y]
def ema(x,n,wilder=False):
    a=(1/n if wilder else 2/(n+1))
    y=np.full(len(x),np.nan)
    valid=np.flatnonzero(np.isfinite(x))
    if len(valid)<n:return y
    j=valid[0]+n-1
    y[j]=np.mean(x[valid[0]:j+1])
    for i in range(j+1,len(x)):y[i]=y[i-1]+a*(x[i]-y[i-1])
    return y
def lag(x,n=1):return np.r_[np.full(n,np.nan),x[:-n]] if n else x

def setup(key):
    global bars,arr,c,h,l,o,fee,point,slip,mins
    bars=history(key)
    mins=int(key[3:])
    point,slip=(.2,5) if key[:3]=='WIN' else (10,.5)
    fee=1
    o,h,l,c=np.array([b[1:] for b in bars]).T
    arr=dict(open=o,high=h,low=l,close=c,lastcalctime=np.array([b[0].hour*100+b[0].minute for b in bars]))
    if key!='WIN5':
        raw=httpx.get('https://raw.githubusercontent.com/'+SOURCES[key],timeout=45).raise_for_status().content
        rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';'))
        idx=rows[0].index('Volume' if key=='WDO5' else 'Volume Financeiro')
        def stamp(r):return datetime.strptime(r[1]+' '+r[2],'%d/%m/%Y %H:%M:%S') if key=='WDO5' else datetime.strptime(r[0],'%d/%m/%y %H:%M')
        vals={stamp(r):float(r[idx].replace('.','').replace(',','.')) for r in rows[1:] if r}
        arr['volume']=np.array([vals[b[0]] for b in bars])
    else:
        import openpyxl
        w=openpyxl.load_workbook(io.BytesIO(httpx.get('https://raw.githubusercontent.com/'+SOURCES[key],timeout=35).content),read_only=True,data_only=True)
        vals={r[23]:r[24] for r in w.worksheets[0].iter_rows(min_row=2,values_only=True)}
        arr['volume']=np.array([float(vals[b[0]]) for b in bars])
    vol=arr['volume']
    pv=0;v=0;day=None;vw=[]
    for j,bar in enumerate(bars):
        if bar[0].date()!=day:day=bar[0].date();pv=v=0
        v+=vol[j];pv+=vol[j]*(h[j]+l[j]+c[j])/3
        vw.append(pv/v if v else c[j])
    arr['vw']=np.array(vw)
    arr['hv']=roll(np.log(c/lag(c)),20,'std')*100*np.sqrt(252)
    arr['faststo']=100*(c-roll(l,5,'min'))/(roll(h,5,'max')-roll(l,5,'min'))
    arr['simple9']=100*roll(np.maximum(c-lag(c),0),9)/roll(abs(c-lag(c)),9)
    X=np.arange(100)-49.5
    slope=sliding_window_view(c,100)@X/(X@X)
    line=roll(c,100)[99:]+49.5*slope
    sigma=np.sqrt(np.maximum(0,roll(c,100,'std')[99:]**2-slope**2*(X@X)/100))
    arr['regsup']=np.r_[np.full(99,np.nan),line+2*sigma]
    arr['reginf']=np.r_[np.full(99,np.nan),line-2*sigma]
    tr=np.maximum(h-l,np.maximum(abs(h-lag(c)),abs(l-lag(c))))
    tr[0]=h[0]-l[0]
    arr['tr']=tr
    arr['date']=np.array([(dt.year-1900)*10000+dt.month*100+dt.day for dt,*_ in bars])
    arr['atr14']=roll(tr,14)
    arr['atr100']=roll(tr,100)
    arr['openresult']=np.zeros(len(c))
    arr['macdline']=ema(c,12)-ema(c,26)
    arr['macdsig']=ema(arr['macdline'],9)
    arr['lw']=np.where((c>ema(c,20))&(l<roll(l,3)),1,np.where((c<ema(c,20))&(h>roll(h,3)),-1,0))
    arr['bbreak']=np.where(c>ema(c,20)+2*roll(c,20,'std'),1,np.where(c<ema(c,20)-2*roll(c,20,'std'),-1,0))
    for n in (2,3,4):
        # Confirm pivots only after n future bars have already closed
        arr['pivot'+str(n)]=np.zeros(len(c))
        hi=roll(h,n*2+1,'max');lo=roll(l,n*2+1,'min')
        for i in range(n*2,len(c)):
            arr['pivot'+str(n)][i]=h[i-n] if hi[i]==h[i-n] else l[i-n] if lo[i]==l[i-n] else arr['pivot'+str(n)][i-1]
    a=c
    levels=[]
    for _ in range(6):
        a=ema(a,9);levels.append(a)
    arr['tilsonval']=8*levels[2]-12*levels[3]+6*levels[4]-levels[5]
    kama=c.copy()
    er=abs(c-lag(c,4))/(4*roll(abs(c-lag(c)),4))
    for i in range(4,len(c)):
        sc=(np.nan_to_num(er[i])*(2/3-2/21)+2/21)**2
        kama[i]=kama[i-1]+sc*(c[i]-kama[i-1])
    arr['kama']=kama
    for n in [2,5,6,8,9,14,21]:
        delta=np.diff(c,prepend=np.nan)
        up=ema(np.maximum(delta,0),n,True)
        down=ema(np.maximum(-delta,0),n,True)
        arr['rsi'+str(n)]=100*up/(up+down)
    for n in [6,9,14]:
        a=h-lag(h);b=lag(l)-l
        p=ema(np.where((a>b)&(a>0),a,0),n,True)
        m=ema(np.where((b>a)&(b>0),b,0),n,True)
        arr['di'+str(n)+'a']=p
        arr['di'+str(n)+'b']=m
        if n==14:
            arr['dx']=100*abs(p-m)/(p+m)
            arr['simpleifr']=100*roll(np.maximum(delta,0),14)/roll(abs(delta),14)
        arr['adx'+str(n)]=ema(100*abs(p-m)/(p+m),n,True)
    for n in [1,6,7,17]:
        hh=roll(h,n);ll=roll(l,n);out=np.full(len(c),np.nan);state=0
        for i in range(n,len(c)):
            if c[i]>hh[i-1]:state=1
            elif c[i]<ll[i-1]:state=-1
            out[i]=ll[i] if state==1 else hh[i] if state==-1 else np.nan
        arr['hilo'+str(n)]=out
        if n==6:arr['hilodir']=(out==ll).astype(float)
    sto=100*(c-roll(l,14,'min'))/(roll(h,14,'max')-roll(l,14,'min'))
    arr['sto']=roll(sto,3)
    typical=(h+l+c)/3
    arr['cci']=(typical-roll(typical,21))/(.015*roll(typical,21,'mad'))
    arr['keltner']=ema(c,20)-2.01*ema(tr,20)
    arr['didia']=roll(c,3)/roll(c,4)-1
    arr['slowma']=roll(arr['sto'],3)
    arr['maxprev']=lag(roll(h,10,'max'))
    arr['minprev']=lag(roll(l,10,'min'))
    arr['movifr1']=ema(arr['rsi6'],5)
    arr['movifr2']=ema(arr['rsi9'],12)
    atr=ema(tr,14)*2
    line=np.full(len(c),np.nan)
    bull=True
    for i in range(13,len(c)):
        if i==13:line[i]=c[i]-atr[i];continue
        if bull and c[i]<line[i-1]:bull=False;line[i]=c[i]+atr[i]
        elif not bull and c[i]>line[i-1]:bull=True;line[i]=c[i]-atr[i]
        else:line[i]=max(line[i-1],c[i]-atr[i]) if bull else min(line[i-1],c[i]+atr[i])
    arr['atrstop']=line
    arr['rsisto']=(arr['rsi9']-roll(arr['rsi9'],9,'min'))/(roll(arr['rsi9'],9,'max')-roll(arr['rsi9'],9,'min'))
    daily={}
    prior=[];lowd=[]
    for dt,_,hh,ll,_ in bars:
        if dt.date() not in daily:prev=list(daily.values())[-1] if daily else np.nan
        daily[dt.date()]=min(daily.get(dt.date(),ll),ll)
        prior.append(prev);lowd.append(daily[dt.date()])
    arr['prevlow']=np.array(prior);arr['daylow']=np.array(lowd)

def translate(s,id):
    s=re.sub(r'//[^\n]*|\{.*?\}|\(\*.*?\*\)',' ',s.lower(),flags=re.S)
    s=' '.join(unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().split())
    words=dict(inicio='begin',fim='end',se='if',entao='then',senao='else',e='and',ou='or',fechamento='close',abertura='open',minima='low',maxima='high',parametro='input',real='float',inteiro='integer',booleano='boolean')
    s=re.sub(r'\b\w+\b',lambda m:words.get(m[0],m[0]),s)
    if id in (0,1):
        a=s.index('function sinal_larry')
        b=s.index('end; begin ',s.index('function sinal_bollinger'))+5
        s=s[:a]+s[b:]
        s=re.sub(r'nomeestrategia\(".*?"\);','',s)
        s=s.replace('(true);','(1);').replace('(false);','(0);')
        s=re.sub('sinal_larrywilliams\\(.*?\\)','lw',s)
        s=re.sub('sinal_bollingerbreakout\\(.*?\\)','bbreak',s)
        s=re.sub('sinalpb := sinal_primeirabarra\\(.*?\\);','if (not primeirabarradefinida) or (time <= pb_horainicio) then sinalpb:=0 else if high>maximaprimeirabarra then sinalpb:=1 else if low<minimaprimeirabarra then sinalpb:=-1 else sinalpb:=0;',s)
        s=s.replace('xaverage','mediaexp').replace('adx(adx_periodo, 1)','dx').replace('rsi(rsi_periodo, 1)','simpleifr').replace('dipdim(adx_periodo)','dipdim(14)')
        s=s.replace('avgtruerange(filtro_volatilidade_atrperiodo, 0)','atr14').replace('avgtruerange(regime_atr_curto, 0)','atr14').replace('avgtruerange(regime_atr_longo, 0)','atr100')
    if id==36:
        s=s.replace('traillingstop(true)','traillingstop(1)').replace('(-50)','(0)').replace('histvolatility(periodovh,0)','hv').replace('vwap(1)','vw').replace('rsi(9,1)','simple9').replace('faststochastic(5)','faststo')
        s=re.sub(r'rgb\(.*?\)','0',s)
    if id==34:
        s='var entryprice:float; compra,venda,green,red,updateprice,timeok:boolean; begin begin timeok:=(time>900) and (time<1730); '+s[s.index('green :='):]
        s=s.replace('lrcsup','regsup').replace('lrcinf','reginf').replace('abs(price)','abs(buyprice+sellprice)').replace('contratos)','1)')
        s=re.sub('dinamicordersgrid\\(.*?\\);','grid; ',s)
        s=s.replace('nop; nop; nop; end; end;','end; end;')
    if id==8:s=s[:s.index('end; var compra')+4]
    if id==9:s=s[:s.index('begin sumy')]+'begin x:=macdline; y:=macdsig; '+s[s.index('if hi > x then'):]
    if id==25:s=re.sub(r'dados\d \(close\);','',s);s=re.sub('volume .*?;','0;',s)
    if id==28:s=s.replace('then ;','then nop;')
    if id==48:s=s.replace('hiloactivator(6)|1|','hilodir').replace('hiloactivator(6)[1]|1|','hilodir[1]')
    if id==2:s=s[s.index('end;')+4:]
    if id==11:s='var '+s[s.index('end;')+4:];s=s.replace('mediaexp(5,ifr(6))','movifr1').replace('mediaexp(12,ifr(9))','movifr2')
    if id==41:s=re.sub('maioralta := high.*?sinalcompra :=','maioralta := maxprev; menorbaixa := minprev; sinalcompra :=',s)
    s=re.sub(r'\b(?:plot\d*|noplot|setplot\w+|paintbar|consolelog)\s*\([^;]*?\)(?=;| else| end)','noop',s)
    s=re.sub(r'\bif\s*\(c_doji\(2\).*?noop;','',s)
    s=re.sub(r'\bnoop\b','nop',s)
    s=re.sub(r'\s*([(),|])\s*',r'\1',s)
    s=re.sub(r'([)|])(?=[a-z])',r'\1 ',s)
    s=re.sub(r'topbottomdetector\((\d)\)',r'pivot\1',s).replace('topbottomdetector(topos1)','pivot3')
    s=s.replace('rsi(pr,0)','rsi(8,0)').replace('adaptivemovingaverage(4,2,20)','kama')
    s=re.sub(r'tilson\(1(?:\.00)?,9\)','tilsonval',s)
    s=s.replace('calctime(lastcalctime,4)','nexttime')
    s=s.replace('media(3,(slowstochastic(pe)))','slowma')
    s=s.replace('priorcote(3)','prevlow').replace('lowd(0)','daylow')
    s=re.sub(r'\b(?:rsi|ifr)\((\d+)(?:,0)?\)',r'rsi\1',s)
    s=re.sub(r'\badx\((\d+),\1\)',r'adx\1',s)
    s=re.sub(r'\bdipdim\((\d+)\)(?:\|([01])\|)?',lambda m:'di'+m[1]+('b' if m[2]=='1' else 'a'),s)
    s=s.replace('didiindex(4,4,3,0,4,0)','didia').replace('cci(21)','cci').replace('rsistochastic(9)','rsisto')
    s=s.replace('slowstochastic(14)','sto').replace('slowstochastic(pe)','sto').replace('keltnerch(2.01,20,1)|1|','keltner')
    s=s.replace('stopatr(desvio,periodo,modo)','atrstop').replace('calctime(time,tempod)','nexttime')
    params={k:float(v) for k,v in re.findall(r'\b(\w+)\(([\d.]+)\);',s.split('begin')[0])}
    def val(x):return params[x] if x in params else float(x)
    s=re.sub(r'hiloactivator\((\w+)\)',lambda m:'hilo'+str(int(val(m[1]))),s)
    def vector(m):
        key='vec'+str(len(arr))
        func,args=m[1],m[2].split(',')
        if func=='bollingerbands':
            dev,n,mode=map(val,args)
            mid=roll(c,n,'wma' if mode==3 else 'mean')
            arr[key]=mid+(1 if m[3]=='0' else -1)*dev*roll(c,n,'std')
        elif func in ('highest','lowest'):
            x=args[0].split('[')[0]
            arr[key]=roll(lag(arr[x],1 if '[1]' in args[0] else 0),val(args[1]),'max' if func=='highest' else 'min')
        else:
            n=int(val(args[0]))
            arr[key]=(ema if func=='mediaexp' else roll)(arr[args[1]],n)
        return key
    s=re.sub(r'\b(media|mediaexp|bollingerbands|highest|lowest)\(([\w.,\[\]]+)\)(?:\|([01])\|)?',vector,s)
    return s

@v_args(inline=True)
class Engine(Strategy):
    def loop(self,name,start,end,body):
        def fn():
            a,b=int(start()),int(end())
            if b-a>2000:raise ValueError('loop')
            for j in range(a,b+1):self.series[name][-1]=j;body()
        return fn
    def absolute(self,x):return lambda:abs(x())
    def read(self,name):
        if name in arr:return lambda:arr[name][self.i]
        if name in ['buyposition','sellposition','isbmf','barduration','bartype','nexttime']:return lambda:self.env[name]
        return super().read(name)
    def previous(self,name,n):
        def get():
            idx=self.i-int(n())
            if idx<0:return math.nan
            if idx>self.i:raise ValueError('Índice futuro')
            return arr[name][idx] if name in arr else self.series[name][idx]
        return get
    def action(self,name,*params):
        if name=='grid':
            def grid():
                side=1 if self.env['isbought'] else -1
                qty=abs(self.env['position'])
                anchor=self.series['entryprice'][-1]
                dist=slip*10*side
                stop=anchor-11*dist
                cover='selltocover' if side==1 else 'buytocover'
                self.pending.append((cover+'stop',[stop,stop,qty]))
                self.pending.append((cover+'limit',[anchor+2*dist,1]))
                for k in range(1,4):
                    if qty+k<=11:self.pending.append(('buylimit' if side==1 else 'sellshortlimit',[anchor+(1-qty-k)*dist,1]))
                for k in range(1,qty+(2 if side==1 else 1)):self.pending.append((cover+'limit',[anchor+(1-k)*dist,1]))
            return grid
        if name=='nop' or name.startswith('plot'):return lambda:None
        if not re.fullmatch(r'(buy|sellshort|buytocover|selltocover)(atmarket|stop|limit)|closeposition',name):raise ValueError(name)
        def execute():
            self.pending.append((str(name),[p() for p in params]))
        return execute

def test(idx,body):
    for k in list(arr):
        if k.startswith('vec'):del arr[k]
    source=translate(body,idx)
    s=Engine(bars)
    step=s.transform(P.parse(source))
    s.pending=[]
    pos=0;entry=0;paid=0;lots=0
    realized=0;peak=0;dd=0;mtmpeak=0;mtmdd=0
    results=[];amb=0;forced=0;invalid=0;maxqty=0
    def deal(direction,price,qty):
        nonlocal pos,entry,realized,peak,dd,maxqty
        if pos*direction<0:
            qty=min(qty,abs(pos))
            profit=round(((price-entry)*(1 if pos>0 else -1)*point-fee-2*slip*point)*qty,2)
            results.append(profit);realized+=profit;peak=max(peak,realized);dd=max(dd,peak-realized)
            pos+=qty*direction
            if not pos:entry=0
        else:
            entry=(abs(pos)*entry+qty*price)/(abs(pos)+qty)
            pos+=qty*direction;maxqty=max(maxqty,abs(pos))
    for i,(dt,op,hi,lo,cl) in enumerate(bars):
        orders=s.pending;s.pending=[]
        market=[];pending=[]
        for name,args in orders:
            side=1 if name.startswith('buy') else -1
            cover='cover' in name
            if name=='closeposition':
                if pos:market=[(-1 if pos>0 else 1,abs(pos),True)]
                else:market=[]
                pending=[];break
            if name.endswith('atmarket'):
                market.append((side,int(args[0]) if args else 1,cover))
            else:
                qty=int(args[-1]) if len(args)==(3 if name.endswith('stop') else 2) else 1
                pending.append((side,args[0],qty,cover,name.endswith('stop')))
        for side,qty,cover in market:
            if cover and pos*side>=0:continue
            if pos*side>0 and idx!=40:continue
            deal(side,op,qty)
        candidates=[]
        for side,trigger,qty,cover,stop in pending:
            if not np.isfinite(trigger):continue
            if cover and side*pos>=0:continue
            if idx!=34 and not cover and side*pos>0:continue
            if cover and stop and side*(trigger-entry)<0 and idx not in [16,41,58]:
                stop=False;invalid+=1
            up=(side==1)==stop
            if (hi>=trigger if up else lo<=trigger):
                fill=max(trigger,op) if up else min(trigger,op)
                candidates.append((side,fill,qty,cover))
        if candidates:
            if pos:
                if idx==34:
                    for side,fill,qty,cover in candidates:
                        if not cover and side*pos>0:deal(side,fill,qty)
                options=[v for v in candidates if v[0]*pos<0]
                if options:
                    if len(set(x[1] for x in options))>1:amb+=1
                    worst=min(options,key=lambda x:x[1]*pos)
                    for side,fill,qty,cover in options:
                        if pos and fill==worst[1]:deal(side,fill,qty)
            elif len(set(x[0] for x in candidates))>1:
                amb+=1
            else:
                for side,fill,qty,cover in candidates:
                    if not cover:deal(side,fill,qty)
        s.i=i
        hh=dt.hour*100+dt.minute
        t=dt.hour*60+dt.minute+int(s.params.get('tempod',0))
        s.env=dict(isbought=pos>0,issold=pos<0,hasposition=bool(pos),position=pos,currentbar=i,time=hh,date=(dt.year-1900)*10000+dt.month*100+dt.day,
           true=True,false=False,buyprice=entry if pos>0 else 0,sellprice=entry if pos<0 else 0,buyposition=max(pos,0),sellposition=max(-pos,0),isbmf=True,barduration=mins,bartype=1,nexttime=t//60*100+t%60)
        for series in s.series.values():series.append(series[-1] if series else 0)
        step()
        equity=realized+(cl-entry)*pos*point-abs(pos)*(fee+2*slip*point)
        mtmpeak=max(mtmpeak,equity);mtmdd=max(mtmdd,mtmpeak-equity)
    if pos:
        forced=1;deal(-1 if pos>0 else 1,cl,abs(pos))
    return dict(net=round(realized,2),dd=round(dd,2),mtm=round(mtmdd,2),n=len(results),win=round(100*sum(x>0 for x in results)/len(results),1) if results else 0,amb=amb,forced=forced,invalid=invalid,maxqty=maxqty)

# This translator applies only to the pinned examples, in manifest order.
root=Path(__file__).resolve().parent
manifest=json.loads((root/'results.json').read_text(encoding='utf8'))
catalog={r['id']:r for r in query("select id,title,body,url from examples where kind='Robô'")}
rows=[catalog[r['id']] for r in manifest[:60]]
if len(rows)!=60 or len({r['id'] for r in rows})!=60:
    raise RuntimeError('Biblioteca diferente da revisão testada.')
def batch(key):
    setup(key)
    out=[]
    for idx,r in enumerate(rows):
        result=dict(key=key,idx=idx,name=r['title'],url=r['url'],id=r['id'])
        try:
            result.update(test(idx,r['body']))
        except Exception as e:
            result['err']=str(e)[:180]
            print(idx,key,result['err'],flush=True)
        out.append(result)
    return out

if __name__=='__main__':
    import multiprocessing
    with multiprocessing.Pool(4) as pool:runs=pool.map(batch,['WIN5','WIN15','WDO5','WDO15'])
    (root/'replay.json').write_text(json.dumps(sum(runs,[]),ensure_ascii=False,indent=2),encoding='utf8')
