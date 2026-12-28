import unittest,json,web
from unittest.mock import patch
class WebTest(unittest.TestCase):
    def fake(self,q):
        return json.dumps(dict(id=q['data']['id'],appeal=[[3,1,'근거 문장에 대한 구체적인 설명 '+str(i)] for i in range(5)],question='첫 장면의 질문은 어떤 것인가?',answered_by=0,counter='반대 관점에서 해석할 여지가 있다.'))
    def test_alone(self):
        with patch.object(web.subscription,'evaluate',self.fake):
            r=web.evaluate(dict(source='',sections=['대본만 넣었습니다.']))
            self.assertNotIn('fidelity',r)
            self.assertEqual(r['appeal'],75)
    def test_source(self):
        from replay import load,BASE,uid
        d=load(BASE/'cases/F2X.json')
        a=next(a for f in (BASE/'results').glob('*.json') for a in load(f) if a['id']==uid(d))
        with patch.object(web.subscription,'evaluate',return_value=json.dumps(a)):
            self.assertEqual(web.evaluate(d)['fidelity'],49)
    def test_invalid(self):
        with patch.object(web.subscription,'evaluate',return_value='{}'):
            with self.assertRaises(ValueError):web.evaluate(dict(source='',sections=['테스트']))
