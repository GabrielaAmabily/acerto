import unittest
from app import app, calculate

class AcertoTests(unittest.TestCase):
    def setUp(self):
        self.payload={'nome':'Teste Silva','lancamentos':[{'data':'2026-10-20','quantidade':'30','preco':'15'},{'data':'2026-10-21','quantidade':'20','preco':'18'},{'data':'2026-10-21','quantidade':'10','preco':'15'}]}
    def test_four_modes(self):
        values={(False,False):'R$ 960,00',(True,False):'R$ 480,00',(False,True):'R$ 864,00',(True,True):'R$ 432,00'}
        for (m,d),expect in values.items():
            with self.subTest(meeiro=m,descontar=d):
                self.assertEqual(calculate({**self.payload,'meeiro':m,'descontar':d})['final'],expect)
    def test_unit_discount(self):
        for meeiro, expected in [(False,'R$ 1,60'),(True,'R$ 0,80')]:
            with self.subTest(meeiro=meeiro):
                result=calculate({**self.payload,'meeiro':meeiro,'descontar':True})
                self.assertEqual(result['preco_caixa'], expected)
    def test_pdf(self):
        with app.test_client() as client:
            r=client.post('/api/relatorio',json={**self.payload,'meeiro':True,'descontar':True})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.data[:4],b'%PDF')
    def test_validation(self):
        bad={**self.payload,'lancamentos':[{'data':'2026-10-20','quantidade':-1,'preco':'10'}]}
        with app.test_client() as client:
            self.assertEqual(client.post('/api/relatorio',json=bad).status_code,400)
if __name__=='__main__':unittest.main()
