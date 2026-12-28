"""ShortUs v3. Compute scores from validated observations only."""
import argparse, json, sys, subprocess, math, statistics, re
from pathlib import Path
from prepare import uid
from fidelity import inspect
from judge import no_duplicates

BASE=Path(__file__).resolve().parent
NAMES=['소재','도입','관점','연결','효용']
WEIGHTS=[25,20,20,15,20]
FACT={'S':1,'M':.5,'U':0,'X':0,'N':None}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def loads(s):
    return json.loads(s,object_pairs_hook=no_duplicates,parse_constant=lambda x:require(False,'비정상 수치'))
def load(p):return loads(Path(p).read_text(encoding='utf8'))
def validtext(s,n=1):return type(s)==str and n<=len(s.strip()) and len(s)<=50000
def check(d):
    require(type(d)==dict and validtext(d.get('source'),4),'원문 4자 이상 필요')
    lines=d.get('sections')
    require(type(lines)==list and 1<=len(lines)<=60 and all(validtext(t) and len(t)<=3000 for t in lines),'유효한 장면 1~60개 필요')
    sec=d.get('seconds')
    require(sec is None or type(sec) in (float,int) and 0<sec<=86400,'시간 형식 오류')
def request(d):
    check(d)
    return dict(system=(BASE/'rubric.txt').read_text(encoding='utf8'),data=dict(id=uid(d),source=d['source'],sections=d['sections']))
def integer(n,lo,hi):return type(n)==int and lo<=n<=hi
def rows(a,n):return type(a)==list and len(a)==n
def score(d,a):
    check(d)
    lines=d['sections']; n=len(lines)
    require(type(a)==dict and set(a)=={'id','facts','appeal','counter','gap'} and a['id']==uid(d),'다른 입력·규칙 또는 필드 오류')
    require(rows(a['facts'],n) and rows(a['appeal'],5),'장면 또는 항목 누락')
    def quote(q):return validtext(q,4) and len(q)<=100 and q in d['source']
    facts=[]; vals=[]; codes=[]
    for i,row in enumerate(a['facts'],1):
        require(rows(row,3),'장면 열 오류')
        code,q,why=row
        require(type(code)==str and code in FACT and validtext(why,10),f'{i}번 판정·이유 오류')
        require(quote(q) or (code=='U' and q==''),f'{i}번 인용 불일치')
        if code!='N': vals.append(FACT[code])
        codes.append(code)
        facts.append(dict(scene=i,text=lines[i-1],code=code,source=q,reason=why))
    appeal=[]
    for j,row in enumerate(a['appeal']):
        require(rows(row,3),'매력도 열 오류')
        v,i,why=row
        require(integer(v,0,4) and integer(i,1,n) and validtext(why,10),'점수·근거 형식 오류')
        require(j!=1 or i==1,'도입 근거 오류')
        appeal.append(dict(name=NAMES[j],grade=v,points=WEIGHTS[j]*v/4,weight=WEIGHTS[j],scene=i,text=lines[i-1],reason=why))
    require(len({r['reason'].strip() for r in appeal})==5,'동일 이유 반복')
    require(rows(a['gap'],3),'질문 형식 오류')
    question,scene,support=a['gap']
    require(validtext(question,10) and integer(scene,0,n) and quote(support) and validtext(a['counter'],10),'질문·반론·발췌 오류')
    cap=49 if 'X' in codes else 74 if 'U' in codes else 100
    raw=math.floor(sum(vals)*100/len(vals)+.5) if vals else None
    return dict(id=a['id'],fidelity=min(cap,raw) if vals else None,uncapped=raw,cap=cap,
        appeal=math.floor(sum(x['points'] for x in appeal)+.5),facts=facts,criteria=appeal,
        question=question,answered_by=scene,source_evidence=support,counter=a['counter'])
