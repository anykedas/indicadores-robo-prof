import unittest
from http.server import BaseHTTPRequestHandler,HTTPServer
from threading import Thread
from unittest.mock import patch

from fastapi import HTTPException
import providers


class RouterTests(unittest.TestCase):
    def test_addresses(self):
        self.assertEqual(providers.endpoint('9Router','192.168.1.52'),'http://192.168.1.52:20128/v1')
        self.assertEqual(providers.endpoint('9Router','localhost:8001/v1/'),'http://host.docker.internal:8001/v1')
        self.assertEqual(providers.endpoint('OpenAI compatível','192.168.1.52:20128'),'http://192.168.1.52:20128/v1')
        with self.assertRaises(HTTPException):
            providers.endpoint('9Router','http://example.org')

    def test_local_router(self):
        calls=[]
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                calls.append((self.path,self.headers.get('Authorization')))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"data":[{"id":"local/test"}]}')

            def do_POST(self):
                calls.append((self.path,self.headers.get('Authorization')))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(providers.json.dumps({'choices':[{'message':{'content':'{"message":"ok","code":""}'}}]}).encode())

        store={}
        with HTTPServer(('127.0.0.2',0),Handler) as server, patch.object(providers,'get',store.get), patch.object(providers,'put',store.__setitem__):
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                settings=dict(provider='9Router',base=f'127.0.0.2:{server.server_port}')
                providers.configure(settings,None)
                self.assertEqual(store['9Router']['models'],['local/test'])
                providers.configure(dict(settings,model='local/test'),None)
                self.assertEqual(store['active'],'9Router')
                self.assertEqual(calls,[('/v1/models',None),('/v1/chat/completions',None)])
            finally:
                server.shutdown()
