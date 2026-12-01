"""4-1 평가 마치기 (새 디자인 V2Done, 키트 03 문서 B절)

6단계에서 "평가 마치기"를 누르면 온다. 앱이 하는 일:
- 평가 기록 저장 (보관 기한 = 대책 수립 완료 다음 날부터 3년)
- 높음·중간 위험요인으로 조치 목록 만들기 (기한: 높음 = 오늘, 중간 = 7일 뒤. 엑셀 감소대책 실행계획과 같은 규칙)
- 보낼 알림 목록에 근로자 결과 알림·조치 담당 알림 넣기 (자동 발송은 로드맵, 지금은 복사해서 보내기)
- 다음 TBM에 높음 위험을 먼저 보여주기 (TBM 화면이 평가 기록에서 읽는다)
"""

import hashlib
import json
from datetime import timedelta

import streamlit as st

import store
from ai import judgment as J
from ui.components import band, bottom_button, hazard_icon, note, page_title, risk_text, row, rows, section, sub_header  # noqa: F401

LEVEL_WORD = {"상": "높음", "중": "중간", "하": "낮음"}

sub_header("평가 마치기", back="pages/6_보고서다운로드.py", back_label="보고서")
result = st.session_state.get("위험평가")
if not result or not result.get("위험요인"):
    st.info("먼저 5단계에서 현장 위험 평가를 해 주세요.")
    st.page_link("pages/5_현장위험평가.py", label="5단계로 가기", icon=":material/arrow_forward:")
    st.stop()

risks = result["위험요인"]
sign = hashlib.sha1(json.dumps(risks, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:12]
today = store.today()

# 같은 결과를 두 번 저장하지 않는다 (화면을 다시 열어도 한 번만)
saved = next((r for r in store.rows("평가기록") if r.get("서명") == sign), None)
if saved is None:
    site = st.session_state.get("사업장") or {}
    edited = sum(1 for r in risks if r["판정"] != r.get("AI 원안 위험성"))
    saved = store.add("평가기록", {
        "서명": sign,
        "구분": st.session_state.get("평가_구분", "최초"),
        "날짜": today.isoformat(),
        "사업장": site,
        "위험요인": risks,
        "청취": st.session_state.get("청취") or [],
        "체크리스트": st.session_state.get("체크리스트") or [],
        "대책수립완료": today.isoformat(),
        "보관기한": store.keep_until(today).isoformat(),
        "AI": {"그대로": len(risks) - edited, "고침": edited},
    })
    for r in risks:
        if r["판정"] not in ("상", "중"):
            continue
        due = today if r["판정"] == "상" else today + timedelta(days=7)
        store.add("조치", {
            "평가id": saved["id"], "번호": r["번호"], "재해유형": r.get("재해유형"), "작업": r.get("작업"),
            "조치": r.get("개선가이드") or r.get("내용"), "내용": r.get("내용"), "잠정 조치": r.get("잠정 조치"),
            "판정": r["판정"], "다치면": r.get("다치면"), "담당": "", "기한": due.isoformat(), "상태": "해야함",
        })
    n_high = sum(1 for r in risks if r["판정"] == "상")
    store.add("보낼알림", {"받는사람": "근로자", "내용": (
        f"[위험성평가 결과] {today:%m월 %d일} 평가에서 위험요인 {len(risks)}개를 찾았어요. "
        f"높음 {n_high}개는 바로 고치고 있어요. 작업 전에 오늘 조심할 것을 꼭 확인해 주세요.")})
    store.add("보낼알림", {"받는사람": "조치 담당", "내용": (
        f"[조치 요청] 위험성평가에서 고칠 것 {sum(1 for r in risks if r['판정'] in ('상', '중'))}개가 정해졌어요. "
        "앱의 조치 화면에서 담당과 기한을 확인하고, 고친 뒤 사진을 올려 주세요.")})
    st.session_state["평가_구분"] = "최초"

page_title("평가를 마쳤어요", "이제 고칠 차례예요. 높음은 오늘, 중간은 7일 안에 고쳐요.")

section("앱이 한 일")
rows([
    row("평가 기록 저장", sub=f"보관 기한 {saved['보관기한']}까지 (대책 수립 다음 날부터 3년)", left_icon="folder_open"),
    row("근로자에게 결과 알림 준비", sub="보낼 알림 목록에서 복사해서 보내요", left_icon="campaign"),
    row("조치 담당에게 알림 준비", sub="담당은 조치 화면에서 정해요", left_icon="notifications"),
    row("다음 TBM에 높음 위험 먼저", sub="TBM 일지가 평가 결과에서 자동으로 가져와요", left_icon="groups"),
])

band()
todo = [a for a in store.rows("조치") if a.get("평가id") == saved["id"]]
section("고칠 것", f"{len(todo)}개")
if todo:
    rows([row(a["조치"], sub=f"기한 {a['기한']}", right=risk_text(LEVEL_WORD[a["판정"]]), hazard=a.get("재해유형"))
          for a in todo])
else:
    st.caption("높음·중간 위험이 없어서 고칠 것이 없어요. 낮음 위험은 지금처럼 유지·점검해요.")

note("AI 결과는 참고용 초안입니다. 최종 판단은 사업주와 안전 전문가가 확인해 주세요.")
if bottom_button("조치 보러 가기"):
    st.switch_page("pages/8_조치.py")
