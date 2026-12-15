import unittest
from datetime import datetime,timedelta
from market import csv_rows,normalize
from simulator import simulate
from checks import validate

CROSS="""input PeriodoRapida(9); PeriodoLenta(21); Qtd(1);
var mediaRapida : Float; mediaLenta : Float;
begin
 if (CurrentBar > PeriodoLenta) then
 begin
 mediaRapida := Media(PeriodoRapida, Close);
 mediaLenta := Media(PeriodoLenta, Close);
 if (not IsBought) and (mediaRapida > mediaLenta) and (mediaRapida[1] <= mediaLenta[1]) then
 begin BuyAtMarket(Qtd); end;
 if IsBought and (mediaRapida < mediaLenta) and (mediaRapida[1] >= mediaLenta[1]) then
 begin SellToCoverAtMarket(Qtd); end;
 end;
end;"""


class SimulationTests(unittest.TestCase):
    def bars(self,prices):
        return [(datetime(2025,1,1,9)+timedelta(minutes=5*i),p,p,p,p) for i,p in enumerate(prices)]

    def test_next_open_and_fees(self):
        result=simulate('begin if CurrentBar = 0 then BuyAtMarket(2); if IsBought then ClosePosition; end;',
                        self.bars([50,100,120,80]),.2,1,2)
        self.assertEqual(result['trades'][0]['entry'],100)
        self.assertEqual(result['trades'][0]['exit'],120)
        self.assertEqual(result['trades'][0]['net'],4.4)

    def test_short_and_liquidation(self):
        result=simulate('begin if not HasPosition then SellShortAtMarket; end;',self.bars([10,9,7]),10,0,0)
        self.assertTrue(result['trades'][0]['forced'])
        self.assertEqual(result['trades'][0]['net'],20)

    def test_no_phantom_cross(self):
        result=simulate(CROSS,self.bars(range(1,90)),.2,0,0)
        self.assertEqual(result['trades'],[])
        self.assertTrue(simulate(CROSS,self.bars([10]*30+[20]*20+[5]*20),.2,0,0)['trades'])

    def test_unsupported_orders(self):
        with self.assertRaises(ValueError):
            simulate('begin if false then SellToCoverStop(1,2); BuyAtMarket; end;',self.bars([1,2]),1,0,0)

    def test_csv(self):
        rows=normalize(csv_rows(b'Data;Hora;Abertura;Maxima;Minima;Fechamento\n10/10/2025;09:10;100;100;99;99,5\n10/10/2025;09:00;100;101;100;101'))
        self.assertEqual(rows[-1][-1],99.5)
        with self.assertRaises(ValueError): normalize([rows[0],(rows[0][0],2,3,1,2)])

    def test_plot_alias(self):
        self.assertFalse(validate('begin Plot2(Close); end;', 'Indicador',{'plot':'Plot'}))
