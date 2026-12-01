"""TBM 일지 (새 디자인 V2Tbm, 키트 03 문서 C절)

오늘 하는 작업을 고르면 그 작업의 위험과 대책을 마지막 평가 결과에서 자동으로 가져온다 (높음 먼저).
근로자는 QR로 '작업 전 확인' 화면을 열고 이름 없이 "확인했어요"를 누른다 → 참석 인원으로 센다.
"""

import io
from urllib.parse import urlsplit

import qrcode
import streamlit as st

import store
from ui.components import band, bottom_button, note, page_title, risk_text, row, rows, section, sub_header

LEVEL_WORD = {"상": "높음", "중": "중간", "하": "낮음"}
LANGS = ["한국어", "베트남어", "영어", "중국어"]
today = store.today().isoformat()
ss = st.session_state

sub_header("TBM 일지")
page_title("오늘 TBM 일지", f"{store.today():%m월 %d일} 작업 전 안전점검회의")

records = store.rows("평가기록")
latest = records[-1] if records else None
risks = (latest or {}).get("위험요인") or (ss.get("위험평가") or {}).get("위험요인") or []
site = (latest or {}).get("사업장") or ss.get("사업장") or {}
tasks = list(dict.fromkeys([*(site.get("주요작업") or []), *(r.get("작업") for r in risks if r.get("작업"))]))

if not risks:
    st.caption("평가 결과가 있으면 오늘 위험을 자동으로 가져와요. 먼저 평가를 하거나, 3단계·5단계의 '예시로 체험하기'를 눌러 보세요.")

picked = st.pills("오늘 하는 작업", tasks, selection_mode="multi", default=tasks[:2], key="tbm_작업") if tasks else []
today_risks = [r for r in risks if not picked or r.get("작업") in picked or r.get("작업") not in tasks]
today_risks = sorted(today_risks, key=lambda r: "상중하".find(r["판정"]))[:5]

band()
section("오늘 조심할 것", f"{len(today_risks)}개")
if today_risks:
    rows([row(r["내용"], sub=f"할 일: {r.get('개선가이드') or '-'}", right=risk_text(LEVEL_WORD[r["판정"]]),
              hazard=r.get("재해유형")) for r in today_risks])
note_text = st.text_area("오늘 특이사항", placeholder="예: 오후에 비 예보, 하역장 바닥 미끄러움 주의", key="tbm_특이")
langs = st.pills("근로자 언어", LANGS, selection_mode="multi", default=["한국어"], key="tbm_언어")
if langs and any(l != "한국어" for l in langs):
    st.caption("다른 언어는 AI 번역으로 보여줄 자리예요. 지금은 한국어 원문만 보여줘요.")

band()
section("참석 확인")
code = store.site_code()
base = st.context.url or ""
parts = urlsplit(base)
worker_url = f"{parts.scheme}://{parts.netloc}/?site={code}&view=tbm" if parts.netloc else f"/?site={code}&view=tbm"
img = qrcode.make(worker_url)
buf = io.BytesIO()
img.save(buf, format="PNG")
q_col, t_col = st.columns([1, 2], vertical_alignment="center")
q_col.image(buf.getvalue(), width=140)
attend = [a for a in store.rows("참석") if a.get("날짜") == today]
t_col.markdown(f"근로자가 휴대폰으로 QR을 찍고 **확인했어요**를 누르면 이름 없이 인원만 세요.\n\n오늘 확인 **{len(attend)}명**")
t_col.caption(worker_url)

band()
past = [t for t in store.rows("TBM") if t.get("날짜") != today]
if past:
    section("지난 일지")
    rows([row(t["날짜"], sub=", ".join(t.get("작업") or []), right=f"위험 {len(t.get('위험') or [])} · 참석 {t.get('참석', 0)}")
          for t in reversed(past[-7:])])

note("TBM으로 평가 결과를 알린 기록은 산업안전보건법 제36조 ④의 근로자에게 알리기 증빙으로 남아요.")
if bottom_button("저장하고 공유하기"):
    snap = [{k: r.get(k) for k in ("번호", "재해유형", "내용", "판정", "개선가이드", "작업")} for r in today_risks]
    old = next((t for t in store.rows("TBM") if t.get("날짜") == today), None)
    data = {"날짜": today, "작업": picked or [], "위험": snap, "특이사항": note_text, "언어": langs or ["한국어"],
            "참석": len(attend)}
    if old:
        store.update("TBM", old["id"], data)
    else:
        store.add("TBM", data)
        store.add("공유기록", {"방법": "TBM", "내용": f"{today} TBM"})
        store.add("보낼알림", {"받는사람": "근로자", "내용": (
            f"[오늘 TBM] 오늘 조심할 것 {len(snap)}가지: " + " / ".join(s["내용"] for s in snap[:3])
            + (f" (특이사항: {note_text})" if note_text else "") + f" 확인: {worker_url}")})
    st.toast("저장했어요. 근로자 화면에 오늘 위험이 보여요.")
