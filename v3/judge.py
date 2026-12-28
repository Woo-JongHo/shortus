"""ShortUs 원문 충실도 검사. Python 3.10+ / 표준 라이브러리."""
import argparse, hashlib, json, os, re
from pathlib import Path
from fractions import Fraction as D
from audit import assess, validate_quotes

def dump(x):
    return json.dumps(x, ensure_ascii=False, indent=2, sort_keys=True)

def no_duplicates(pairs):
    obj={}
    for k,v in pairs:
        if k in obj: raise ValueError('중복 JSON 키')
        obj[k]=v
    return obj

def read(p):
    return json.loads(Path(p).read_text(encoding='utf8'),object_pairs_hook=no_duplicates)

def score(ok, n):
    return dict(일치=ok, 분모=n, 점수=round(ok*100/n,1) if n else None)

def validate(d):
    if not isinstance(d,dict) or not isinstance(d.get('sections'),list) or not d['sections']:
        raise ValueError('sections 배열 필요')
    if not all(isinstance(x,str) and x.strip() for x in d['sections']):
        raise ValueError('빈 장면 또는 문자열 오류')
    if not isinstance(d.get('source',''),str):
        raise ValueError('source 문자열 필요')

metric = re.compile(r'방문자|대출\s*권수|매출액?|판매량|가입자|이용객|주문량')
pair = re.compile(r'(\d+(?:\.\d+)?)\s*(만원|억원|명|권|원|개|건)에서\s*(?:\d+월\s*)?(\d+(?:\.\d+)?)\s*(만원|억원|명|권|원|개|건)(?:으로|로)?\s*(?:기존의\s*)?(\d+(?:\.\d+)?)\s*(%|배)')
def stats(sentence):
    sentence=re.sub(r'(?<![\d,.])\d{1,3}(?:,\d{3})+(?![\d,])',lambda m:m[0].replace(',',''),sentence)
    hits=list(metric.finditer(sentence))
    for i,h in enumerate(hits):
        part=sentence[h.end():hits[i+1].start() if i+1<len(hits) else None]
        p=pair.search(part)
        if not p or (p.start() and part[p.start()-1] in ',.-'): continue
        a,u,b,v,r,t=p.groups()
        if max(map(len,(a,b,r)))>24: continue
        a,b,r=map(D,(a,b,r))
        tail=part[p.end():]
        sign=re.match(r'\s*(늘|증가|상승|줄|감소|하락)',tail)
        direction=(1 if sign[1] in ('늘','증가','상승') else -1) if sign else None
        if re.match(r'\s*(?:[pP]|포인트|이상|이하|미만|초과)',tail): ok=None
        elif t=='배' and not re.match(r'\s*(?:가|로|입니다|[.])',tail): ok=None
        elif re.search(r'미만|초과|최대|최소|이상|이하',part): ok=None
        elif not a or u!=v or re.search('않|아니|아닌',tail) or (t=='배' and direction):
            ok=None
        elif t=='배': ok=a*r==b
        elif re.search('약|대략|가량|정도|추정|반올림|안팎',part): ok=None
        elif not r and a==b: ok=None
        elif not direction: ok=None
        else: ok=(b-a)*100==direction*a*r
        yield h[0].replace(' ',''),(a,u,b,v),ok,p.span(),part[p.start():p.end()]

def slots(s):
    fields={'비교월':r'\d+월','요일':r'[월화수목금토일]요일|매일|평일|주말',
            '집계':r'하루 평균|누적|합계|월평균','장소':r'본관|분관|전 지점',
            '운영시각':r'(?:오후|오전|밤|저녁)\s*\d+시','횟수':r'(?:[한두세네]|\d+)\s*번'}
    return {k:re.findall(p,s) for k,p in fields.items() if re.search(p,s)}

