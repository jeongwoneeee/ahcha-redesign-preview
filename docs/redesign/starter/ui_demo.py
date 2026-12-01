"""디자인 부품 미리보기. 저장소 루트에서:  streamlit run ui_demo.py

ui/ 폴더와 .streamlit/config.toml 을 복사한 뒤 실행하면 새 디자인이 어떻게 보이는지 확인할 수 있다.
확인이 끝나면 이 파일은 지워도 된다.
"""

import streamlit as st

from ui.components import (
    ai_tag, band, bottom_button, human_tag, inject_css, notice, page_title,
    progress, risk_bar, risk_text, row, rows, section,
)

st.set_page_config(page_title="디자인 미리보기", layout="centered")
inject_css()

progress(5, 7)
page_title("판정 결과를 확인해 주세요", "AI가 만든 초안이에요. 다른 곳이 있으면 눌러서 고쳐 주세요")

risk_bar(2, 3, 2)
notice("'모르겠어요'로 답한 2개는 현장에서 한 번 더 봐 주세요")

band()
section("높음", "2개")
rows([
    row("사다리 위 조명 교체", sub="담당 반장 · 12월 5일까지", right=risk_text("높음"), hazard="떨어짐"),
    row("젖은 콘센트 사용", sub="담당·기한을 정해 주세요", right=risk_text("높음"), hazard="감전"),
])
band()
section("중간", "3개")
rows([
    row("선반 위 박스 적재", sub="AI 제안 그대로", right=risk_text("중간"), hazard="물체에 맞음"),
    row("세제 희석 작업", right=risk_text("중간"), hazard="화학물질 누출·접촉"),
    row("통로 전선", right=risk_text("중간"), hazard="넘어짐"),
])

band()
st.html(f"<p>{ai_tag('AI 제안')} &nbsp; {human_tag('받침대가 이미 있음')}</p>")

answer = st.segmented_control("안전조치는 되어 있나요?", ["있어요", "없어요", "해당 없어요", "모르겠어요"], key="demo_seg")
st.pills("보낼 언어", ["한국어", "베트남어", "영어"], selection_mode="multi", default=["한국어"], key="demo_pills")
st.text_input("한 줄 설명", placeholder="예: 매장 바닥을 물청소해요")
st.toggle("기한 하루 전 알림", value=True)
with st.expander("근거 법령"):
    st.write("산업안전보건법 제36조 ① · 확인일 2026-12-01")
st.button("파일로 받기")

if bottom_button("평가 마치기"):
    st.toast("눌렀어요")
