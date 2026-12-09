import unittest,io
from analytics import load,calculate
class Test(unittest.TestCase):
    def test_totals(self):
        d=load(io.StringIO('Report date (Fecha),Creator content type,Views\nSemana 46,shorts,2\nSemana 46,videoOnDemand,8\n'))
        p=dict(group='tipo',tipo='Todos',order='desc',limit=100,metric='porcentaje')
        self.assertEqual(calculate(d,p).porcentaje.tolist(),[80,20])
        p['group']='total'; self.assertEqual(calculate(d,p).views.iloc[0],10)
if __name__=='__main__': unittest.main()
