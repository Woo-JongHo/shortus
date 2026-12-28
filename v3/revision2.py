from revision1 import flags as first,norm
import re
def bindings(x):
 # Scope a number to the nearest explicit noun phrase in the same clause.
 out={}
 for m in re.finditer(r'(?<![\d.])(\d+(?:\.\d+)?(?:월 \d+일|만원|건|명|개|원|회|초|분|시간|%|배|시))',x):
  words=re.findall('[가-힣A-Za-z]+',re.split(r'[.,!?]|\d+(?:건|명|개|회|초|원|%)',x[:m.start()])[-1])
  words=[re.sub(r'(?:에게|에서|은|는|이|가|을|를|의|도|에)$','',w) if len(w)>1 else w for w in words]
  words=[w for w in words if w and w not in ['총','약','각','평균','최대','최소','만','수','중','가운데','각각','입장료','한해','일','하루','연간']]
  if not words: continue
  key=''.join(words[-2:]) if words[-1] in ['결과','건수','요청','시간','횟수','비율','인원','성능'] and len(words)>1 else words[-1]
  out.setdefault(key,set()).add(m.group())
 return out
def flags(d):
 a=set(first(d));s=norm(d['source']);t=norm(' '.join(d['sections']))
 a.discard('대상·수치 연결')
 b=bindings(s);c=bindings(t)
 for k in b.keys() & c.keys():
  if c[k]-b[k] and any(n in s and any(re.sub(r'^[\d.]+','',m)[-1:]==n[-1:] for m in b[k]) for n in c[k]-b[k]): a.add('대상·수치 연결')
 if re.search(r'모든[^.?!]*(?:아닙|아니|없|않)',t) and not re.search('모든[^.?!]*(?:성공했|개선됐다)',t):
  a-=set(['일반화 · 검토','한정 표현 점검'])
 if re.search(r'계획|예정|목표|주문|요구|아직|측정 전|가정|전망|시도|미정|가설|추정|제안',s):
  for x in re.split(r'(?<=[.?!])\s+',t):
   if re.search('아니|아닙|목표|주문|없|않|계획|예상|모른|여부|가능|가정|제안|전망|요청|정해지지|[?]',x):continue
   if re.search(r'완료|끝났|이뤘|이루었|반으로 줄|달성|실측|성공|확정|기록했다|배가 됐|배가 되었|검증됐|배포했다|공개했다|도입했다|개선되었|올랐다',x):a.add('계획·가설을 확정으로 변경')
 for ref in re.split(r'(?<=[.?!])\s+',s):
  m=re.search(r'([가-힣]+(?: 달| 주)?)(?:은|는|도|에|에는)\s*(공개하지|유료|무료|미공개|운영하지)',ref)
  if m and m[1] in t:
   x=t.split(m[1],1)[1].split('.')[0]
   if re.search({'유료':'무료','무료':'유료','운영하지':'운영|상담'}.get(m[2],r'\d'),x) and not re.search('없|않|아니',x):a.add('항목별 예외')
 if re.search('작성자|방문자|사용자|고객',s) and re.search('직원은 [^.]+평가',t) and not re.search('직원은 [^.]+평가',s):a.add('발언 주체 변경')
 return sorted(a)
