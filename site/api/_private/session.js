const { createHmac, timingSafeEqual, randomBytes } = require('node:crypto')
const name = '__Host-shortus'
const ttl = 12 * 3600
const ready = () => Boolean(process.env.SITE_PASSWORD && process.env.SITE_SESSION_SECRET?.length >= 32)
const digest = value => createHmac('sha256',process.env.SITE_SESSION_SECRET).update(value).digest()
function matches(value) {
  return ready() && typeof value === 'string' && timingSafeEqual(digest(value),digest(process.env.SITE_PASSWORD))
}
function signature(payload) {
  return digest(JSON.stringify(['session',payload,process.env.SITE_PASSWORD])).toString('hex')
}
function issue() {
  const payload = (Date.now()+ttl*1000)+'.'+randomBytes(16).toString('hex')
  return name+'='+payload+'.'+signature(payload)+'; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age='+ttl
}
function valid(req) {
  if (!ready()) return false
  const cookie = (req.headers.cookie || '').split(/;\s*/).find(c=>c.startsWith(name+'='))
  const token = cookie?.slice(name.length+1)
  if (!token || !/^\d{13}\.[a-f0-9]{32}\.[a-f0-9]{64}$/.test(token)) return false
  const [expires,nonce,mac] = token.split('.')
  return Number(expires)>Date.now() && timingSafeEqual(Buffer.from(mac),Buffer.from(signature(expires+'.'+nonce)))
}
module.exports = {ready,matches,issue,valid}
