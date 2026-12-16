"""Restricted NTSL interpreter. Never evaluates Python from an input."""
import math,operator,re
from decimal import Decimal
from lark import Lark,Transformer,UnexpectedInput,v_args
from lark.exceptions import VisitError
from report import summarize

PARSER=Lark(r"""
start: ["input" param+] ["var" decl+] block [";"|"."]
param: NAME "(" SIGNED_NUMBER ")" ";"
decl: NAME ("," NAME)* ":" ("integer"|"float"|"boolean") ";"
block: "begin" (stmt ";"?)* "end"
?stmt: block | "if" expr "then" stmt ["else" stmt] -> branch
     | NAME ":=" expr -> assign
     | NAME ["(" [expr] ")"] -> action
?expr: expr "or" conjunction -> either
     | conjunction
?conjunction: conjunction "and" relation -> both
            | relation
?relation: sum CMP sum -> binary
         | sum
?sum: sum ADD product -> binary
    | product
?product: product MUL atom -> binary
        | atom
?atom: "(" expr ")" | NUMBER -> const
     | "not" atom -> negate
     | "-" atom -> minus
     | NAME "(" arg "," arg ["," arg] ")" ["|" INT "|"] -> average
     | NAME "[" INT "]" -> previous
     | NAME ["(" ")"] -> read
CMP: "<="|">="|"<>"|"="|">"|"<"
ADD: "+"|"-"
MUL: "*"|"/"
?arg: NAME | NUMBER
%import common.SIGNED_NUMBER
NAME: /[a-z_]\w*/
%import common.INT
%import common.NUMBER
%import common.WS
%ignore WS
""",parser='lalr',maybe_placeholders=False)
OPS={'+':operator.add,'-':operator.sub,'*':operator.mul,'/':operator.truediv,'=':operator.eq,'<>':operator.ne,'>':operator.gt,'<':operator.lt,'>=':operator.ge,'<=':operator.le}
ORDERS={'buyatmarket':1,'sellshortatmarket':-1,'selltocoveratmarket':0,'buytocoveratmarket':0,'closeposition':0}
SERIES={'open':1,'high':2,'low':3,'close':4,'abertura':1,'maxima':2,'minima':3,'fechamento':4}
STATE='isbought issold hasposition position currentbar time date true false buyprice sellprice'.split()


@v_args(inline=True)
class Strategy(Transformer):
    def __init__(self,bars):
        super().__init__()
        self.bars=bars
        self.params={}
        self.series={}
        self.cache={}
        self.orders=set()
        self.env={}
        self.pos=0
        self.price=0

    def start(self,*parts):return parts[-1]
    def param(self,name,v):self.params[str(name)]=float(v)
    def decl(self,*names):
        for name in names:self.series[str(name)]=[]
    def const(self,n):return lambda:float(n)
    def binary(self,a,op,b):return lambda:OPS[op](a(),b())
    def both(self,a,b):return lambda:a() and b()
    def either(self,a,b):return lambda:a() or b()
    def negate(self,a):return lambda:not a()
    def minus(self,a):return lambda:-a()

    def read(self,name):
        if name in self.params:return lambda:self.params[name]
        if name in self.series:return lambda:self.series[name][-1]
        if name in SERIES:return lambda:self.bars[self.i][SERIES[name]]
        if name in STATE:return lambda:self.env[name]
        raise ValueError(f'Identificador não suportado: {name}')

    def previous(self,name,n):
        offset=int(n)
        if name not in self.series and name not in SERIES:raise ValueError(f'Série não suportada: {name}')
        def fn():
            if self.i<offset: return math.nan
            if name in SERIES:return self.bars[self.i-offset][SERIES[name]]
            return self.series[name][-offset-1]
        return fn

    def average(self,func,n,field,*extra):
        def value(x):
            return self.params[x] if x in self.params else float(x)
        if func in ('highest','lowest','bollingerbands'):
            import numpy as np
            if func=='bollingerbands':
                if len(extra)!=2 or extra[1] not in ('0','1'):raise ValueError('Confira a banda selecionada.')
                deviation,mode=value(n),value(extra[0])
                if mode not in range(4):raise ValueError('Modo de Bollinger deve ser de 0 a 3.')
                n,field=field,'close'
            elif extra:raise ValueError('Argumentos inválidos.')
            else:n,field=field,n
            size=value(n)
            if field not in SERIES or not 1<=size<=10000 or not size.is_integer():raise ValueError('Janela ou série inválida.')
            size=int(size)
            key=func,n,field,extra
            if key not in self.cache:
                if len(self.cache)>=16 or size*len(self.bars)>30000000:raise ValueError('Reduza as janelas ou o histórico.')
                data=np.array([b[SERIES[field]] for b in self.bars],dtype=float)
                out=np.full(len(data),np.nan)
                if len(data)>=size:
                    w=np.lib.stride_tricks.sliding_window_view(data,size)
                    if func=='highest':result=w.max(1)
                    elif func=='lowest':result=w.min(1)
                    else:
                        center=w.mean(1)
                        if mode in (1,2):
                            alpha=2/(size+1) if mode==1 else 1/size
                            for i in range(1,len(center)):
                                center[i]=alpha*data[i+size-1]+(1-alpha)*center[i-1]
                        elif mode==3:center=w@np.arange(1,size+1)/(size*(size+1)/2)
                        result=center+w.std(1)*deviation*(1 if extra[1]=='0' else -1)
                    out[size-1:]=result
                self.cache[key]=out
            return lambda:self.cache[key][self.i]
        if extra:raise ValueError('Argumentos de média inválidos.')
        if func not in ('media','mediaexp') or field not in SERIES:
            raise ValueError(f'Função ou série não suportada: {func}({n},{field})')
        period=float(n) if n.isdigit() else self.params.get(n,0)
        if not 1<=period<=10000 or not period.is_integer():raise ValueError('Período de média inválido.')
        size=int(period)
        key=func,size,field
        if key not in self.cache:
            if len(self.cache)>=16:raise ValueError('Máximo de 16 médias distintas.')
            values=[]
            total=0
            idx=SERIES[field]
            for i,bar in enumerate(self.bars):
                total+=bar[idx]
                if i>=size:total-=self.bars[i-size][idx]
                if i<size-1:values.append(math.nan)
                elif func=='media' or i==size-1:values.append(total/size)
                else:values.append(values[-1]+2/(size+1)*(bar[idx]-values[-1]))
            self.cache[key]=values
        return lambda:self.cache[key][self.i]

    def assign(self,name,expr):
        if name not in self.series:raise ValueError(f'Variável não declarada: {name}')
        def execute():self.series[name][-1]=expr()
        return execute

    def action(self,name,qty=None):
        if name=='studio_plot_ignored':return lambda:None
        if name not in ORDERS:raise ValueError(f'Ordem ou comando não suportado: {name}. Use o relatório do Profit.')
        direction=ORDERS[name]
        self.orders.add(direction)
        def execute():
            if self.i<self.start_at:return
            if self.next is not None:raise ValueError('Múltiplas ordens no mesmo candle não são suportadas.')
            if self.opposite and direction and self.pos and not qty:
                if self.pos*direction<0:self.next=0
                return
            if direction and self.pos:raise ValueError('Aumento ou reversão de posição não suportado.')
            if not direction and (not self.pos or name=='selltocoveratmarket' and self.pos<0 or name=='buytocoveratmarket' and self.pos>0):
                raise ValueError('Saída incompatível com a posição.')
            amount=qty() if qty else (1 if direction else abs(self.pos))
            if not 1<=amount<=100000 or int(amount)!=amount:raise ValueError('Quantidade inválida.')
            if not direction and amount!=abs(self.pos):raise ValueError('Saída parcial não suportada.')
            self.next=direction*int(amount)
        return execute

    def branch(self,condition,yes,no=None):
        def execute():
            if condition():yes()
            elif no:no()
        return execute

    def block(self,*items):
        def execute():
            for step in items:step()
        return execute


