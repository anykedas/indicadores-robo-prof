import unittest
from datetime import datetime,timedelta

from optimizer import parameters,render,optimize,stats,monte_carlo
from simulator import simulate

CODE="""// N(99);
input N(3); Qtd(1);
begin
 if IsBought then ClosePosition
 else if Close > Media(N, Close) then BuyAtMarket(Qtd);
end;"""


class OptimizerTests(unittest.TestCase):
    def setUp(self):
        self.bars=[(datetime(2024,1,1)+timedelta(days=i),i,i,i,i) for i in range(60)]
        self.config=dict(grid={'N':['2','3'],'Qtd':['1']},minimum=3,folds=3)

    def test_chronology_and_flat_start(self):
        result=optimize(CODE,self.bars,1,0,0,self.config)
        self.assertEqual(result['steps'][0]['start'],'2024-01-31')
        self.assertEqual(result['steps'][0]['test']['n'],5)
        self.assertEqual(result['test']['n'],15)
        self.assertEqual(result['steps'][-1]['end'],'2024-02-29')
        self.assertIn('// N(99);',result['code'])
        altered=self.bars[:30]+[(dt,-o,-o,-o,-o) for dt,o,*_ in self.bars[30:]]
        other=optimize(CODE,altered,1,0,0,self.config)
        self.assertEqual(other['steps'][0]['params'],result['steps'][0]['params'])
        self.assertEqual(other['steps'][0]['train'],result['steps'][0]['train'])

    def test_limits(self):
        for vals in [['3'],['1); BuyAtMarket;','2'],list(map(str,range(65)))]:
            self.config['grid']['N']=vals
            with self.assertRaises(ValueError):
                optimize(CODE,self.bars,1,0,0,self.config)

    def test_metrics(self):
        self.assertEqual(stats([-5,10,-8,-4,1])['dd'],12)
        self.assertEqual(monte_carlo([-2,-2]),dict(loss=100,p5=-4,p95=4))
        self.assertIsNone(monte_carlo([]))

    def test_windows(self):
        src='begin if (Highest(High, 3) > Lowest(Low,3)) and not HasPosition then BuyAtMarket; end;'
        new=render(src,parameters(src),{'Janela 3':'5'})
        self.assertEqual(new.count('5'),2)
        self.assertEqual(simulate(new,self.bars,1,0,0)['trades'][0]['entry'],5)

    def test_literals(self):
        src='begin {Close > 80} if Close > 10 then BuyAtMarket; end;'
        fields=parameters(src)
        self.assertEqual(len(fields),1)
        updated=render(src,fields,{next(iter(fields)):'12'})
        self.assertEqual(updated,src.replace('10','12'))
        fields=parameters('begin if Close > BollingerBands(2.5,20,3)|0| then BuyAtMarket; end;')
        self.assertEqual(set(fields),{'Desvio 2.5','Janela 20','Modo 3'})

    def test_bands(self):
        for mode in range(4):
            src=f'input D(0.5); begin if not HasPosition and (High >= BollingerBands(D,3,{mode})|0|) then BuyAtMarket; end;'
            self.assertEqual(simulate(src,self.bars,1,0,0)['trades'][0]['entry'],3)
