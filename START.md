# ChatGPT 구독으로 실행하기

Mac 터미널에서 Python 3.10 이상과 최신 Codex CLI가 필요하다. codex login 명령에서 ChatGPT로 로그인하고 codex login status로 확인한다.

- python3 run_subscription.py 로 수치 오류 예시를 1회 평가한다.
- python3 run_subscription.py input.json 으로 자신의 원문과 대본을 평가한다. 입력 구조는 README.md에 있다.
- 결과는 output/subscription-으로 시작하는 폴더에 저장한다. 원문과 대본은 Codex에 전달되고 구독 사용량을 소모한다.
- 모델은 Codex CLI 기본 선택을 따른다. API 경로와 저장 응답 재생은 별개다. 공개 서비스로 계정 로그인을 공유하지 않는다.
- 이 패키지의 CLI 연동은 개발 환경의 읽기 전용 오류로 실호출 검증 전이다. 기본 코드와 점수 계산은 검증했다.
