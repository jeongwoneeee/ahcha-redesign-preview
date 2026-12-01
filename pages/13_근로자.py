"""근로자 휴대폰 화면 (새 디자인 V2WorkerView + V2Worker, 키트 03 문서 C절)

QR로 들어온다: ?site=현장코드&view=tbm (작업 전 확인) / &view=report (위험한 곳 알리기)
로그인 없음, 이름을 받지 않는다. 관리자 메뉴는 app.py에서 숨긴다.
"""

from pathlib import Path

import streamlit as st

import store

LOGO = Path(__file__).resolve().parent.parent / "assets" / "ahcha_logo.png"
from ui.components import HAZARD_ICONS, band, bottom_button, icon, note, page_title, row, rows, section

LANGS = {"한국어": "ko", "Tiếng Việt": "vi", "English": "en"}
REPORT_TYPES = ["떨어짐", "넘어짐", "끼임", "부딪힘", "감전", "기타"]
today = store.today().isoformat()
ss = st.session_state
view = st.query_params.get("view", "tbm")

st.image(str(LOGO), width=96)
lang = st.segmented_control("언어", list(LANGS), default="한국어", key="근로자_언어", label_visibility="collapsed")
if lang and lang != "한국어":
    st.caption("번역은 AI 번역으로 보여줄 자리예요. 지금은 한국어 원문을 보여줘요.")

if view == "report":
    page_title("위험한 곳을 알려 주세요", "이름은 받지 않아요. 사진 한 장이면 충분해요.")
    photo = st.camera_input("사진 찍기") if st.toggle("카메라로 바로 찍기", key="제보_카메라") else \
        st.file_uploader("사진 올리기", type=["jpg", "jpeg", "png"], key="제보_사진")
    st.warning("사람 얼굴이 나오지 않게 찍어 주세요.", icon=":material/warning:")
    kind = st.pills("어떤 위험인가요?", REPORT_TYPES, key="제보_종류",
                    format_func=lambda t: f":material/{HAZARD_ICONS.get(t, HAZARD_ICONS['기타'])[0]}: {t}")
    near = st.segmented_control("다칠 뻔했나요?", ["네, 다칠 뻔했어요", "아니요"], key="제보_아차")
    text = st.text_area("한 줄 설명 (선택)", placeholder="예: 2층 계단 난간이 흔들려요", key="제보_설명")
    note("아차사고(다칠 뻔한 일)는 다음 위험성평가에 꼭 들어가요.")
    if bottom_button("이름 없이 보내기", disabled=not (photo or text.strip())):
        store.add("제보", {
            "사진": photo.getvalue() if photo else None, "종류": kind or "기타",
            "아차사고": near == "네, 다칠 뻔했어요", "설명": text.strip(), "언어": lang or "한국어", "상태": "새것",
        })
        for k in ("제보_종류", "제보_아차", "제보_설명"):
            ss.pop(k, None)
        st.success("보냈어요. 고마워요! 관리자가 확인하고 고칠게요.")
    st.page_link("pages/13_근로자.py", label="작업 전 확인으로 돌아가기", query_params={"site": store.site_code(), "view": "tbm"},
                 icon=":material/arrow_back:")
    st.stop()

# ---------------- 작업 전 확인 ----------------
tbm = next((t for t in reversed(store.rows("TBM")) if t.get("날짜") == today), None)
risks = (tbm or {}).get("위험")
if not risks:
    records = store.rows("평가기록")
    risks = sorted((records[-1]["위험요인"] if records else []), key=lambda r: "상중하".find(r["판정"]))[:3]
page_title("오늘 조심할 것", f"{store.today():%m월 %d일} 작업 전에 꼭 확인해 주세요")
if not risks:
    st.caption("아직 오늘 안내가 없어요. 관리자가 TBM 일지를 저장하면 여기에 보여요.")
else:
    rows([row(r.get("개선가이드") or r["내용"], sub=r["내용"], hazard=r.get("재해유형")) for r in risks[:3]])
if tbm and tbm.get("특이사항"):
    band()
    section("오늘 특이사항")
    st.write(tbm["특이사항"])

band()
attend = [a for a in store.rows("참석") if a.get("날짜") == today]
if ss.get("근로자_확인함") == today:
    st.html(f"<p style='font-size:16px;font-weight:700;color:#067647'>{icon('check_circle', 20, '#067647')} "
            f"확인 완료 · 오늘 {len(attend)}명 확인했어요</p>")
elif st.button("확인했어요", type="primary", use_container_width=True):
    store.add("참석", {"날짜": today, "언어": lang or "한국어"})  # 이름 없음
    ss["근로자_확인함"] = today
    st.rerun()
st.page_link("pages/13_근로자.py", label="위험한 곳 알리기", query_params={"site": store.site_code(), "view": "report"},
             icon=":material/report:")
note("이름이나 연락처는 받지 않아요.")