def rules(src, scenes):
    sentences=[s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+',src) if s.strip()]
    ref={}
    for s in sentences:
        for k,val,ok,_,_ in stats(s):
            ref.setdefault(k,[]).append((val,s,ok))
    rows=[]
    def add(i,kind,status,q,e=''):
        rows.append(dict(장면=i,검사=kind,결과=status,표현=q,원문=e))
    checked=set()
    conditions=[s for s in sentences if re.search('한해|한 곳|다만|같은 기간|중에는|않|경우|에서만|제외|한정|단,|하지만|반면',s)]
    for k,items in ref.items():
        if len(items)>1:
            add(0,'원문 정렬','미확인',k,' / '.join(x[1] for x in items))
        for _,s,valid in items:
            if valid is not True:
                add(0,'원문 산식','미확인',k,s)
    for i,scene in enumerate(scenes,1):
        for s in re.split(r'(?<=[.!?])\s+',scene):
            start=len(rows)
            if re.search(r'(두|세|네|다섯|몇)\s*배',s):
                add(i,'한글 배수','미확인',s)
            for m in metric.finditer(s):
                k=m[0].replace(' ','')
                if len(ref.get(k,[]))!=1: continue
                sub=metric.split(s[m.end():])[0]
                sign=re.search(r'늘|증가|상승|줄|감소|하락',sub)
                if sign and not pair.search(sub):
                    (a,_,b,_),e,_=ref[k][0]
                    if (sign[0] in ('늘','증가','상승'))!=(b>a) or re.search('않|아니',sub):
                        add(i,'증감 방향','검토',s,e)
            found=list(stats(s))
            for k,val,ok,_,q in found:
                add(i,'산술','미확인' if ok is None else '일치' if ok else '불일치',k+' '+q)
                if len(ref.get(k,[]))!=1:
                    add(i,'수치','미확인',s)
                    continue
                expected,e,valid=ref[k][0]
                checked.add(k)
                add(i,'수치','미확인' if valid is not True or ok is None else
                    '일치' if expected==val and ok else '불일치',s,e)
                rows[-1]['지표']=k
                compare_slots(i,s,e,add,['비교월','요일','집계','장소'])
            if '시' in s and re.search(r'\d+시',s):
                candidates=[x for x in sentences if '운영 종료' in x]
                if len(candidates)==1:
                    compare_slots(i,s,candidates[0],add,['운영시각','요일','비교월','횟수'])
            if len(re.findall(r'\d+(?:\.\d+)?\s*(?:%|배)',s))>len(found):
                add(i,'미추출 비율','미확인',s)
            for name,anchor,cue,hedge in [
                ('인과','원인','원인|덕분|때문','단정하기 어렵|단정할 수 없|확실하지 않'),
                ('향후 계획','내년','내년|확정','결정되지 않|미정|확정되지 않')]:
                candidates=[x for x in sentences if anchor in x and re.search(hedge,x)]
                if len(candidates)==1 and re.search(cue,s):
                    add(i,name,'유보 표현 있음' if re.search(hedge,s) else '검토',s,candidates[0])
            if re.search('모든|모두|전부|무조건|전체|항상|누구나',s):
                add(i,'일반화','검토',s)
            if len(rows)==start:
                add(i,'별도 의미 검토','미확인',s)
    def aggregate(kind):
        # 같은 지표의 동일한 판정은 한 번만 센다.
        unique={((r['원문'],r.get('지표')) if kind=='수치' else r['표현'],r['결과']) for r in rows
                if r['검사']==kind and r['결과'] in ('일치','불일치')}
        return score(sum(v=='일치' for _,v in unique),len(unique))
    return dict(산술=aggregate('산술'),수치대조=aggregate('수치'),
                지표언급범위=score(len(checked),len(ref)),미대조지표=sorted(set(ref)-checked),
                원문조건후보=conditions,근거=rows)

def compare_slots(i,s,e,add,keys):
    left,right=slots(s),slots(e)
    for k in keys:
        if k not in right: continue
        status='일치' if left.get(k)==right[k] else '장면 내 생략' if k not in left else '검토'
        add(i,k,status,s,e)

def identity(src,scenes):
    return hashlib.sha256(dump([src,scenes]).encode()).hexdigest()

def judge(d):
    validate(d)
    src,ss=d.get('source',''),d['sections']
    if not src.strip(): return {'상태':'원문 없음 · 미확인','점수':None}
    out=dict(입력ID=identity(src,ss),규칙=rules(src,ss),의미검토='미실행 · 미확인',장면=ss)
    out["신뢰도점검"]=assess(src,ss,out,None)
    return out
