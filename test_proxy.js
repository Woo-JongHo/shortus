const handler = require('./site/api/review.js'), assert=require('node:assert/strict')
const req={method:'POST',headers:{host:'example.org',origin:'https://example.org','content-type':'application/json'},body:{source:'',sections:['test']}}
const res={setHeader(){},status(n){this.code=n;return this},json(x){this.value=x}}
async function test(){
const page = require('./site/api/page')
const session = require('./site/api/_private/session')
const pass = require('node:crypto').randomBytes(8).toString('hex')
process.env.SITE_PASSWORD = pass
process.env.SITE_SESSION_SECRET = require('node:crypto').randomBytes(32).toString('hex')
const headers = {}
res.setHeader = (key,value)=>{headers[key]=value}
res.end = value=>{res.value=value}
await handler(req,res);assert.equal(res.code,401)
page({...req,method:'GET'},res);assert.match(res.value,/입장하기/);assert.doesNotMatch(res.value,/const LOCAL/)
page({...req,body:{password:'wrong'}},res);assert.equal(res.code,401)
page({...req,body:{password:pass}},res);assert.equal(res.code,303)
assert.match(headers['Set-Cookie'],/HttpOnly; Secure; SameSite=Strict/)
req.headers.cookie=headers['Set-Cookie'].split(';')[0]
assert.ok(session.valid(req))
assert.equal(session.valid({headers:{cookie:req.headers.cookie+'a'}}),false)
page({...req,method:'GET'},res);assert.match(res.value,/const LOCAL/)
process.env.BRIDGE_KEY='x'.repeat(40)
process.env.BRIDGE_URL='https://demo.trycloudflare.com'
global.fetch=async(url,opt)=>{assert.equal(url,process.env.BRIDGE_URL+'/review');assert.equal(opt.headers.Authorization,'Bearer '+process.env.BRIDGE_KEY);return {ok:true,json:async()=>({appeal:80})}}
await handler(req,res);assert.equal(res.code,200);assert.equal(res.value.appeal,80)
await handler({...req,method:'GET'},res);assert.equal(res.code,403)
await handler({...req,body:{source:'',sections:[]}},res);assert.equal(res.code,400)
delete process.env.BRIDGE_KEY;await handler(req,res);assert.equal(res.code,503)
console.log('proxy checks passed')
}
test().catch(e=>{console.error(e);process.exit(1)})
