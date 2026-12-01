"""6단계: 보고서 다운로드 화면 (② AI·배포)

5단계 결과(st.session_state["위험평가"])와 1단계 사업장 정보(st.session_state["사업장"])를
① PM의 보고서 양식 v3에 채워 엑셀 파일로 내려받게 한다. 엑셀 만드는 코드는 report/excel.py.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from ai import judgment as J
from ai.common import logger
from report.excel import build_report

# 이 단계에서 하는 일 (모든 단계 같은 자리: 제목·진행 막대 바로 아래 한 줄, 11/22 결정)
from ui.components import step_header, bottom_button, note, risk_bar, row, band, section, ai_tag  # 새 디자인 (docs/redesign)
from ui.components import rows as rows_html
step_header(6, "위험성평가 보고서가 준비됐어요", "지금까지의 결과를 위험성평가 보고서(엑셀)로 내려받아요. 인쇄해서 서명하고, 위험성평가 기록으로 3년 동안 보관해요.")

result = st.session_state.get("위험평가")
site = st.session_state.get("사업장")

if not result or not result.get("위험요인"):
    st.info("먼저 5단계에서 현장 위험 평가를 해 주세요. 평가 결과로 보고서를 만들어요.")
    st.page_link("pages/5_현장위험평가.py", label="5단계 현장 위험 평가로 가기", icon=":material/arrow_forward:")
    st.stop()

rows = result["위험요인"]

# 한눈에 보기
counts = {level: sum(1 for r in rows if r["판정"] == level) for level in J.LEVELS}
# 새 디자인: 색 상자 통계 대신 막대 하나 + 목록 줄 (키트 04 문서 7절)
risk_bar(counts["상"], counts["중"], counts["하"])
rows_html([row(J.display_name(level), right=f"{counts[level]}개") for level in J.LEVELS])
edited = sum(1 for r in rows if r["판정"] != r.get("AI 원안 위험성"))
st.caption(
    f"위험요인 {len(rows)}개 · 감소대책 실행계획에 들어갈 것(허용 불가) {counts['상'] + counts['중']}개"
    + (f" · 사람이 판정을 고친 것 {edited}개" if edited else "")
)
if not site:
    st.caption("1단계 사업장 정보를 입력하지 않아서 업종·근로자 수 칸은 비어 있어요.")

with st.expander("보고서에 들어가는 것"):
    st.markdown(
        "- **기본정보**: 업종, 근로자 수, 평가일, 평가 대상 작업. 사업장명·평가 구분·서명은 출력 후 적어요.\n"
        "- **근로자 청취**: 1단계에서 적은 면담 기록과, 그 기록이 들어간 평가표 번호.\n"
        "- **위험성평가표**: 5단계 결과. 안전조치 상태·다치면을 엑셀에서 바꿔도 위험성이 다시 계산돼요.\n"
        "- **감소대책 실행계획**: 높음(상)·중간(중)만. 조치 기한은 평가일로 자동 계산 (상 = 당일, 중 = 7일 뒤).\n"
        "- **판정기준**: 앱이 쓴 3단계 판단법 표.\n"
        "- **면담 기록지, 참여 명단**: 인쇄해서 손으로 쓰는 빈 양식."
    )
    st.caption("칸 색: 흰색 = AI가 채움(고칠 수 있음), 회색 = 자동 계산, 노란색 = 출력 후 손으로 적음")

st.warning(
    "면담 기록지와 참여 명단에는 근로자 이름·서명이 들어가요. "
    "게시하거나 작업 전 회의에서 나눌 때는 이 두 시트를 빼고, 담당자 보관용에만 넣어 주세요."
)

today = datetime.now(ZoneInfo("Asia/Seoul")).date()
try:
    data = build_report(result, site, today, interviews=st.session_state.get("청취"))
except Exception as e:  # 원인은 서버 기록에만, 화면에는 쉬운 안내
    logger.error(f"엑셀 보고서 만들기 실패 | 오류종류={type(e).__name__} | message={e}")
    st.info("보고서 파일을 만들지 못했어요. 잠시 후 다시 시도하고, 계속되면 관리자에게 알려 주세요.")
else:
    st.download_button(
        "엑셀 보고서 내려받기",
        data=data,
        file_name=f"위험성평가보고서_{today.isoformat()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
    )

# 기록에 꼭 들어가는 것 (산업안전보건법 시행규칙 제37조의4)
band()
section("기록에 꼭 들어가는 것")
has_measure = all(r.get("개선가이드") for r in rows)
rows_html([
    row("위험성평가 대상 유해·위험요인", right=f"{len(rows)}개"),
    row("위험성 결정 내용", right="높음·중간·낮음"),
    row("결정에 따른 조치 내용", right="다 있어요" if has_measure else "빈 칸 있어요"),
    row("그 밖의 사항 (평가일, 참여 근로자 등)", right="엑셀 기본정보"),
])
st.caption("전자 문서로 3년 동안 보관할 수 있어요. 보관 기간은 대책 수립을 마친 다음 날부터 세요. 인쇄·서명은 필요할 때만.")

# AI 제안을 얼마나 그대로 썼는지
same = len(rows) - edited
st.html(f"<p style='font-size:14px;color:#4E5968'>{ai_tag('AI 제안')} 그대로 {same}개 · 사람이 고침 {edited}개</p>")

note("AI 결과는 참고용 초안입니다. 최종 판단은 사업주와 안전 전문가가 확인하고 서명해 주세요.")
if bottom_button("평가 마치기"):
    st.switch_page("pages/7_평가마치기.py")
