#!/usr/bin/env python3
"""Use the local ChatGPT sign-in for a single ShortUs evaluation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def evaluate(request):
    env = {k:v for k,v in os.environ.items() if k not in
           ('BRIDGE_KEY','OPENAI_API_KEY','CODEX_API_KEY','SHORTUS_TOKEN','OPENAI_BASE_URL')}
    status = subprocess.run(['codex','login','status'], env=env,
                            text=True,capture_output=True,timeout=10)
    if status.returncode or 'logged in using chatgpt' not in (status.stdout+status.stderr).lower():
        raise RuntimeError('codex login 에서 ChatGPT 계정으로 로그인하세요.')
    with tempfile.TemporaryDirectory() as folder:
        answer = Path(folder)/'response.txt'
        prompt = ('도구 사용과 파일 열람 없이 아래 평가만 수행하고 JSON 객체 하나만 출력하세요.\n'
                  +request['system']+'\n입력 데이터\n'+json.dumps(request['data'],ensure_ascii=False))
        proc = subprocess.run(['codex','exec','--ephemeral','--skip-git-repo-check',
            '--sandbox','read-only','--ignore-user-config','--disable','shell_tool','--disable','unified_exec','--disable','apps','--disable','plugins','-c','web_search="disabled"',
            '-o',str(answer),'-'],input=prompt,env=env,cwd=folder,
            text=True,capture_output=True,timeout=130)
        if proc.returncode or not answer.exists():
            raise RuntimeError('Codex 응답 실패. CLI 버전, 네트워크, 사용 한도를 확인하세요.')
        return answer.read_text(encoding='utf8')


if __name__=='__main__':
    print(evaluate(json.load(sys.stdin)))
