"""앱의 시작 파일: 메뉴를 만든다. (② AI·배포 / 새 디자인: docs/redesign)

화면 내용은 pages/ 폴더의 각 파일에 있다.
새 화면 파일을 pages/에 만들면, 아래 PAGES 목록에도 한 줄 넣어야 열 수 있다.
(메뉴를 직접 만들기 때문에 pages/ 폴더를 자동으로 읽지 않는다)

새 디자인(키트 04 문서)에서는 왼쪽 메뉴 대신
- 홈·조치·기록 화면 아래의 탭 메뉴(홈 / 평가 / 조치 / 기록)
- 평가 단계 화면 위의 'n/6' 단계 버튼
으로 화면을 오간다. 근로자 화면은 주소 ?site=현장코드&view=tbm 으로 열고 관리자 메뉴를 숨긴다.
"""

import streamlit as st

st.set_page_config(page_title="AHCHA! 사업장 위험성평가 AI도우미", layout="centered", initial_sidebar_state="collapsed")

from ui.components import inject_css  # noqa: E402

inject_css()

PAGES = [
    st.Page("pages/0_홈.py", title="홈", url_path="home", default=True),
    st.Page("pages/1_사업장정보.py", title="1 사업장 정보", url_path="info"),
    st.Page("pages/2_관련법령.py", title="2 관련 법령", url_path="law"),
    st.Page("pages/3_체크리스트만들기.py", title="3 체크리스트 만들기", url_path="checklist"),
    st.Page("pages/4_체크리스트점검.py", title="4 현장 점검", url_path="check"),
    st.Page("pages/5_현장위험평가.py", title="5 판정", url_path="risk"),
    st.Page("pages/6_보고서다운로드.py", title="6 보고서", url_path="report"),
    # 보고서 다음 단계 (키트 03 문서 B·C절)
    st.Page("pages/7_평가마치기.py", title="평가 마치기", url_path="done"),
    st.Page("pages/8_조치.py", title="조치", url_path="actions"),
    st.Page("pages/9_알림.py", title="알림 설정", url_path="notify"),
    st.Page("pages/10_TBM.py", title="TBM 일지", url_path="tbm"),
    st.Page("pages/11_기록.py", title="보고서·기록", url_path="records"),
    st.Page("pages/12_제보관리.py", title="근로자 제보", url_path="reports"),
]
WORKER_PAGE = st.Page("pages/13_근로자.py", title="작업 전 확인", url_path="worker")

# 근로자 휴대폰: QR로 들어온 화면만 보여준다 (로그인 없음, 관리자 기능 숨김)
if st.query_params.get("view") in ("tbm", "report"):
    st.navigation([WORKER_PAGE], position="hidden").run()
else:
    st.navigation([*PAGES, WORKER_PAGE], position="hidden").run()