def rules(d):
    check(d)
    warnings=[r for r in inspect(dict(source=d['source'],sections=d['sections'])) if r['warnings']]
    sec=d.get('seconds')
    return dict(warnings=warnings,duration='미상' if sec is None else ('범위 내' if 30<=sec<=45 else '30~45초 밖'))
def aggregate(d,answers):
    output=dict(id=uid(d),**rules(d),reviews=[],invalid=[])
    for i,a in enumerate(answers):
        try:output['reviews'].append(score(d,a))
        except ValueError as e:output['invalid'].append([i+1,str(e)])
    good=output['reviews']
    notes=[]
    if output['duration']=='30~45초 밖':notes.append('예상 길이 확인')
    if len(good)>1:
        for ix in range(len(d['sections'])):
            labels={r['facts'][ix]['code'] for r in good}
            if len(labels)>1:notes.append(f'{ix+1}번 장면 판정 불일치')
        if len({r['answered_by']==0 for r in good})>1:notes.append('질문 해소 여부 불일치')
    if len(good)<3: notes.append('유효 평가 3회 미만')
    if output['invalid']:notes.append('응답 무효 발생')
    if output['warnings']:notes.append('규칙 경고 대조')
    if any(r['cap']<100 for r in good):notes.append('모순 또는 근거 부족 확인')
    if any(not r['answered_by'] for r in good):notes.append('핵심 질문 미해결 후보')
    for k in ['fidelity','appeal']:
        vs=[r[k] for r in good if r[k]!=None]
        output[k]=dict(median=statistics.median(vs) if vs and len(vs)==len(good) else None,values=vs,
                       spread=max(vs)-min(vs) if vs else None)
        if not vs or len(vs)!=len(good):notes.append(k+' 산출 보류')
        elif max(vs)-min(vs)>15:notes.append(k+' 평가 편차 큼')
    output['notes']=notes
    return output
def run_local(d,path):
    p=subprocess.run([str(Path(path).resolve())],input=json.dumps(request(d),ensure_ascii=False),text=True,
                     capture_output=True,timeout=150,check=True)
    return loads(p.stdout)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('input')
    g=p.add_mutually_exclusive_group()
    g.add_argument('--prompt',action='store_true')
    g.add_argument('--answers',nargs='+')
    g.add_argument('--local')
    g.add_argument('--api',action='store_true')
    g.add_argument('--demo',action='store_true')
    p.add_argument('--repeat',type=int,choices=range(1,6),default=1)
    p.add_argument('--html')
    args=p.parse_args()
    d=load(args.input); req=request(d)
    if args.prompt:
        print(json.dumps(req,ensure_ascii=False));return
    answers=[]
    if args.demo:
        from replay import verify
        for file in ['freeze.sha256','second.sha256','responses.sha256']:verify(file)
        for i in range(9):
            for original,a in zip(load(BASE/f'blind/{i}.json'),load(BASE/f'results/{i}.json')):
                if original['id']==uid(d):answers.append(a)
        require(answers,'보관된 최초 응답 없음')
    if args.answers:answers=[load(f) for f in args.answers]
    if args.local or args.api:
        for _ in range(args.repeat):
            try:
                if args.api:
                    from adapter import call
                    answers.append(loads(call(req)))
                else:answers.append(run_local(d,args.local))
            except (ValueError,KeyError,TypeError,IndexError,subprocess.SubprocessError,OSError) as e:
                print('모델 실행 실패',type(e).__name__,file=sys.stderr);answers.append(None)
    out=aggregate(d,answers)
    out['mode']='saved' if args.demo else 'api' if args.api else 'local' if args.local else 'manual' if args.answers else 'rules'
    if args.html:
        require(Path(args.html).suffix.lower()=='.html' and not Path(args.html).exists(),'새 HTML 경로 필요')
        from render import page
        Path(args.html).write_text(page([(Path(args.input).stem,d,out)]),encoding='utf8')
    print(json.dumps(out,ensure_ascii=False,indent=2))
    if out['invalid']:raise SystemExit(2)
if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as e:sys.exit(str(e))
