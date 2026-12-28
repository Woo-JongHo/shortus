#!/usr/bin/env python3
"""Explicit opt-in Chat Completions compatible endpoint, redirects blocked."""
import sys,json,os,urllib.request,urllib.parse
class Stop(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def call(q):
    url=os.environ['SHORTUS_ENDPOINT']
    u=urllib.parse.urlsplit(url)
    if u.username or u.password or u.query or u.fragment or not u.hostname or not (u.scheme=='https' or (u.scheme=='http' and u.hostname in ['localhost','127.0.0.1','::1'])):
        raise ValueError('HTTPS 또는 로컬 주소 필요')
    headers={'Content-Type':'application/json'}
    if os.getenv('SHORTUS_TOKEN'):headers['Authorization']='Bearer '+os.environ['SHORTUS_TOKEN']
    body={'model':os.environ['SHORTUS_MODEL'],'messages':[{'role':'system','content':q['system']},
          {'role':'user','content':json.dumps(q['data'],ensure_ascii=False)}]}
    req=urllib.request.Request(url,data=json.dumps(body).encode(),headers=headers)
    with urllib.request.build_opener(Stop()).open(req,timeout=120) as r:
        return json.loads(r.read(2000000))['choices'][0]['message']['content']
if __name__=='__main__':print(call(json.load(sys.stdin)))
