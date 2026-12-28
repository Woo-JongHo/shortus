const session = require("./_private/session")
module.exports = async function handler(req,res){
 res.setHeader('Cache-Control','private, no-store')
 const fail=(code,error)=>res.status(code).json({error})
 if(!session.valid(req))return fail(401,"접속 시간이 만료되었습니다. 새로고침 후 비밀번호를 입력하세요.")
 if(req.method!=='POST'||req.headers['content-type']!=='application/json'||req.headers.origin!=='https://'+req.headers.host)return fail(403,'요청 출처를 확인하세요.')
 const {BRIDGE_URL:url,BRIDGE_KEY:key}=process.env
 if(!/^https:\/\/[a-z0-9-]+\.trycloudflare\.com$/.test(url)||!key||key.length<32)return fail(503,'실시간 평가 연결 대기 중입니다.')
 const {source,sections}=req.body||{}
 if(typeof source!=='string'||source.length>5000||!Array.isArray(sections)||!sections.length||sections.length>12||!sections.every(x=>typeof x==='string'&&x.trim())||sections.join('').length>1500)return fail(400,'원문 5,000자, 대본 1,500자, 12장면 이내로 입력하세요.')
 try{
 const stream=req.headers.accept==='application/x-ndjson'
 const response=await fetch(url+'/review',{method:'POST',headers:{Accept:stream?'application/x-ndjson':'application/json',Authorization:'Bearer '+key,'Content-Type':'application/json'},redirect:'error',body:JSON.stringify({source,sections}),signal:AbortSignal.timeout(180000)})
 if(stream && response.ok && response.headers.get('content-type')?.startsWith('application/x-ndjson')){
   res.setHeader('Content-Type','application/x-ndjson')
   res.setHeader('Cache-Control','no-store, no-transform')
   for await(const chunk of response.body) res.write(chunk)
   return res.end()
 }
 const result=await response.json()
 if(!response.ok)return fail(response.status,result.error||'평가 서버가 응답하지 않습니다.')
 return res.status(200).json(result)
 }catch{if(res.headersSent)return res.end();return fail(503,'실시간 평가를 이용할 수 없습니다. 저장된 예시는 계속 볼 수 있습니다.')}
}
