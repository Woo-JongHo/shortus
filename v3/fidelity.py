"""Candidate warnings, never approval. Compare count tuples by denominator."""
from revision4 import flags as core,norm
from fractions import Fraction
import re
def tuples(t):
 return {k:(int(n),int(z)) for k,n,z in re.findall(r'(첫|둘째|셋째|지난|이번|다음)\s*주[^.]{0,28}?요청\s*(\d+)건에서\s*결함\s*(\d+)건',t)}
def inspect(d):
 s=norm(d['source']); pairs=tuples(s)
 rows=[]
 for i,text in enumerate(d['sections'],1):
  t=norm(text); a=set(core(dict(source=s,sections=[t]))); proof=[]
  if re.search('검증|검토|점검|확인',s) and re.search(r'(검증|검토|점검|확인)(?:은|이|가|을)?\s*(?:없이|필요 없|불필요|생략해도|필요하지 않)',t) and re.search(r'해야|야 한다|필요하다|야만|통과',s):
   a.add('검증 의무·취지 반전')
  if re.search('예시|가상|가정|비유',s) and re.search('직접|실제로|실증|경험했다|현장에서|실제 사례|증명했',t) and not re.search('없|아닙|아니|않',t):a.add('가정과 실제 사례 구분')
  if re.search('목표|요구|지시|주문',s) and re.search('달성했|입증했|기록했|성공했|실제로.{0,30}(?:늘|줄|높|빨라|향상|단축)',t) and not re.search('아니|아닙|없|않|가정|거짓|여부|는지|[?]',t):a.add('목표·전망과 실적 구분')
  for k,v in tuples(t).items():
   if k in pairs:
    proof.append([k+' 주의 요청·결함',pairs[k],v])
    if pairs[k]!=v:a.add('시점별 분모·분자 불일치')
  if '첫' in pairs and '둘째' in pairs:
   (n,x),(m,y)=pairs['첫'],pairs['둘째']
   if n and m and x:
    delta=Fraction(y-x,x)*100
    if re.search('건수|결함 수',t) and re.search(r'\d+%',t):
     match=re.search(r'(\d+(?:\.\d+)?)%\s*(늘|증가|줄|감소)',t)
     if match:
      z=Fraction(match[1])*(1 if match[2] in ('늘','증가') else -1)
      proof.append(['총 결함 변화율',str(delta),str(z)])
      if z!=delta:a.add('총건수 변화율')
      else:a.discard('상대 변화율 불일치')
    rates=re.search(r'요청\s*(\d+)건당[^.]{0,20}?(\d+)건에서\s*(\d+)건',t)
    if rates:
     unit,p,q=map(int,rates.groups()); expected=(Fraction(unit*x,n),Fraction(unit*y,m))
     proof.append(['요청당 발견 수',list(map(str,expected)),[p,q]])
     if expected!=(p,q):a.add('표준화 지표 불일치')
    if re.search(r'요청.{0,8}당',t) and re.search('모두 늘|함께 늘|동시에 증가|발견 건수는 늘|발견 건수가 늘',t) and not rates and y*n<x*m:a.add('분모 보정 후 방향 반전 검토')
  if re.search('인과|알 수 없|단정할 수 없',s) and re.search('원인은 알 수 없|단정할 수 없|덕분인지는 알 수 없',t):
   a.discard('인과관계 추가 후보'); a.discard('인과 추론')
  if '측정 자료 없는 결과' in a and t in s:a.remove('측정 자료 없는 결과')
  rows.append(dict(scene=i,text=text,warnings=sorted(a),proof=proof))
 return rows
def flags(d):return sorted({w for x in inspect(d) for w in x['warnings']})
