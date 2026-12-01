# 위험성평가 도우미 · 새 디자인 작업 키트

이 폴더 하나만 있으면 다른 컴퓨터에서 바로 작업을 시작할 수 있습니다.

- **목표**: 지금 앱(Streamlit)의 위험성평가 서류 기능은 **하나도 빼지 않고 그대로 살리고**, 화면은 2차 시안처럼 깔끔하게 바꾸고, 보고서 다음 단계(조치·TBM·근로자 제보·다시 평가·기록)를 새로 만듭니다.
- **방식**: Streamlit을 그대로 씁니다. 배포도 지금처럼 Streamlit Community Cloud.
- **시안(디자인 원본)**: https://claude.ai/artifact/DCE8pvCfSGzkDvmvDM1ePa → 페이지 "2차 시안"
- **원래 저장소**: https://github.com/lmy0830-commits/Safety-ai-helper
- **지금 앱**: https://safety-ai-2026.streamlit.app

## 폴더 안내

| 경로 | 내용 |
|---|---|
| `docs/00_시작프롬프트.md` | Claude Code(또는 다른 AI 코딩 도구)에 그대로 붙여 넣을 첫 지시문 |
| `docs/01_목표와_원칙.md` | 꼭 지킬 원칙: 기존 기능 보존, 디자인 방향, 개인정보, 범위 |
| `docs/02_기존기능_목록.md` | 지금 앱의 모든 기능과 회귀 확인 체크리스트 (빠뜨리면 안 되는 것) |
| `docs/03_새화면_명세.md` | 바뀌는 화면과 새 화면 하나하나의 명세 (Streamlit으로 만드는 방법 포함) |
| `docs/04_디자인_시스템.md` | 색·글꼴·간격·부품 규칙, Streamlit에 입히는 방법 |
| `docs/05_법령_근거.md` | 기능마다 근거가 되는 현행 법·시행규칙·지침 조문 |
| `docs/06_데이터_구조.md` | 저장해야 할 데이터와 저장 위치 (Streamlit Cloud는 파일이 사라짐 주의) |
| `docs/07_작업순서.md` | 12/13까지의 작업 순서, 단계별 완료 기준 |
| `starter/` | 바로 복사해 쓰는 디자인 코드: `.streamlit/config.toml`, `ui/style.css`, `ui/components.py` |
| `design/screens/` | 2차 시안 화면 원본 파일 (스타일 값 참고용) |
| `design/위험성평가도우미_발표정리.docx` | 전체 개념 설명 문서 |

## 다른 컴퓨터에서 시작하기

1. **준비물**: Git, Python 3.11 이상, (권장) Claude Code
2. **원래 저장소 받기** — 팀 저장소에 쓰기 권한이 있으면 그대로, 없으면 Fork 후 받기
   ```
   git clone https://github.com/lmy0830-commits/Safety-ai-helper.git
   cd Safety-ai-helper
   git checkout -b redesign
   ```
   > `main`은 지금 배포 중인 앱입니다. 반드시 새 브랜치(`redesign`)에서 작업하세요. 실무자 테스트(12/9~11) 중에 배포 앱이 깨지면 안 됩니다.
3. **이 키트를 저장소 안으로 복사** — 이 폴더 전체를 저장소의 `docs/redesign/`에 넣습니다. (과제 평가의 "과정"이 깃허브에 남도록 키트 자체도 커밋합니다.)
4. **실행 확인**
   ```
   pip install -r requirements.txt
   copy .env.example .env      (맥/리눅스는 cp)
   # .env의 AI_API_KEY에 Gemini 키 입력
   streamlit run app.py
   ```
5. **Claude Code 열고** `docs/redesign/docs/00_시작프롬프트.md` 내용을 그대로 붙여 넣기
6. **배포 테스트** — Streamlit Community Cloud에서 `redesign` 브랜치로 **새 앱을 하나 더** 만들어 확인하고, 다 되면 팀 합의 후 `main`에 합칩니다.

## 꼭 기억할 것

- 기존 기능은 `docs/02_기존기능_목록.md`의 **회귀 확인 체크리스트를 전부 통과**해야 합니다.
- Streamlit Community Cloud는 서버에 저장한 파일이 재시작 때 사라집니다. 여러 사람이 함께 쓰는 기록(조치·제보·TBM)은 외부 데이터베이스가 필요합니다 → `docs/06_데이터_구조.md`.
- 시안의 숫자·이름·베트남어 문장은 예시입니다.
