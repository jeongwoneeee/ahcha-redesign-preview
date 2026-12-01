"""조치 (새 디자인 V2Actions + V2Fix, 키트 03 문서 C절)

평가를 마치면 높음·중간 위험요인이 조치 목록에 들어온다.
해야 할 일은 기한 지남 · 오늘 · 이번 주 · 나중에로 묶고, 고친 것은 따로 모은다.
완료 사진을 올리고 사람이 "고쳤어요"를 누르면 안전조치를 '잘 되어 있음'으로 보고 고친 뒤 위험성을 다시 계산해
평가 기록의 이행 결과에 날짜와 함께 남긴다.
(AI 사진 확인은 AI 키가 있는 환경에서 붙일 자리. 지금은 사람이 사진을 보고 확인한다)
"""

from datetime import date, timedelta

import streamlit as st

import store
from ai import judgment as J
from ui.components import band, main_tabs, note, page_title, risk_text, row, rows, section

LEVEL_WORD = {"상": "높음", "중": "중간", "하": "낮음"}
today = store.today()

top_l, top_r = st.columns([4, 1], vertical_alignment="center")
with top_l:
    page_title("조치")
top_r.page_link("pages/9_알림.py", label="알림", icon=":material/notifications:")

actions = store.rows("조치")
if not actions:
    st.caption("아직 조치가 없어요. 평가를 마치면 높음·중간 위험요인이 여기에 들어와요.")
    st.page_link("pages/0_홈.py", label="홈으로", icon=":material/home:")
    main_tabs()
    st.stop()

todo_tab, done_tab = st.tabs([f"해야 할 일 {sum(a['상태'] != '완료' for a in actions)}",
                              f"고친 것 {sum(a['상태'] == '완료' for a in actions)}"])


def group(a: dict) -> str:
    due = a.get("기한") or ""
    if not due:
        return "기한 없음"
    if due < today.isoformat():
        return "기한 지남"
    if due == today.isoformat():
        return "오늘"
    if due <= (today + timedelta(days=7)).isoformat():
        return "이번 주"
    return "나중에"


with todo_tab:
    todo = sorted((a for a in actions if a["상태"] != "완료"), key=lambda a: (a.get("기한") or "9999", a["판정"]))
    if not todo:
        st.caption("해야 할 조치를 모두 마쳤어요.")
    for name in ["기한 지남", "오늘", "이번 주", "나중에", "기한 없음"]:
        part = [a for a in todo if group(a) == name]
        if not part:
            continue
        section(name, f"{len(part)}개")
        for a in part:
            label = f"{a['조치']} · {LEVEL_WORD[a['판정']]} · {a.get('담당') or '담당 없음'}"
            with st.expander(label):
                if a.get("내용"):
                    st.caption(f"위험요인: {a['내용']}")
                if a.get("잠정 조치"):
                    st.caption(f"고치기 전까지: {a['잠정 조치']}")
                left, right = st.columns(2)
                owner = left.text_input("담당 (이름 대신 역할)", value=a.get("담당", ""), placeholder="예: 작업반장, 설비팀",
                                        key=f"조치_담당_{a['id']}")
                due = right.date_input("기한", value=date.fromisoformat(a["기한"]) if a.get("기한") else None,
                                       format="YYYY-MM-DD", key=f"조치_기한_{a['id']}")
                if owner != a.get("담당", "") or (due and due.isoformat() != a.get("기한")):
                    store.update("조치", a["id"], {"담당": owner.strip(), "기한": due.isoformat() if due else ""})
                photo = st.file_uploader("고친 뒤 사진", type=["jpg", "jpeg", "png"], key=f"조치_사진_{a['id']}")
                if photo:
                    st.image(photo, width=220)
                    st.caption("사진을 보고 정한 대책대로 고쳐졌는지 확인해 주세요.")
                if st.button("맞아요, 고쳤어요", key=f"조치_완료_{a['id']}", type="primary", disabled=photo is None,
                             use_container_width=True):
                    after = J.judge("잘 되어 있음", a.get("다치면") or "사망·장애")
                    store.update("조치", a["id"], {
                        "상태": "완료", "완료일": today.isoformat(), "고친뒤_확인": after,
                        "사진": photo.getvalue(), "확인": "사람이 사진 확인",
                    })
                    st.toast("고친 것으로 기록했어요")
                    st.rerun()
                if photo is None:
                    st.caption("고친 뒤 사진을 올리면 완료할 수 있어요.")

with done_tab:
    done = [a for a in actions if a["상태"] == "완료"]
    if not done:
        st.caption("아직 고친 것이 없어요.")
    else:
        rows([row(a["조치"], sub=f"{a.get('완료일')} 고침 · {a.get('담당') or '담당 없음'} · {a.get('확인', '')}",
                  right=f"{risk_text(LEVEL_WORD[a['판정']])} → {risk_text(LEVEL_WORD[a['고친뒤_확인']])}",
                  hazard=a.get("재해유형")) for a in done])
        for a in done:
            if a.get("사진"):
                st.image(a["사진"], caption=f"{a['조치']} · 고친 뒤", width=160)

band()
note("조치 기한은 엑셀 감소대책 실행계획과 같은 규칙이에요 (높음 = 평가일, 중간 = 7일 뒤). 담당은 이름 대신 역할로 적어요.")
main_tabs()
