"""Owner-approved Mac demo. Owner reviews every incoming request."""
import json,threading,secrets,os,subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import web, subscription
busy  = threading.Lock()
LIMIT = 100

def reserve(counter):
    # The gateway holds busy through reservation, approval and inference.
    used = int(counter.read_text()) if counter.exists() else 0
    if not 0 <= used < LIMIT:
        return False
    temp = counter.with_suffix('.tmp')
    temp.write_text(str(used + 1))
    temp.replace(counter)
    return True

def approve(data):
    script="""
on run argv
    set response to display dialog (item 1 of argv) with title "ShortUs · 외부 요청 검토" buttons {"거절", "판정 후 결과 전송"} default button "거절" cancel button "거절" giving up after 35
    if gave up of response then return "no"
    return button returned of response
end run
"""
    msg='구독 사용량을 쓰며 응답은 요청자에게 전송됩니다.\n아래는 외부 입력의 앞부분입니다.\n\n'+str(data['sections'])[0:370]+'\n원문 '+str(len(data['source']))+'자 · '+str(len(data['sections']))+'장면'
    result=subprocess.run(['/usr/bin/osascript','-e',script,msg],capture_output=True,text=True,timeout=40)
    return result.returncode==0 and result.stdout.strip()=='판정 후 결과 전송'

class Gate(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    streaming = False

    def progress(self, stage):
        if self.streaming:
            self.write_event({'stage': stage})

    def write_event(self, event):
        data = json.dumps(event, ensure_ascii=False) + '\n'
        self.wfile.write(data.encode())
        self.wfile.flush()

    def evaluate(self, request):
        self.progress('evaluating')
        response = self.server.infer(request)
        self.progress('validating')
        return response

    def send(self,status,result):
        if self.streaming:
            return self.write_event({'result': result} if status == 200 else result)
        body=json.dumps(result,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path == '/health':
            return self.send(200,{'ready':True})
        return self.send(404,{})

    def do_POST(self):
        if self.path!='/review' or not secrets.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+self.server.key).encode()):
            return self.send(403,{})
        if not busy.acquire(False):return self.send(429,{'error':'다른 평가가 진행 중입니다.'})
        try:
            self.connection.settimeout(10)
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=32000:raise ValueError()
            d=json.loads(self.rfile.read(n))
            src,lines=d['source'],d['sections']
            if not isinstance(src,str) or len(src)>5000 or not isinstance(lines,list) or not 1<=len(lines)<=12 or sum(map(len,lines))>1500:raise ValueError()
            web.check(dict(source=src or '대본 단독',sections=lines))
            if not reserve(self.server.counter):
                return self.send(429,{'error':'누적 체험 한도 100건에 도달했습니다.'})
            if self.headers.get('Accept') == 'application/x-ndjson':
                self.send_response(200)
                self.send_header('Content-Type', 'application/x-ndjson')
                self.send_header('Cache-Control', 'no-store, no-transform')
                self.send_header('Connection', 'close')
                self.end_headers()
                self.streaming = True
                self.progress('approval')
            if not self.server.approve(d):
                return self.send(403,{'error':'운영자 승인 시간이 지났거나 요청이 거절되었습니다.'})
            out=web.evaluate(dict(source=src,sections=lines),self.evaluate)
            self.send(200,out)
        except (OSError,TimeoutError,RuntimeError,subprocess.TimeoutExpired):self.send(503,{'error':'Mac의 Codex 연결을 확인하세요.'})
        except Exception:self.send(422,{'error':'입력 또는 AI 응답이 검증 기준을 충족하지 못했습니다.'})
        finally:busy.release()

def server(key,port=0,*,counter):
    if len(key)<32:raise ValueError('key')
    httpd=ThreadingHTTPServer(('127.0.0.1',port),Gate)
    httpd.counter = counter
    httpd.key     = key
    httpd.infer   = subscription.evaluate
    httpd.approve = approve
    return httpd
if __name__=='__main__':
    port = int(os.environ.get('SHORTUS_PORT', '18763'))
    server(os.environ['BRIDGE_KEY'], port, counter=Path(__file__).with_name('.requests')).serve_forever()
