from revision2 import flags as prior, norm
from fractions import Fraction
import re
def events(x):
 out={}
 for clause in re.split(r'[,.!]|였고|이고|했고|했으며|됐고|지만|으며',x):
  values=re.findall(r'\d+(?:월 \d+일|건|개|명|회|줄)',clause)
  if len(values)!=1: continue
  for action in re.findall(r'통과|생성|채택|발견|수정|승인|거절|배포|검사|실패|성공|[가-힣]+석 예약',clause):
   out.setdefault(action,set()).add(values[0])
 return out
def flags(d):
 a=set(prior(d));s=norm(d['source']);t=norm(' '.join(d['sections']))
 if re.search('많은 (?:이들|개발자|팀|사람)|대부분의',t) and not re.search('많은|대부분',s):a.add('근거 없는 집단 일반화')
 if re.search('에서만|에 한해|경우에만|일부|한정|제한',s) and re.search('어떤 .+?도|예외 없이|관계없이|전 환경|전면|항상|누구나|보편적',t) and not re.search('아니|없다|아닙|않',t):a.add('적용 범위 확대')
 if re.search('에만|에서만|일부|한정',s) and not re.search('에만|에서만|일부|한정',t):
  for group in re.findall(r'([가-힣A-Za-z0-9]+)(?:에만|에서만)',s):
   if group not in t and re.search('개선|향상|상승|감소|증가|빨라|줄어|줄었|무료',t):a.add('한정 조건 생략 검토')
 b,c=events(s),events(t)
 for k in b.keys()&c.keys():
  if c[k]-b[k]: a.add('수치의 사건 귀속')
 m=re.search(r'(\d+)(분|초|시간)에서\s*(\d+)\2',s)
 if m and len(re.findall(r'\d+',t))==1 and re.search(str(abs(int(m[1])-int(m[3])))+m[2]+r'\s*단축',t) and int(m[1])>int(m[3]):a.discard('대상·수치 연결')
 return sorted(a)
