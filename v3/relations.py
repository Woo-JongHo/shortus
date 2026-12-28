"""Risk candidates for relational changes. No automatic semantic acceptance."""
import re
from fractions import Fraction

TENSE=r'예정|계획|추정|잠정|가능성|전망|예측|목표|예상|검토 중|추진 중'
CAUSE=r'덕분|때문|탓에|원인|영향으로|결과로|효과로|이끌었|초래|불러왔'
HEDGE=r'알 수 없|단정|확실하지|확인되지|불분명|모르|어렵|수도 있|가능성|추정|아직'
WINDOW=r'전년|작년|지난해|전월|지난달|전주|지난주|전일|어제|직전 분기|전 분기|전날'
def change_base(text):
    aliases={'작년':'전년','지난해':'전년','지난달':'전월','지난주':'전주','어제':'전일','전날':'전일','직전 분기':'전 분기'}
    return {aliases.get(x,x) for x in re.findall(WINDOW,text)}

def dates(text):
    return {(m[1],m[2]):m[3] for m in re.finditer(
        r'(\d{1,2})월\s*(\d{1,2})일(?:에|부터|까지|은|이|로)?\s*(시작|종료|마감|끝|개시)',text)}

def percentage_equivalent(src,s):
    """Only exact, same-direction two-point conversions; never infer from approximate rates."""
    m=re.search(r'(?<![\d.,-])(\d{1,4}(?:\.\d{1,4})?)%에서\s*(\d{1,4}(?:\.\d{1,4})?)%',src)
    q=re.search(r'(?<![\d.,-])(\d{1,4}(?:\.\d{1,4})?)%(포인트|p|P)\s*(늘|올|증가|상승|줄|감소|하락|내렸)',s)
    if not m or not q or src.count('%')!=2 or s.count('%')!=1 or re.search('않|아니|미만|최대|약 ',s): return None
    direction=1 if q[3] in ('늘','올','증가','상승') else -1
    if Fraction(m[2])-Fraction(m[1])==direction*Fraction(q[1]): return q[1]+'%'

def links(src,s):
    if re.search(CAUSE,s) and not re.search(CAUSE,src) and not re.search(HEDGE,s):
        yield '인과관계 추가 후보',re.search(CAUSE,s)[0]
    if re.search(r'이후|뒤에|앞서|앞두고|이전',src) and re.search('반드시|보장',s):
        yield '보장 표현 추가 후보',s
    if change_base(src) and change_base(s)-change_base(src):
        yield '비교 기준 변경',str(sorted(change_base(s)-change_base(src)))
    days=set(re.findall('[월화수목금토일]요일|주말|평일',src))
    if days and '매일' in s and '매일' not in src:
        yield '요일 범위 확대 후보',', '.join(sorted(days))
    if re.search(r'누적|지금까지|총합',src) and re.search(r'신규|오늘만|하루 만|당일만',s):
        yield '집계 기간 변경 후보',s
    if re.search('미확인|확인하지 못|입증하지 못|확인되지 않|불확실',src) and re.search('없다고|없다는|없다|입증했다|확인했다',s):
        yield '미확인을 확정으로 바꾼 후보',s
    for a,b in [('추첨|무작위|랜덤','선착순|접수순'),('무료','유료'),('목표|예상|계획','달성|기록했다|돌파했다'),
                ('대여|임대','소유|매각'),('권장|선택','의무|필수'),('승인 신청|신청 중','승인됐다|승인받았다')]:
        if re.search(a,src) and not re.search(b,src) and re.search(b,s):
            yield '상태·방식 변경 후보',re.search(a,src)[0]+' → '+re.search(b,s)[0]
    for token in re.findall(r'([가-힣]{2,})(?:은|는|이|가|을|를)\s*(?:제외|불가|금지)',src):
        if token in s and not re.search('제외|불가|빼|뺀|안 되|않|금지|못',s):
            yield '제외 조건 누락 후보',token
    for item,val in re.findall(r'([가-힣]{2,}(?:비|료|금|액))(?:은|는|이|가)\s*(무료|유료|\d+원)',src):
        for other in re.findall(re.escape(item)+r'(?:은|는|이|가)\s*(무료|유료|\d+원)',s):
            if val!=other: yield '비용과 대상 재연결 후보',item+' '+val+' → '+other
    for (month,day),op in dates(src).items():
        key=month+'월 '+day+'일'
        if key not in s: continue
        opposite='종료|마감|끝' if op in ('시작','개시') else '시작|개시'
        if re.search(r'(?:'+op+r').{0,6}'+key,s): continue
        if re.search(r'(?:'+opposite+r')(?:은|는|이|가)?\s*'+key,s) or re.search(key+r'(?:에|이|은)?\s*(?:'+opposite+r')',s):
            yield '날짜와 사건 변경 후보',key+' '+op
    group=re.findall(r'([A-Za-z0-9가-힣]+팀)(?:은|는|이|가)\s*(\d{1,8})(건|명|개)',src)
    if len(group)==2 and group[0][0]!=group[1][0] and group[0][2]==group[1][2]:
        m=re.search(r'(?:두 팀|양 팀|총합|합계)[^\d]{0,15}(\d{1,8})(건|명|개)',s)
        if m and m[2]==group[0][2] and int(m[1])!=sum(int(x[1]) for x in group):
            yield '합계 재확인',m[0]
