from revision3 import flags as prior,norm
import re
from fractions import Fraction
def entities(s):
 out={}
 for m in re.finditer(r'(기존|새|구형|신형|이전|신규|경량|대형|기본|개선|첫|두 번째|[a-zA-Z])\s*(모델|도구|버전|팀|시스템|엔진|서버|봇|그룹|주|실험)(?:의|에서|은|는|이|가)?[^.\d,]{0,15}(\d+(?:\.\d+)?(?:%|건|회|명|개|초|원|배))',s):
  out.setdefault(m[1]+m[2],set()).add(m[3])
 return out
def flags(d):
 a=set(prior(d));s=norm(d['source']);t=norm(' '.join(d['sections']))
 b,c=entities(s),entities(t)
 for k in b.keys()&c.keys():
  if c[k]-b[k]: a.add('모델·집단별 수치 귀속')
  elif len(re.findall(r'\d+',t))==1:a.discard('대상·수치 연결')
 if re.search('한 (?:팀|개발자|기술자|사람|업체|기업)|일부|소수|하나의',s) and re.search('전원|다들|모든|대부분|누구나|모두|전체',t) and not re.search('아니|없|않|아닙',t):a.add('사례 일반화')
 if re.search('측정하지|기록하지|측정 전|미측정|자료가 없|미확인|공개하지',s) and re.search('줄었다|늘었다|감소했다|증가했다|높아졌다|개선됐다|확인됐다|향상됐다|빨라졌다',t) and not re.search('아니|아닙|없|않|가설',t):a.add('측정 자료 없는 결과')
 for x,u,y in re.findall(r'(\d+(?:\.\d+)?)(초|분|시간|건|명|원|개|회|줄)에서\s*(\d+(?:\.\d+)?)\2',s):
  if Fraction(x)==0:continue
  for z,v in re.findall(r'(\d+(?:\.\d+)?)%\s*(줄|늘|증가|감소|올랐|하락)',t):
   delta=Fraction(y)-Fraction(x)
   if abs(delta)*100/Fraction(x)!=Fraction(z) or (delta>0)!=(v in ['늘','증가','올랐']):a.add('상대 변화율 불일치')
   elif len(re.findall(r'\d+',t))==1:a.discard('원문에 같은 표기가 없는 수치')
 return sorted(a)
