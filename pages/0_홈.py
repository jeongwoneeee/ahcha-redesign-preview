"""홈 (새 디자인 V2Home): 진행 중인 평가, 해야 할 조치, TBM·제보, 처음 온 사람에게는 소개와 시작하기. (③ 화면)

AI는 쓰지 않는다. 기존 홈의 시작하기·6단계 안내·알아두세요 3줄은 그대로 남겼다 (키트 02 문서 2.1절).
"""

from pathlib import Path

import streamlit as st

import store

LOGO = Path(__file__).resolve().parent.parent / "assets" / "ahcha_logo.png"
from ui.components import band, main_tabs, risk_text, row, rows, section, note, hazard_icon  # noqa: F401
from ui.components import STEPS

INTRO_STEPS = [
    ("1", "사업장 정보", "업종, 근로자 수, 주요 작업을 적어요."),
    ("2", "관련 법령", "우리 작업에 해당하는 산업안전보건 법령을 쉽게 풀어 보여줘요."),
    ("3", "체크리스트 만들기", "AI가 업종과 작업에 맞는 점검 항목을 만들어요. 직접 고칠 수 있어요."),
    ("4", "체크리스트 점검", "항목마다 적합 · 부적합 · 해당없음을 고르고 메모를 남겨요."),
    ("5", "현장 위험 평가", "작업 상황과 사진을 넣으면 높음(상) · 중간(중) · 낮음(하)으로 판정해요."),
    ("6", "보고서 다운로드", "결과를 위험성평가표 엑셀 파일로 받아요."),
]
LEVEL_WORD = {"상": "높음", "중": "중간", "하": "낮음"}

ss = st.session_state
st.image(str(LOGO), width=128)


def progress_state() -> tuple[int, str]:
    """지금 평가가 어디까지 왔는지: (마친 단계 수, 다음에 갈 화면)"""
    checklist = ss.get("체크리스트") or []
    if ss.get("위험평가"):
        return 5, STEPS[5][0]
    if checklist and all(c.get("결과") for c in checklist):
        return 4, STEPS[4][0]
    if ss.get("체크리스트") is not None:
        return 3, STEPS[3][0]
    if ss.get("사업장"):
        return 2, STEPS[2][0]
    return 0, STEPS[0][0]


done, next_page = progress_state()

if done:
    st.html("<div class='ra-kicker'>위험성평가 하는 중</div>")
    st.html(f"<h1>6단계 중 {done}단계까지 했어요</h1>")
    st.progress(done / 6)
    site = ss.get("사업장") or {}
    st.caption(f"{site.get('업종', '')} · 근로자 {site.get('근로자수', '-')}명 · 이 창을 닫으면 지워져요. 기록에서 작업 파일로 저장할 수 있어요.")
    if st.button("이어서 하기", type="primary", use_container_width=True):
        st.switch_page(next_page)
else:
    st.html("<div class='ra-kicker'>사업장 위험성평가 AI도우미</div>")
    st.html("<h1>안전 담당자가 없는 작은 사업장도 위험성평가 초안을 쉽게 만들 수 있어요</h1>")
    st.html(
        "<p class='ra-lead'>업종과 작업을 적고 현장 사진을 올리면, AI가 위험요인을 찾아 판정하고 "
        "관련 법령과 개선 방법을 함께 알려줘요. 결과는 엑셀 보고서로 받을 수 있어요.</p>"
    )
    if st.button("시작하기", type="primary", use_container_width=True):
        st.switch_page("pages/1_사업장정보.py")

# ---------------- 해야 할 조치 (보고서 다음 단계) ----------------
todo = [a for a in store.rows("조치") if a.get("상태") != "완료"]
if todo:
    band()
    today = store.today().isoformat()
    todo.sort(key=lambda a: (a.get("기한") or "9999", "상중하".find(a.get("판정", "하"))))
    section(f"해야 할 조치 {len(todo)}")
    items = []
    for a in todo[:3]:
        due = a.get("기한") or ""
        when = "기한 지남" if due and due < today else ("오늘까지" if due == today else (f"{due}까지" if due else "기한 없음"))
        items.append(row(a["조치"], sub=f"{a.get('담당') or '담당 없음'} · {when}",
                         right=risk_text(LEVEL_WORD.get(a.get("판정"), "낮음")), hazard=a.get("재해유형")))
    rows(items)
    st.page_link("pages/8_조치.py", label="조치 전체 보기", icon=":material/chevron_right:")

band()
tbm_today = [t for t in store.rows("TBM") if t.get("날짜") == store.today().isoformat()]
new_reports = [r for r in store.rows("제보") if r.get("상태") == "새것"]
st.page_link("pages/10_TBM.py", label=f"오늘 TBM 일지 · {'썼어요' if tbm_today else '아직 안 썼어요'}", icon=":material/groups:")
st.page_link("pages/12_제보관리.py", label=f"근로자 제보 · 새 제보 {len(new_reports)}", icon=":material/chat:")
st.page_link("pages/11_기록.py", label="보고서·기록 · 다시 평가", icon=":material/folder_open:")

band()
section("이렇게 진행돼요")
rows([row(name, sub=desc, left_icon=f"counter_{num}", href=None) for num, name, desc in INTRO_STEPS])

band()
section("알아두세요")
st.markdown(
    "- AI 결과는 **참고용 초안**이에요. 최종 판단은 사업주와 안전 전문가가 확인해 주세요.\n"
    "- 얼굴이 나오거나 회사 내부 정보가 담긴 사진은 올리지 마세요.\n"
    "- 무료 AI를 쓰고 있어서 하루에 쓸 수 있는 횟수가 정해져 있어요."
)
note("법령, 고용노동부 · 한국산업안전보건공단의 공개 자료를 바탕으로 만들었어요.")

main_tabs()
