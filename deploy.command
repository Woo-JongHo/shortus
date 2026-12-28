#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
for cmd in python3 codex cloudflared vercel; do
 command -v "$cmd" >/dev/null || { echo "설치 필요: $cmd (DEPLOY.md 참조)"; exit 1; }
done
python3 -c 'import sys;assert sys.version_info >= (3,10)'
if ! codex login status 2>&1 | grep -qi 'logged in using chatgpt'; then codex login; fi
if [ "${SHORTUS_PREFLIGHT:-0}" = 1 ]; then
python3 smoke.py
fi
export CI=1
vercel whoami || vercel login
if [ ! -f site/.vercel/project.json ]; then
 echo '과제용 새 Vercel 프로젝트를 선택하세요. 프레임워크는 Other, 루트는 ./ 입니다.'
 (cd site && vercel link)
fi
test -f site/.vercel/project.json
log=$(mktemp)
cleanup(){ if [ -n "${tunnel:-}" ];then kill "$tunnel" 2>/dev/null || true;fi
 if [ -n "${gate:-}" ];then kill "$gate" 2>/dev/null || true;fi
 rm -f "$log"; }
trap cleanup EXIT
trap 'exit 130' INT TERM
key=$(python3 -c 'import secrets;print(secrets.token_hex(32))')
BRIDGE_KEY="$key" python3 gateway.py &
gate=$!
sleep 1
kill -0 "$gate"
cloudflared tunnel --no-autoupdate --url "http://127.0.0.1:${SHORTUS_PORT:-18763}" >"$log" 2>&1 &
tunnel=$!
url=''
for i in {1..45};do
 url=$(grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$log"|head -1 || true)
 [ -n "$url" ] && break
 sleep 1
done
if [ -z "$url" ];then echo '터널 생성 실패';tail -4 "$log";exit 1;fi
kill -0 "$gate";kill -0 "$tunnel"
echo '터널에서 평가 서버 응답 확인 중'
ready=''
for i in {1..180}; do
 if curl -fs --max-time 4 "$url/health" | grep -q '"ready": true'; then ready=yes; break; fi
 sleep 4
done
[ "$ready" = yes ] || { echo '터널 응답 확인 실패'; exit 1; }
cd site
printf %s "$key" | vercel env add BRIDGE_KEY production --force
printf %s "$url" | vercel env add BRIDGE_URL production --force
vercel deploy --prod --yes
echo 'Vercel의 Production 도메인을 사용하세요. 이 창을 닫으면 실시간 검토는 중단됩니다.'
echo "자동 종료 없음 · 누적 100건 · 종료는 Ctrl+C"
while kill -0 "$gate" && kill -0 "$tunnel"; do sleep 5; done
echo '연결 종료. 다시 실행하세요.'
