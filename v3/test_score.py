import unittest,copy,os,tempfile
from unittest.mock import patch
from replay import *
from adapter import call
class Tests(unittest.TestCase):
 def setUp(self):
    self.d=load(BASE/'cases/E1O.json')
    self.a=next(a for a in load(BASE/'results/0.json') if a['id']==uid(self.d))
 def test_batch(self):
    for f in ['freeze','second','responses']:verify(f+'.sha256')
    for ix in [range(6),range(6,9)]:
        g=gather(ix)
        self.assertEqual(sum(len(o['reviews']) for _,o in g.values()),len(ix)*4)
 def test_inputs(self):
    for x in [None,{},dict(source='abcd',sections=['']),dict(source='abcd',sections='test'),dict(self.d,seconds=True)]:
        with self.assertRaises(ValueError):check(x)
 def test_duplicates(self):
    with self.assertRaises(ValueError):loads('{"x":0,"x":1}')
 def test_fields(self):
    for k in self.a:
        x=copy.deepcopy(self.a);del x[k]
        with self.assertRaises(ValueError):score(self.d,x)
 def test_invalid(self):
    for k,i,j,v in [('facts',0,1,'없는 인용문입니다'),('appeal',0,0,True),('appeal',0,0,5),('appeal',1,1,2),('facts',1,0,'?'),('appeal',0,1,0),('facts',0,2,'짧음')]:
        x=copy.deepcopy(self.a);x[k][i][j]=v
        with self.assertRaises(ValueError):score(self.d,x)
 def test_changed(self):
    with self.assertRaises(ValueError):score(dict(self.d,source=self.d['source']+' 수정'),self.a)
 def test_no_model(self):
    self.assertIsNone(aggregate(self.d,[])['appeal']['median'])
 def test_failure(self):
    x=aggregate(self.d,[None,self.a]);self.assertEqual(len(x['invalid']),1)
 def test_cap(self):
    for s,expected in [('X',49),('U',74),('M',90),('S',100)]:
        self.a['facts'][0][0]=s
        self.assertEqual(score(self.d,self.a)['fidelity'],expected)
 def test_nonclaim(self):
    for row in self.a['facts']:row[0]='N'
    self.assertIsNone(score(self.d,self.a)['fidelity'])
 def test_range(self):
    for n in range(5):
        for row in self.a['appeal']:row[0]=n
        self.assertEqual(score(self.d,self.a)['appeal'],25*n)
 def test_repeat(self):
    x=copy.deepcopy(self.a);x['facts'][0][0]='X'
    o=aggregate(self.d,[self.a,self.a,x]);self.assertEqual(o['fidelity']['spread'],51)
    self.assertIn('모순 또는 근거 부족 확인',o['notes'])
 def test_warning(self):
    rows=[s.split('\t') for s in (BASE/'regression.tsv').read_text().splitlines()]
    self.assertEqual([sum(bool(rules(dict(source=r[0],sections=[r[j]]))['warnings']) for r in rows) for j in [1,2]],[1,19])
 def test_api(self):
    with patch.dict(os.environ,SHORTUS_MODEL='fake',SHORTUS_ENDPOINT='http://localhost:9000/v1/chat/completions'),patch('urllib.request.build_opener') as b:
        b.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps({'choices':[{'message':{'content':json.dumps(self.a)}}]}).encode()
        self.assertEqual(score(self.d,loads(call(request(self.d))))['fidelity'],100)
        os.environ['SHORTUS_ENDPOINT']='http://remote.invalid/'
        with self.assertRaises(ValueError):call(request(self.d))
 def test_escaping(self):
    from render import page
    h=page([('<script>',self.d,aggregate(self.d,[self.a]))])
    self.assertNotIn('<script>',h)
 def test_gap(self):
    self.a['gap'][1]=99
    with self.assertRaises(ValueError):score(self.d,self.a)
if __name__=='__main__':unittest.main()
