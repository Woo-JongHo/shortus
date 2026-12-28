"""Run two synthetic requests before deploying or against the production domain."""
import json,sys,urllib.request,re
import gateway,web
def run(url=''):
    if url and not re.fullmatch(r'https://[a-zA-Z0-9-]+\.vercel\.app',url):
        raise ValueError('https://프로젝트명.vercel.app 형식으로 입력하세요.')
    if url:
        import getpass, urllib.parse as parse, http.cookiejar as cookies
        if url != 'https://shortus-judge-woo.vercel.app':
            raise ValueError('연결된 프로덕션 도메인을 확인하세요.')
        jar    = cookies.CookieJar()
        client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        body   = parse.urlencode({'password':getpass.getpass('사이트 비밀번호 입력 ')})
        login  = urllib.request.Request(url+'/api/page',data=body.encode(),headers={'Origin':url})
        with client.open(login,timeout=20):
            if not len(jar):
                raise ValueError('로그인 실패')
    lines=['AI가 테스트를 통과했는데 왜 배포를 멈췄을까요?', '로그인만 확인하고 결제는 검사하지 않았습니다.', '팀은 기능별 테스트가 모두 통과해야 배포하도록 바꿨습니다.']
    for src in ['', '개발팀은 AI가 로그인만 확인하고 결제는 검사하지 않아 배포를 멈췄다. 팀은 기능별 테스트가 모두 통과해야 배포하도록 바꿨다.']:
        print('점검 중', '원문 대조' if src else '대본 단독',flush=True)
        data=dict(source=src,sections=lines)
        if url:
            req=urllib.request.Request(url+'/api/review',data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Origin':url})
            with client.open(req,timeout=195) as r:out=json.load(r)
        else:out=web.evaluate(data,gateway.subscription.evaluate)
        if len(out['criteria'])!=5 or (bool(src)!=(out.get('fidelity') is not None)):
            raise ValueError('응답 구조를 확인하세요.')
        print('형식 통과',out.get('fidelity'),out['appeal'])
if __name__=='__main__':run(sys.argv[1].rstrip('/') if len(sys.argv)>1 else '')