def simulate(code,bars,point,fee,slip,start_at=0,compact=False):
    if len(code)>30000 or len(bars)<2:raise ValueError('Confira tamanho do código e período selecionado.')
    if not (0<point<=100000 and 0<=fee<=100000 and 0<=slip<=100000):raise ValueError('Valores financeiros inválidos.')
    source=re.sub(r'//[^\n]*|\{.*?\}|\(\*.*?\*\)',' ',code.lower(),flags=re.S)
    s=Strategy(bars)
    s.start_at=start_at
    s.opposite=all(x in source for x in ('diffval4','diffval3','diffval2','highest','lowest','sellshortatmarket','buyatmarket'))
    source=re.sub(r'\b(?:setplotcolor|setplotwidth|plot\d*)\s*\([\w\s,.]+\)(?=\s*;)', 'studio_plot_ignored',source)
    try:
        tree=PARSER.parse(source)
        if len(list(tree.iter_subtrees()))*len(bars)>30000000:raise ValueError('Reduza o intervalo de datas.')
        step=s.transform(tree)
    except UnexpectedInput as exc:
        raise ValueError(f'NTSL fora do subconjunto local perto da linha {exc.line}: {exc.get_context(source,28)}') from None
    except VisitError as exc:raise ValueError(str(exc.orig_exc)) from None
    if not s.orders.intersection({1,-1}):raise ValueError('Nenhuma entrada a mercado encontrada.')
    events=[]
    pnl=[]
    def close(dt,price,forced):
        result=round(((price-s.price)*s.pos-2*slip*abs(s.pos))*point-fee*abs(s.pos),2)
        if compact:
            events.append(result)
            s.pos=0
            return
        pnl.append((s.enter,Decimal(str(result))))
        events.append(dict(start=str(s.enter),end=str(dt),qty=s.pos,entry=s.price,exit=price,net=result,forced=forced))
        s.pos=0
    s.next=None
    for i,(dt,o,h,l,c) in enumerate(bars):
        s.i=i
        if s.next is not None:
            if s.next:s.pos,s.price,s.enter=s.next,o,dt
            else:close(dt,o,False)
            s.next=None
        for series in s.series.values():series.append(series[-1] if series else math.nan)
        s.env=dict(isbought=s.pos>0,issold=s.pos<0,hasposition=bool(s.pos),position=s.pos,
                   currentbar=i,time=dt.hour*100+dt.minute,date=(dt.year-1900)*10000+dt.month*100+dt.day,
                   true=True,false=False,buyprice=s.price if s.pos>0 else 0,sellprice=s.price if s.pos<0 else 0)
        step()
    if s.pos:close(dt,c,True)
    if compact:return events
    return dict(**summarize(pnl),trades=events,params=s.params,bars=len(bars),first=str(bars[0][0]),last=str(bars[-1][0]),
                point=point,fee=fee,slip=slip)
