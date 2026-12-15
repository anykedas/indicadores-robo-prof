import unittest
from unittest.mock import patch
import httpx
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException
import providers
from knowledge import lessons
from examples import classify


class KnowledgeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(classify('begin Plot(Close); end;'),'Indicador')
        self.assertEqual(classify('begin BuyAtMarket; end;'),'Robô')
        self.assertIsNone(classify('begin Plot(Close);'))

    def test_only_confirmed_corrections(self):
        versions=[dict(status='Com erros',code='begin Bad(); end;',profitLog='Função desconhecida'),
                  dict(status='Revisado',code='begin Plot(Close); end;',fixOf=0)]
        projects=[dict(id='demo',kind='Indicador',title='Teste',versions=versions)]
        self.assertEqual([r['state'] for r in lessons(projects)],['Erro observado'])
        versions[1]['status']='Compilado no Profit'
        result=lessons(projects)
        self.assertEqual(result[1]['state'],'Correção confirmada')
        self.assertIn('Função desconhecida',result[1]['body'])
        versions[0]['forgotten']=True
        self.assertEqual(lessons(projects)[0]['state'],'Compilado')
        versions[1]['forgotten']=True
        self.assertEqual(lessons(projects),[])

    def test_connections(self):
        db={}
        aes=AESGCM.generate_key(256)
        cipher=AESGCM(aes)
        def reply(method,url,headers,**options):
            if url.startswith(providers.ROUTER):
                self.assertEqual(headers['Authorization'],'Bearer fake-token')
            else:
                self.assertNotIn('Authorization',headers)
            if url.endswith('/models'):
                return httpx.Response(200,json={'data':[{'id':'qwen-test'},{'id':'embedding'}]})
            self.assertTrue(url.endswith('/chat/completions'))
            return httpx.Response(200,json={'choices':[{'message':{'content':'<think>ignore</think>{"message":"ok","code":""}'}}]})
        with patch.object(providers,'get',side_effect=db.get),patch.object(providers,'put',side_effect=db.__setitem__),patch.object(httpx,'request',side_effect=reply):
            for name,key in [('OpenRouter','fake-token'),('LM Studio',''),('OpenAI compatível','')]:
                providers.configure(dict(provider=name,base='https://example.org',key=key),cipher)
                self.assertEqual(db[name]['models'],['qwen-test'])
                self.assertNotIn('fake-token',str(db))
                providers.configure(dict(provider=name,model='qwen-test'),cipher)
                self.assertEqual(db['active'],name)
            with self.assertRaises(HTTPException):
                providers.configure(dict(provider='LM Studio',model='other'),cipher)
            self.assertEqual(db['active'],'OpenAI compatível')
            self.assertEqual(providers.endpoint('LM Studio','192.168.1.50:1234'),'http://192.168.1.50:1234/v1')
