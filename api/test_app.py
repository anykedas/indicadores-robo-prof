import unittest
from unittest.mock import patch,MagicMock
from types import SimpleNamespace
import main
from report import report
from checks import validate

class Tests(unittest.TestCase):
    def test_review_timeout_keeps_complete_code(self):
        fake=MagicMock()
        code='begin UnlistedFunction(1); end;'
        first=SimpleNamespace(text=main.json.dumps(dict(message='ok',code=code)),usage_metadata=None)
        fake.models.generate_content.side_effect=[first,TimeoutError()]
        with patch.object(main,'get',return_value=0),patch.object(main,'put'):
            result=main.generate(fake,'test','prompt',{'kind':'Indicador'},{},[])
        self.assertEqual(result['code'],code)
        self.assertIn('interrompida',result['message'])
        self.assertTrue(result['errors'])

    def test_retry_unavailable(self):
        fake=MagicMock()
        err=Exception()
        err.code=503
        fake.models.generate_content.side_effect=[err,SimpleNamespace(text='{"message":"ok","code":""}',usage_metadata=None)]
        with patch.object(main,'get',return_value=0),patch.object(main,'put'),patch.object(main.time,'sleep'):
            result=main.generate(fake,'test','prompt',{'kind':'Indicador'},{},[])
        self.assertEqual(result['message'],'ok')
        self.assertEqual(fake.models.generate_content.call_count,2)

    def test_api_failures(self):
        for code,msg in [(400,'chave'),(403,'negado'),(429,'Cota'),(503,'conexão')]:
            error=Exception('secret')
            error.code=code
            with self.assertRaises(main.HTTPException) as ctx:
                main.remote(MagicMock(side_effect=error))
            self.assertIn(msg,ctx.exception.detail)
            self.assertNotIn('secret',ctx.exception.detail)

    def test_truncated_response(self):
        fake=MagicMock()
        fake.__enter__.return_value=fake
        fake.models.generate_content.return_value=SimpleNamespace(text='{',usage_metadata=SimpleNamespace(total_token_count=4))
        with patch.object(main,'client',return_value=fake),patch.object(main,'get',side_effect=lambda k,*a:'test' if k=='model' else 'Gemini' if k=='active' else 0),patch.object(main.knowledge,'retrieve',return_value=[]),patch.object(main,'put'),patch.object(main,'search',return_value=[]),patch.object(main,'refs',return_value={'plot':'Plot'}):
            with self.assertRaises(main.HTTPException) as ctx:
                main.chat(dict(kind='Robô',prompt='teste',code=''))
            self.assertEqual(ctx.exception.status_code,502)

    def test_validate(self):
        self.assertTrue(validate('begin BuyAtMarket; end;', 'Indicador',{}))
        self.assertTrue(validate('begin x := Fake(1); end;', 'Robô',{}))
        self.assertTrue(validate('begin Media(1); end;', 'Robô',{'media':'Função Media(A: Integer; B: Serie)'}))
        self.assertFalse(validate('var x : Float; begin x := 1; end;', 'Robô',{}))

    def test_report(self):
        r=report('Abertura;Res. Operação\n01/01/2025 09:10;10,00\n01/01/2025 09:11;-5,00'.encode())
        self.assertEqual(r['stats']['Resultado (R$)'],5)
        self.assertEqual(r['stats']['Drawdown (R$)'],5)
        self.assertEqual(r['stats']['Payoff'],2)
        with self.assertRaises(ValueError): report(b'wrong')

    def test_model_selection(self):
        fake=MagicMock()
        fake.__enter__.return_value=fake
        def available():
            self.assertTrue(fake.__enter__.called)
            self.assertFalse(fake.__exit__.called)
            yield from [SimpleNamespace(name='models/test',supported_actions=['generateContent']),SimpleNamespace(name='models/embed',supported_actions=['embedContent'])]
        fake.models.list.side_effect=available
        db={}
        with patch.object(main,'client',return_value=fake),patch.object(main,'put',side_effect=db.__setitem__),patch.object(main,'get',side_effect=db.get),patch.object(main,'status'):
            main.config({'key':'test-secret'})
            fake.__exit__.assert_called_once()
            self.assertNotIn('test-secret',db['key'])
            self.assertEqual(db['models'],['test'])
            main.config({'model':'test'})
            self.assertEqual(db['model'],'test')
            main.config({'clear':True})
            self.assertIsNone(db['key'])

    def test_review(self):
        fake=MagicMock()
        fake.__enter__.return_value=fake
        def response(code):
            return SimpleNamespace(text=main.json.dumps(dict(message='ok',code=code)),usage_metadata=SimpleNamespace(total_token_count=2))
        fake.models.generate_content.side_effect=[response('begin'),response('begin Plot(Close); end;')]
        with patch.object(main,'client',return_value=fake),patch.object(main,'get',side_effect=lambda k,*a:'test' if k=='model' else 'Gemini' if k=='active' else 0),patch.object(main.knowledge,'retrieve',return_value=[]),patch.object(main,'put'),patch.object(main,'search',return_value=[]),patch.object(main,'refs',return_value={'plot':'Plot'}):
            result=main.chat(dict(kind='Indicador',prompt='teste',code=''))
            self.assertEqual(result['errors'],[])
            self.assertEqual(result['code'],'begin Plot(Close); end;')
            self.assertEqual(fake.models.generate_content.call_count,2)
