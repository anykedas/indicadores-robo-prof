import base64
import ipaddress
import json
import os
import re
from types import SimpleNamespace
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException
from db import get,put

ROUTER='https://openrouter.ai/api/v1'
NAMES=('LM Studio','9Router','OpenRouter','OpenAI compatível')


def local_host(host):
    if host in ('localhost','host.docker.internal') or host.endswith('.local'):
        return True
    try:
        ip=ipaddress.ip_address(host)
        return ip.is_loopback or any(ip in ipaddress.ip_network(net) for net in
            ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16','fc00::/7'))
    except ValueError:
        return False


def endpoint(provider, value):
    if provider=='OpenRouter':
        return ROUTER
    if provider not in NAMES:
        raise HTTPException(400,'Provedor desconhecido.')
    value=value.strip().rstrip('/')
    try:
        if '://' not in value:
            host=urlsplit('//'+value).hostname or ''
            value=('http://' if provider=='LM Studio' or local_host(host) else 'https://')+value
        url=urlsplit(value)
        if not url.hostname or url.username or url.password or url.query or url.fragment or url.scheme not in ('http','https'):
            raise ValueError()
        if url.scheme=='http' and provider!='LM Studio' and not local_host(url.hostname):
            raise ValueError()
        host='host.docker.internal' if url.hostname in ('localhost','127.0.0.1','::1') else url.hostname
        port=url.port
        if provider=='9Router' and url.scheme=='http' and port is None:
            port=20128
        authority=f'[{host}]' if ':' in host else host
        value=url._replace(netloc=authority+(f':{port}' if port is not None else '')).geturl()
        return value if url.path else value+'/v1'
    except ValueError:
        raise HTTPException(400,'Informe a URL base do servidor. Para provedores externos use HTTPS.') from None


def profiles():
    return {n:{k:v for k,v in get(n,{}).items() if k in ('base','models','model')} for n in NAMES}


class Compatible:
    def __init__(self,p,aes):
        self.base=p['base']
        self.headers={}
        if p.get('secret'):
            raw=base64.b64decode(p['secret'])
            token=aes.decrypt(raw[:12],raw[12:],self.base.encode()).decode()
            self.headers['Authorization']='Bearer '+token
        self.models=self

    def request(self,path,data=None,timeout=20):
        try:
            r=httpx.request('POST' if data else 'GET',self.base+path,headers=self.headers,json=data,
                            timeout=httpx.Timeout(timeout,connect=8),trust_env=False)
            if r.status_code>=300:
                msg={401:'Chave inválida.',403:'Sem permissão.',402:'Saldo insuficiente.',404:'Confira a URL base e o modelo.',429:'Limite de uso atingido.',400:'Confira modelo, contexto e formato JSON.'}
                raise HTTPException(503 if r.status_code>=500 else 502,f'Provedor HTTP {r.status_code}. '+msg.get(r.status_code,'Confira o servidor.'))
            return r.json()
        except httpx.TimeoutException:
            raise HTTPException(504,'O servidor de IA demorou a responder.') from None
        except (httpx.HTTPError,ValueError,UnicodeError):
            raise HTTPException(502,'Sem conexão válida com a API. Confira endereço, porta e acesso pela rede.') from None

    def generate_content(self,model,contents,config):
        request={'model':model,'messages':[{'role':'system','content':config['system_instruction']},
                 {'role':'user','content':contents}],'stream':False}
        timeout=config['http_options']['timeout']/1000
        result=self.request('/chat/completions',request,timeout)
        try:
            choice=result['choices'][0]
            if choice.get('finish_reason')=='length': raise ValueError()
            text=choice['message']['content']
            text=re.sub(r'<think>.*?</think>','',text,flags=re.S).strip()
            text=re.sub(r'^' + chr(96)*3 + r'(?:json)?\s*|\s*'+chr(96)*3+r'$','',text,flags=re.I)
            obj=json.loads(text)
            if not all(isinstance(obj[k],str) for k in ('message','code')): raise ValueError()
            return SimpleNamespace(text=text,usage_metadata=SimpleNamespace(total_token_count=(result.get('usage') or {}).get('total_tokens',0)))
        except (ValueError,KeyError,IndexError,TypeError,AttributeError):
            raise HTTPException(502,'Modelo sem resposta JSON completa. Confira o modelo e o limite de contexto.') from None


def configure(d,aes):
    provider=d['provider']
    if provider not in NAMES: raise HTTPException(400,'Provedor inválido.')
    p=get(provider,{})
    if d.get('clear'):
        put(provider,{})
        return
    if d.get('model'):
        name=d['model']
        if name not in p.get('models',[]): raise HTTPException(400,'Atualize a lista.')
        Compatible(p,aes).generate_content(name,'Responda somente com {"message":"ok","code":""}',
            {'system_instruction':'Responda somente em JSON, sem explicações.','http_options':{'timeout':120000}})
        put(provider,{**p,'model':name})
        put('active',provider)
        return
    base=endpoint(provider,d.get('base',''))
    if base!=p.get('base'): p={'base':base}
    key=d.get('key','').strip()
    if key:
        nonce=os.urandom(12)
        p['secret']=base64.b64encode(nonce+aes.encrypt(nonce,key.encode(),base.encode())).decode()
        p.pop('model',None)
    if provider=='OpenRouter' and not p.get('secret'):
        raise HTTPException(400,'Informe a chave do OpenRouter.')
    result=Compatible(p,aes).request('/models')
    if not isinstance(result,dict) or not isinstance(result.get('data'),list):
        raise HTTPException(502,'Resposta inválida ao listar modelos. Confira a URL base da API.')
    models=[m['id'] for m in result.get('data',[]) if m.get('id') and
            'embed' not in m['id'].lower() and 'text' in (m.get('architecture') or {}).get('output_modalities',['text'])]
    if not models: raise HTTPException(400,'Nenhum modelo de texto disponível.')
    if p.get('model') not in models: p.pop('model',None)
    put(provider,{**p,'models':sorted(set(models))})
