import re
from fractions import Fraction
from bench import baseline
def norm(x):
 x=re.sub(r'(오전|오후)\s*(\d+)시',lambda m:str(int(m[2])%12+12*(m[1]=='오후'))+'시',x)
 return re.sub(r'(?<=\d),(?=\d{3})','',x).replace('백 배','100배')
def flags(d):
 s=norm(d['source']); t=norm(' '.join(d['sections']))
 a=set(baseline(d))
 search=re.search
 if '한정 표현 점검' in a and not search('누구나|항상|모두|전체|내내|모든|전부',t):
  limits=re.findall(r'([가-힣0-9]+)만(?=\s|[이은을에])',s)
  if limits and all(x in t for x in limits): a.discard('한정 표현 점검')
 for c in re.split(r'(?<!\d)[.!?]|[.!?](?!\d)',t):
  if not c.strip(): continue
  neg=search(r'없|아니|아닙|않|모른|가정|미정|아직|불분명|어렵|거짓|인지|는지|졌다고요|계획|목표|전망|예상|가능|제안|주문',c)
  if not neg:
   if search('목표|주문|예상|전망|계획|아직|미측정|측정 전|가설|추정',s) and search('달성|실제로|빨라졌|향상됐|개선됐|단축됐|입증|마쳤|성공했|확정|증명|배로 뛰|늘었다|늘었습|감소했다|높아졌다|줄였다',c):a.add('목표·전망과 실적 구분')
   if search('단정|알 수 없|인과|확인되지|비교군',s) and search('덕분|때문|원인|입증|효과가 있',c):a.add('인과 추론')
   if search('의무는 아니|선택|권장|필요는 없',s) and search('반드시|필수|의무|해야 한다',c):a.add('권고를 의무로 변경')
   if search('만 |만[이은]|최대|최소|일부|한해|한정|가상',s) and search('내내|항상|누구나|무조건|전부|모든|모두|어디서나',c):a.add('적용 범위 확대')
   if search('보증하지|보장하지',s) and search('보증|보장',c):a.add('보장 여부')
   if search('많은 (?:이들|사람|개발자|팀)|대부분의',c) and not search('많은|대부분',s):a.add('근거 없는 집단 일반화')
  for subject in re.findall(r'(\w{2,})(?:는|은|이|가) ',c):
   ref=next((r for r in s.split('. ') if r.startswith(subject) or subject+'는 ' in r or subject+'은 ' in r or subject+' 입장' in r),None)
   if not ref:continue
   if search('운영하지|유료|공개하지|측정하지',ref) and not neg and search(r'상담|무료|\d+%',c):a.add('대상별 예외·미공개')
   for num in re.findall(r'\d+(?:월 \d+일|만원|원|시|명)',c):
    if num in s and num not in ref and search(r'\d+'+re.sub('^[0-9]+','',num)[-1],ref):a.add('대상·수치 연결')
  for metric in ['오류율','성공률','실패율','지연 시간','정확도','비용','처리량','탐지율','결함률','재현율']:
   for first,second in [('줄|낮|감소|하락','늘|높|상승|증가|올랐'),('늘|높|상승|증가|올랐','줄|낮|감소|하락')]:
    if not neg and search(metric+r'[^.,]{0,8}('+first+')',s) and search(metric+r'[^.,]{0,8}('+second+')',c):a.add('지표 방향 반전')
 for x,u,y in re.findall(r'(\d+(?:\.\d+)?)(초|분|시간|%|건|명|원)에서\s*(\d+(?:\.\d+)?)\2',s):
  diff=abs(Fraction(x)-Fraction(y))
  for z,unit in re.findall(r'(\d+(?:\.\d+)?)(%포인트|%p|초|분|시간|%|건|명|원)\s*(?:가량 |만큼 )?(?:단축|줄|늘|증가|감소|올랐|하락)',t):
   if '에서' in t: continue
   if unit.startswith(u):
    exp=diff*100/Fraction(x) if unit=='%' and Fraction(x) else diff
    if exp!=Fraction(z):a.add('차이와 변화율 검산')
    else:a.discard('원문에 같은 표기가 없는 수치')
 return sorted(a)
