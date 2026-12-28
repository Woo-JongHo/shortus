"""Independent surface checks. No probabilities are inferred from rule counts."""
import re
from collections import Counter
from context_checks import candidates, equivalent
from relations import TENSE, links, percentage_equivalent

NUMBER = re.compile(r'\d+(?:[,.]\d+)*(?:\s*(?:%p|%|배|만 원|만원|억원|명|권|개|건|원|월|일|시|분|회|번))?')
CUES = re.compile(r'매일|금요일|분관|본관|평균|주말|평일|전국|일부|전부|모두|확정|미정|제외|한해|한정|단정|덕분|때문|아니|않|늘|줄|감소|증가|무료|유료|최대|최소|이상|이하|미만|초과|오전|오후|밤|방문자|대출|운영 종료')
SPLIT = re.compile(r'(?<=[.!?])\s+|\n+')
VERSION = '1.2'
def tokens(s):
    return [re.sub(r'\s+|,','',x.group()) for x in NUMBER.finditer(s)]

def validate_quotes(claims, checks):
    def enough(text):
        return len(re.sub(r'[\W_]', '', text)) >= 2
    for i,q,e,v,reason in claims:
        if not enough(q) or (v in ('지지','모순') and not enough(e)):
            raise ValueError('인용이 너무 짧아 검증 불가')
        if v=='비사실' and tokens(q):
            raise ValueError('숫자를 포함한 비사실은 미확인으로 재검토')
    for e,i,q,v,reason in checks:
        if not enough(e) or (i and not enough(q)):
            raise ValueError('역방향 인용이 너무 짧아 검증 불가')

def gaps(text, quotes):
    # 한 인용이 반복된 모든 위치를 대표하지 못하도록 첫 위치만 사용한다.
    mask=list(text)
    for quote in quotes:
        pos=text.find(quote)
        if pos>=0:
            mask[pos:pos+len(quote)]=[' ']*len(quote)
    rest=''.join(mask)
    return tokens(rest)+CUES.findall(rest)

def assess(src, scenes, out, review):
    rules=out['규칙']['근거']
    alerts=[]
    def flag(group,i,reason,detail):
        row=dict(유형=group,위치=i,사유=reason,근거=detail)
        if row not in alerts: alerts.append(row)
    if not review:
        flag('미확인',0,'의미 검토 없음','규칙으로 확인한 수치만 해석 가능')
    claims=review['claims'] if review else []
    checks=review['checks'] if review else []
    for r in rules:
        i,v=r['장면'],r['결과']
        if v=='불일치':
            flag('불일치',i,r['검사'],r['표현'])
        if v in ('검토','장면 내 생략','미확인'):
            if review and r['검사']=='별도 의미 검토': continue
            flag('검토',i,r['검사']+' · '+v,r['표현'])
    for i,text in enumerate(scenes,1):
        local=[x for x in claims if x[0]==i]
        for reason,detail in links(src,text):
            flag('검토',i,reason,detail)
        pp=percentage_equivalent(src,text)
        for reason,detail in candidates(src,text):
            flag('검토',i,reason,detail)
        for t in sorted(set(tokens(text))-set(tokens(src))-equivalent(src,text)-{pp}):
            # 표기 변환은 가능한 정상 사례다. 산술로 설명된 배수는 제외한다.
            if t.endswith('배') and any(r['검사']=='수치' and r['결과']=='일치'
                    and r['장면']==i and t in tokens(r['표현']) for r in rules): continue
            flag('검토',i,'원문에 같은 표기가 없는 수치',t)
        if not pp and re.search(r'[%％]\s*(?:[pP]|포인트)|퍼센트포인트',text):
            flag('검토',i,'퍼센트와 퍼센트포인트 구분',text)
        for pattern,label in [
            (r'([가-힣A-Za-z0-9]+)에서만','적용 조건'),
            (r'(최대|최소|이상|이하|미만|초과)','수치 한정'),
            (r'(예정|계획|추정|잠정|가능성)','확실성')]:
            for m in re.finditer(pattern,src):
                region=next((s for s in SPLIT.split(src) if m[0] in s),'')
                shared=set(tokens(region)) & set(tokens(text))
                if label=='확실성' and re.search(TENSE,text): continue
                if shared and m[0] not in ' '.join(scenes):
                    flag('검토',i,label+' 생략 후보',m[0]+' · '+', '.join(sorted(shared)))
        for a,b in [('무료','유료'),('증가','감소'),('허용','금지'),('확정','미정'),('포함','제외'),('오전','오후')]:
            if (a in src and b not in src and b in text) or (b in src and a not in src and a in text):
                flag('검토',i,'대조 표현',a+' / '+b)
        if not review: continue
        covered=[x[1] for x in local]
        for sentence in filter(str.strip,SPLIT.split(text)):
            if not any(q in sentence or sentence in q for q in covered):
                flag('미확인',i,'인용되지 않은 문장',sentence)
        for t in sorted(set(gaps(text,covered))):
            flag('미확인',i,'주장 인용 밖의 숫자·조건',t)
        for _,q,e,v,why in local:
            if v in ('모순','근거부족','미확인'):
                flag('미확인' if v=='미확인' else '의미 위험',i,v,q+' · '+why)
            if v=='지지' and tokens(q) and not tokens(e):
                flag('검토',i,'수치 근거를 인용에서 찾지 못함',q)
        if all(x[3]=='지지' for x in local) and any(
            r['장면']==i and r['결과']=='검토' and r['검사'] in ('인과','향후 계획','요일','장소','비교월','운영시각','증감 방향')
            for r in rules):
            flag('충돌',i,'조건 검토와 일괄 지지',text)
        if i in out.get('교차검토',[]):
            flag('충돌',i,'수치 불일치와 의미 지지',text)
    if review:
        for j,s in enumerate(filter(str.strip,SPLIT.split(src)),1):
            for t in sorted(set(gaps(s,[x[0] for x in checks if x[0] in s]))):
                flag('미확인','원문 '+str(j),'원문 검토 밖의 숫자·조건',t)
        for e,i,q,v,why in checks:
            if v in ('왜곡','미확인'):
                flag('미확인' if v=='미확인' else '의미 위험',i,'원문 '+v,e+' · '+why)
            if v=='왜곡' and all(x[3]=='지지' for x in claims if x[0]==i):
                flag('충돌',i,'역방향 왜곡과 정방향 지지',e)
        for e in set(x[2] for x in claims if x[3]=='지지'):
            if any(x[0]==e and x[3]=='허용생략' and not x[1] for x in checks):
                flag('충돌',0,'동일 근거를 지지와 미언급으로 처리',e)
        # 정규화 후 동일한 주장은 집계 신뢰도에서 제외한다.
        keys=Counter(re.sub(r'\W+','',x[1]) for x in claims if x[3]!='비사실')
        for k,n in keys.items():
            if n>1: flag('검토',0,'중복 주장으로 분모 증가 가능',k)
    groups=Counter(x['유형'] for x in alerts)
    status=next((s for s in ['충돌','불일치','의미 위험','미확인','검토'] if groups[s]),'관측한 범위에서 이상 미탐지')
    return dict(버전=VERSION,우선확인=status,신뢰확률=None,독립검증='없음',경고건수=dict(groups),근거=alerts)
