"""보고서·기록 + 다시 평가 + 상시평가 현황 (새 디자인 V2Records, V2Reassess, 키트 03 문서 C절)

- 평가 기록: 구분·날짜·위험요인 수·고친 것·참여 인원·보관 기한(대책 수립 완료 다음 날부터 3년), 파일로 받기
- 이걸로 다시 평가: 수시·정기, 사유, 위험요인마다 다시 점검/그대로/빼기 → 체크리스트·사업장을 불러와 점검부터
- 상시평가 현황: 이번 달 TBM, 매주 점검 회의, 근로자 참여 (지침 제16조)
- 작업 파일로 저장/불러오기: 서버가 다시 시작돼도 이어서 할 수 있게 (키트 06 문서 임시 저장)
"""

import copy
from datetime import date

import streamlit as st

import store
from report.excel import build_report
from ui.components import band, main_tabs, note, page_title, row, rows, section

ss = st.session_state
today = store.today()
month = today.isoformat()[:7]

page_title("보고서·기록")
records = store.rows("평가기록")
actions = store.rows("조치")

section("평가 기록", f"{len(records)}개")
if not records:
    st.caption("아직 마친 평가가 없어요. 6단계 보고서에서 '평가 마치기'를 누르면 여기에 남아요.")
for rec in reversed(records):
    fixed = sum(1 for a in actions if a.get("평가id") == rec["id"] and a["상태"] == "완료")
    site = rec.get("사업장") or {}
    label = f"{rec['구분']}평가 · {rec['날짜']} · 위험요인 {len(rec['위험요인'])}개 · 고친 것 {fixed}개"
    with st.expander(label):
        st.caption(f"{site.get('업종', '-')} · 근로자 {site.get('근로자수', '-')}명 · 청취 {len(rec.get('청취') or [])}건 · "
                   f"보관 기한 {rec['보관기한']}까지 · AI 제안 그대로 {rec['AI']['그대로']}개 / 사람이 고침 {rec['AI']['고침']}개")
        try:
            data = build_report({"위험요인": rec["위험요인"], "사진파일": None}, site or None,
                                date.fromisoformat(rec["날짜"]), interviews=rec.get("청취"))
            st.download_button("엑셀 파일로 받기", data=data, file_name=f"위험성평가보고서_{rec['날짜']}.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               key=f"기록_받기_{rec['id']}", use_container_width=True)
        except Exception:  # 보고서를 못 만들어도 기록 화면은 보이게
            st.caption("이 기록으로는 엑셀을 만들지 못했어요.")

        # ---------- 이걸로 다시 평가 (V2Reassess) ----------
        st.html("<h3 style='margin-top:12px'>이걸로 다시 평가</h3>")
        kind = st.segmented_control("평가 구분", ["수시", "정기"], default="수시", key=f"재평가_구분_{rec['id']}")
        if kind == "수시":
            st.pills("수시 평가 사유", ["새 작업", "설비·기계", "재료", "작업 방법", "사고·아차사고", "근로자 제보"],
                     selection_mode="multi", key=f"재평가_사유_{rec['id']}")
        st.caption("최초 평가는 이미 했어요. 정기 평가는 매년, 수시 평가는 설비·작업 방법이 바뀌거나 사고가 났을 때 해요.")
        choice = {}
        for r in rec["위험요인"]:
            choice[r["번호"]] = st.segmented_control(
                f"{r['번호']}. {r['내용']}", ["다시 점검", "그대로", "빼기"], default="다시 점검",
                key=f"재평가_{rec['id']}_{r['번호']}")
        counts = {k: sum(1 for v in choice.values() if v == k) for k in ["다시 점검", "그대로", "빼기"]}
        st.caption(" · ".join(f"{k} {v}개" for k, v in counts.items()))
        tell = st.checkbox("평가 일정을 근로자에게 미리 알리기", value=True, key=f"재평가_알림_{rec['id']}")
        if st.button("다시 평가 시작", type="primary", key=f"재평가_시작_{rec['id']}", use_container_width=True):
            checklist = copy.deepcopy(rec.get("체크리스트") or [])
            for c in checklist:  # 점검은 새로 한다
                c["결과"], c["메모"] = "", ""
            ss["사업장"] = copy.deepcopy(site)
            ss["청취"] = copy.deepcopy(rec.get("청취") or [])
            ss["체크리스트"] = checklist
            ss["체크리스트_원본"] = copy.deepcopy(checklist)
            ss["체크리스트_사업장"] = copy.deepcopy(site)
            for k in ("위험평가", "위험평가_원본", "위험평가_예시", "체크리스트_예시"):
                ss.pop(k, None)
            ss["현장확인_답"], ss["위험평가_고친값"], ss["점검_현재"] = {}, {}, 0
            ss["평가_구분"] = kind or "수시"
            ss["다시평가_선택"] = {str(k): v for k, v in choice.items()}
            if tell:
                store.add("보낼알림", {"받는사람": "근로자", "내용": (
                    f"[위험성평가 일정] {today:%m월 %d일}에 {kind or '수시'} 위험성평가를 해요. "
                    "위험하다고 느낀 곳이 있으면 평가 때 꼭 말해 주세요.")})
            st.switch_page("pages/4_체크리스트점검.py" if checklist else "pages/1_사업장정보.py")

band()
section("상시평가 현황", f"{today:%m}월")
tbm_month = [t for t in store.rows("TBM") if t.get("날짜", "").startswith(month)]
weekly = [w for w in store.rows("공유기록") if w.get("방법") == "주간회의" and w.get("만든때", "").startswith(month)]
listen = [r for r in (ss.get("청취") or []) if str(r.get("면담일", "")).startswith(month)]
rows([
    row("매일 TBM", sub="작업 전 안전점검회의", right=f"{len(tbm_month)}번"),
    row("매주 점검 회의", sub="관리감독자·근로자가 같이", right=f"{len(weekly)}번"),
    row("매월 근로자 참여 평가", sub="근로자 청취·면담", right=f"{len(listen)}건"),
])
with st.expander("이번 주 점검 회의 기록하기"):
    people = st.number_input("참석 인원", min_value=1, max_value=500, value=3, key="주간_인원")
    summary = st.text_area("이번 주 중점", placeholder="예: 지난주 고친 사다리 받침 확인, 하역장 통로 표시", key="주간_요약")
    if st.button("회의 저장", key="주간_저장"):
        store.add("공유기록", {"방법": "주간회의", "내용": summary.strip(), "인원": int(people)})
        st.toast("저장했어요")
        st.rerun()
note("상시평가(매일 TBM, 매주 점검 회의, 매월 근로자 참여)를 하면 수시·정기 평가를 한 것으로 봐요 (사업장 위험성평가에 관한 지침 제16조).")

band()
section("작업 파일")
st.caption("지금 하던 평가와 기록을 파일 하나로 내려받아 두고, 나중에 다시 올려 이어서 할 수 있어요. 사진은 들어가지 않아요.")
st.download_button("작업 파일로 저장", data=store.export_json(dict(ss)), file_name=f"위험성평가_작업파일_{today.isoformat()}.json",
                   mime="application/json", use_container_width=True)
up = st.file_uploader("작업 파일 불러오기", type=["json"], key="작업파일_올리기")
if up is not None and st.button("이 파일로 불러오기", key="작업파일_불러오기"):
    try:
        when = store.import_json(up.getvalue(), ss)
    except (ValueError, KeyError, UnicodeDecodeError) as e:
        st.warning(f"파일을 읽지 못했어요. {e}")
    else:
        st.success(f"{when}에 저장한 작업을 불러왔어요.")

band()
section("근로자 제보")
st.page_link("pages/12_제보관리.py", label="제보 확인하기", icon=":material/chat:")
main_tabs()
