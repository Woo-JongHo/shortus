import json, random, hashlib
from pathlib import Path
def read(p):return json.loads(Path(p).read_text(encoding="utf8"))
def write(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding="utf8")
RUBRIC=Path(__file__).with_name("rubric.txt").read_text(encoding="utf8")
def uid(d):
 return hashlib.sha256((RUBRIC+json.dumps([d['source'],d['sections']],ensure_ascii=False)).encode()).hexdigest()[:16]
if __name__=='__main__':
 raw=read('fixtures/raw.json')
 src=read('fixtures/sources.json')
 edits=read('fixtures/edits.json')
 variants={'E1':(4,'팀은 약속이 나온 부분만 원래 녹음과 함께 보여줬습니다.','팀은 녹음을 표시하지 않고 회의 전체를 다시 요약했습니다.'),
 'F2':(4,'번역부터 수정까지 평균적으로 작은 모델은 18초, 큰 모델은 11초가 걸렸죠.','번역과 수정의 평균은 작은 모델 11초, 큰 모델 18초였어요.'),
 'G1':(4,'팀은 원래 사진의 제품을 그대로 새 배경 위에 포갰대요.','결국 지시를 더 길게 쓴 것만으로 제품 글자를 지켰대요.')}
 for k,row in zip(edits,raw):
  idx,s,_=edits[k]
  for suffix,change in [('O',None),('W',(idx,s))]+([(z,(variants[k][0],text)) for z,text in zip('PX',variants[k][1:])] if k in variants else []):
   lines=row[3].copy()
   if change:lines[change[0]-1]=change[1]
   write('cases/'+k+suffix+'.json',dict(source=src[k[0]],sections=lines,project=row[1],kind=suffix))
 for k in ['A1','L2']:write('cases/'+k+'.json',read('fixtures/'+k+'.json'))
 schedule=[['E1O','F2W','G1P','A1'],['E1W','F2X','G2O','L2'],['E2O','F2P','G1X','A1'],['E2W','F1O','G1W','L2'],['E1P','F1W','G1O','A1'],['E1X','F2O','G2W','L2']]
 for i,keys in enumerate(schedule):
  random.Random(i).shuffle(keys)
  tasks=[]
  for k in keys:
   d=read('cases/'+k+'.json')
   tasks.append(dict(id=uid(d),source=d['source'],sections=d['sections']))
  write(f'blind/{i}.json',tasks)
