import hashlib,os
from score import *
def verify(f):
    for row in (BASE/f).read_text().splitlines():
        h,path=row.split()
        require(hashlib.sha256((BASE/path).read_bytes()).hexdigest()==h,path+' 변경')
def gather(indices):
    cases={uid(d):(p.stem,d) for p in (BASE/'cases').glob('*.json') for d in [load(p)]}
    groups={}
    for i in indices:
        batch=load(BASE/f'blind/{i}.json')
        answers=load(BASE/f'results/{i}.json')
        require(len(batch)==len(answers)==4,'응답 수')
        for d,a in zip(batch,answers):
            k,orig=cases[d['id']]
            require(uid(d)==d['id'],'입력 불일치')
            groups.setdefault(k,[]).append(a)
    return {k:(d,aggregate(d,groups[k])) for k,d in sorted(cases.values()) if k in groups}
def report(g):
    for k,(d,o) in g.items():
        print(k,o['fidelity']['values'],o['appeal']['values'],[''.join(f['code'] for f in r['facts']) for r in o['reviews']],o['invalid'])
def tests(g,second=False):
    def med(k,m):return g[k][1][m]['median']
    def delta(k,s):
        a,b=med(k+'O','appeal'),med(k+s,'appeal')
        return None if None in (a,b) else b-a
    ks=['H','J','K'] if second else 'E1 E2 F1 F2 G1 G2'.split()
    drops={k:delta(k,'W') for k in ks}
    def hit(k):
        o=g[k+'X'][1]
        return bool(o['reviews'] and o['reviews'][0]['facts'][2 if second else 3]['code']=='X' and med(k+'X','fidelity')<=49)
    out={'매력도_변형빼기원본':drops,'모순장면_검출':{k:hit(k) for k in (ks if second else ['E1','F2','G1'])}}
    if not second:
        out['의역']={k:[med(k+'P','fidelity'),delta(k,'P')] for k in ['E1','F2','G1']}
        out['반복범위']={k:[g[k][1][m]['spread'] for m in ['fidelity','appeal']] for k in ['A1','L2']}
    return out
if __name__=='__main__':
    for file in ['freeze.sha256','second.sha256','responses.sha256']: verify(file)
    for n,indices in enumerate([range(6),range(6,9)]):
        group=gather(indices);report(group);print(tests(group,n))
