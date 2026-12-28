const session = require('./_private/session')
const {readFileSync} = require('node:fs')
const failures = new Map()
function login(message='') {
  return `<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>대본 검토실 입장 — ShortUs</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f5ef;color:#1b302d;font:16px/1.6 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",sans-serif}
main{width:min(400px,100% - 44px);margin:clamp(65px,18vh,190px) auto}
header{font: bold 22px Georgia;letter-spacing:-1px;border-bottom:1px solid #bac5be;padding-bottom:18px}
h1{font-size:36px;letter-spacing:-.05em;margin:36px 0 8px}p{color:#516760;margin:0 0 28px}
label{font-weight:600;font-size:14px}input,button{width:100%;border-radius:7px;padding:14px;font:inherit}
input{border:1px solid #bac5be;margin:7px 0 14px;outline-color:#206a54}button{background:#183e35;color:white;border:0;cursor:pointer;font-weight:600}button:hover{background:#28604f}[role=alert]{color:#a13121;font-size:14px;margin:0 0 12px}
</style><main><header>ShortUs / Review</header><h1>대본 검토실</h1><p>공유받은 비밀번호를 입력해 주세요.</p>
<form method="post" action="/api/page"><label for="password">비밀번호</label>
<input type="password" name="password" id="password" autocomplete="current-password" required maxlength="128">
${message?'<div role="alert">'+message+'</div>':''}<button>입장하기</button></form></main></html>`
}
module.exports = function page(req,res) {
  res.setHeader('Cache-Control','private, no-store')
  res.setHeader('Content-Type','text/html; charset=utf-8')
  res.setHeader('X-Robots-Tag','noindex, nofollow')
  if (!session.ready()) return res.status(503).end('접속 설정을 확인해 주세요.')
  if (req.method==='GET' || req.method==='HEAD') {
    if (!session.valid(req)) return res.status(200).end(login())
    if (req.query?.download==='code') {
      res.setHeader('Content-Type','application/zip')
      res.setHeader('Content-Disposition','attachment; filename="ShortUs-v3.zip"')
      return res.status(200).end(readFileSync(__dirname+'/_private/ShortUs-v3.zip'))
    }
    return res.status(200).end(readFileSync(__dirname+'/_private/page.html','utf8'))
  }
  if (req.method!=='POST' || req.headers.origin!=='https://'+req.headers.host) return res.status(403).end()
  const ip = String(req.headers['x-vercel-forwarded-for'] || req.socket?.remoteAddress || 'unknown')
  const now = Date.now()
  for (const [key,value] of failures) if (value.until<=now) failures.delete(key)
  const attempts = failures.get(ip) || {count:0,until:now+60000}
  if (attempts.count>=5) {
    res.setHeader('Retry-After',String(Math.ceil((attempts.until-now)/1000)))
    return res.status(429).end(login('잠시 후 다시 시도해 주세요.'))
  }
  const password = typeof req.body==='string'?new URLSearchParams(req.body).get('password'):req.body?.password
  if (!session.matches(password)) {
    attempts.count++
    failures.set(ip,attempts)
    return res.status(401).end(login('비밀번호가 맞지 않습니다.'))
  }
  failures.delete(ip)
  res.setHeader('Set-Cookie',session.issue())
  res.setHeader('Location','/')
  return res.status(303).end()
}
