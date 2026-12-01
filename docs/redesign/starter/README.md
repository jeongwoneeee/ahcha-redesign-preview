# starter — 바로 복사해 쓰는 디자인 코드

| 파일 | 저장소에 넣을 곳 |
|---|---|
| `.streamlit/config.toml` | 저장소의 `.streamlit/config.toml` (기존 것 대신) |
| `ui/style.css`, `ui/components.py` | 저장소의 `ui/` (app.py 와 같은 높이) |
| `ui_demo.py` | 저장소 루트. 미리보기용, 확인 후 지워도 됨 |

1. 위처럼 복사한다.
2. `streamlit run ui_demo.py`로 부품 모양을 확인한다.
3. `app.py`의 `st.set_page_config(...)` 바로 다음 줄에 넣는다.
   ```python
   from ui.components import inject_css
   inject_css()
   ```
4. 기존 화면을 하나씩 바꾼다. 쓰는 법은 `ui/components.py` 맨 위 설명과 `docs/04_디자인_시스템.md`에 있다.

Streamlit 1.67.0 기준이다. 저장소 `requirements.txt`의 버전 고정을 그대로 둔다.
CSS가 안 먹는 부분이 있으면 브라우저 개발자 도구에서 `data-testid`를 확인해 `style.css`의 선택자를 고친다.
이 코드는 작성한 컴퓨터에 Python이 없어 직접 실행해 보지 못했다. 처음 실행할 때 `ui_demo.py`로 먼저 확인한다.
