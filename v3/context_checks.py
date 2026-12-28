"""Conservative surface candidates. Rules never assert a semantic verdict."""
import re
from fractions import Fraction

UNITS={'km':('길이',1000),'m':('길이',1),'kg':('질량',1000),'g':('질량',1),
       'L':('부피',1000),'mL':('부피',1)}
def measures(s):
    found={}
    for m in re.finditer(r'(?<![\d.,-])(\d{1,18}(?:\.\d{1,8})?)\s*(km|kg|mL|m|g|L)(?![a-zA-Z])',s):
        dim,factor=UNITS[m[2]]
        found[m[1]]=dim,Fraction(m[1])*factor
    for m in re.finditer(r'(?<!\d)(오전|오후|밤|저녁)?\s*(\d{1,2})시',s):
        h=int(m[2])
        if m[1] and 1<=h<=12:
            h=h%12+(0 if m[1]=='오전' else 12)
        elif m[1] or h<13 or h>23:
            continue
        found[m[2]+'시']='시각',h
    return found

def equivalent(src,scene):
    known=set(measures(src).values())
    return {t for t,val in measures(scene).items() if val in known}

def candidates(src,s):
    for pattern,label in [
        (r'(?:^|(?<=[.!?])\s+)([가-힣]{2,12})(?:은|는|이|가)[^.!?]{0,65}(?:말했|밝혔|설명했|주장했|전했|평했)','발언 주체'),
        (r'(응답자|참가자|이용자|방문자|국민|가구|회원|직원|시민)\s*\d+\s*(?:명|가구)','표본'),
        (r'(\d+(?:팀|조|반|호점|지점))(?:은|는|이|가)\s*(\d+(?:명|개|건|원))','그룹과 값')]:
        a=set(re.findall(pattern,src))
        b=set(re.findall(pattern,s))
        if a and b-a: yield label+' 변경 후보',str(sorted(b-a))
    for before,after in [('미개봉','개봉'),('회원','비회원'),('미성년자','성인'),('국내','해외'),
                          ('주중','주말'),('평일','주말'),('온라인','오프라인'),('서울','전국')]:
        if before in src and after in s.replace(before,'') and after not in src.replace(before,''):
            yield '적용 대상 변경 후보',before+' → '+after
    for predicate in ('가능','허용','인정','제공','지급','지원','포함','운영','판매'):
        if predicate in src and predicate in s:
            neg=predicate+r'(?:하|되)?지\s*(?:않|못)|'+predicate+r'(?:할|될)\s*수\s*없'
            if bool(re.search(neg,src))!=bool(re.search(neg,s)):
                yield '부정 범위 변경 후보',predicate
    for token in re.findall(r'([가-힣]{2,10})(?:에서만|에만|에게만|만)(?=\s|$)',src):
        if token in ('다','하지','그러지','있지','없지','하지만'): continue
        if token in s and not re.search(re.escape(token)+r'(?:에서만|에만|에게만|만|에 한해|에 한하여)',s):
            yield '한정 표현 점검',token
