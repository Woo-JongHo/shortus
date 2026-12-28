#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
[[ "$(uname -s)" == Darwin ]] || { echo 'Mac에서 실행하세요.';exit 1; }
needbrew(){ command -v brew >/dev/null || { echo "Homebrew 설치 후 재실행하세요. https://brew.sh";exit 1; }; }
if ! python3 -c 'import sys;assert sys.version_info >= (3,10)' 2>/dev/null;then needbrew;brew install python;fi
if ! command -v cloudflared >/dev/null;then needbrew;brew install cloudflared;fi
if ! command -v npm >/dev/null;then needbrew;brew install node;fi
if ! command -v codex >/dev/null;then npm install -g @openai/codex;fi
if ! command -v vercel >/dev/null;then npm install -g vercel;fi
exec caffeinate -i bash deploy.command
