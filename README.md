# SONGI AI — 0.1.0

학교 과제용 AI 비서의 첫 번째 실행형 프로토타입이야.

## 포함된 기능
- Gemini API 채팅
- 대화 내용 SQLite 저장
- 과제 추가 / 완료 / 삭제
- AI 기억 추가 / 삭제
- Gemini API 키 설정 상태 표시
- Windows 로컬 웹사이트 실행

## 준비물
- Windows 11
- Python 3.10 이상 권장
- Google AI Studio에서 발급한 Gemini API 키

## 실행 방법
1. ZIP 압축을 푼다.
2. `run.bat`을 실행한다.
3. 처음 실행하면 `.env` 파일이 만들어진다.
4. `.env` 파일을 메모장으로 열어 `GEMINI_API_KEY`에 본인의 키를 입력하고 저장한다.
5. 콘솔에서 서버를 다시 실행한다.
6. 브라우저에서 http://127.0.0.1:8000 을 연다.

## API 키 발급
Google AI Studio: https://aistudio.google.com/app/apikey

API 키는 이 프로젝트의 `.env`에만 입력해. 채팅이나 프론트엔드 코드에 붙여넣지 마.

## 모델 변경
`.env`의 `GEMINI_MODEL` 값을 변경하면 돼. 기본 모델은 `gemini-3.8-flash`야.

## 주의
- 이 버전은 로컬 PC에서 혼자 사용하는 개발용 프로토타입이야.
- `127.0.0.1`로만 바인딩하므로 외부 네트워크에 공개되지 않아.
- API 호출에는 Google의 사용량 제한 및 요금 정책이 적용될 수 있어.
- 업로드 문서 분석, 음성, 자동 기억 추출, 로그인 기능은 아직 구현되지 않았어.
- AI 답변은 검증이 필요해.
