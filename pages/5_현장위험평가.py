import copy
import html
import io
import json
import os
import re
from pathlib import Path

import pandas as pd
import streamlit as st
from google.genai import types
from PIL import Image, ImageOps

# 모델·키·오류 안내·기록은 위험 평가와 체크리스트가 함께 쓰는 ai/common.py에 있다
from ai.common import (
    PROJECT_ROOT,
    MODEL_NAME,
    FriendlyError,
    call_ai_json,
    handle_ai_error,
    has_api_key,
    logger,
)
# 판정 기준(3단계 판단법)과 근거 후보(설정/법령.json)
from ai import tasks as TK
from ai import judgment as J
from ai.laws import basis_candidates, candidates_text, pick_basis
from ai.examples import load_example
from ai.limits import remaining_for_me
from ai import field_check as FC
from ai import interview as IV
from pages.rerun_confirm import confirm_rerun

from ai.risk import *  # noqa: F401,F403  (5단계 로직: ai/risk.py)
from ai.risk import _pick  # noqa: F401

# ---------------- 화면 꾸미기 ----------------


PAGE_STYLE = """
<style>
/* 한국어 낱말이 중간에서 끊기지 않게 한다 (예: '위험성평 / 가') */
h1, h2, h3, .risk-table { word-break: keep-all; overflow-wrap: anywhere; }
.risk-table { width: 100%; border-collapse: collapse; font-size: 0.95rem; }
.risk-table th, .risk-table td {
    border: 1px solid rgba(128, 128, 128, 0.35);
    padding: 0.5rem 0.6rem;
    text-align: left;
    vertical-align: top;
}
.risk-table th { background: #F2F4F6; font-weight: 600; }
.risk-table .nowrap { white-space: nowrap; }
.risk-table .center { text-align: center; }
.risk-table .sub { font-size: 0.8rem; opacity: 0.7; margin-top: 0.2rem; white-space: normal; }
.risk-table .sub.warn { color: #7A3E00; background: #FFF6E5; padding: 2px 6px; border-radius: 6px; opacity: 1; }
.judgment-badge {
    display: inline-block;
    font-weight: 700;
    white-space: nowrap;
}
/* 휴대폰처럼 좁은 화면: 표 대신 카드처럼 한 줄씩 쌓아서 보여준다 */
@media (max-width: 640px) {
    .risk-table thead { display: none; }
    .risk-table, .risk-table tbody, .risk-table tr, .risk-table td { display: block; width: 100%; }
    .risk-table tr {
        border: 1px solid rgba(128, 128, 128, 0.35);
        border-radius: 0.5rem;
        margin-bottom: 0.75rem;
        padding: 0.25rem 0;
    }
    .risk-table td, .risk-table td.center { border: none; padding: 0.3rem 0.75rem; text-align: left; }
    .risk-table td::before {
        content: attr(data-label);
        display: block;
        font-size: 0.8rem;
        opacity: 0.65;
    }
    /* 번호와 판정은 짧으니 이름표와 값을 한 줄에 붙여 보여준다 */
    .risk-table td.compact { display: inline-block; width: auto; }
    .risk-table td.compact::before { display: inline; margin-right: 0.4rem; }
}
</style>
"""


def render_result_table(rows: list[dict]) -> str:
    """화면용 칸만 골라 표 HTML을 만든다. AI가 쓴 글은 안전하게 바꿔서 넣는다."""
    header = "".join(f"<th class='nowrap'>{html.escape(label)}</th>" for _, label in DISPLAY_FIELDS)
    body = []
    for row in rows:
        cells = []
        for field, label_text in DISPLAY_FIELDS:
            label = html.escape(label_text)
            if field == "판정":
                level = row["판정"]
                color = RISK_TEXT_COLOR.get(level, "#4E5968")  # 새 디자인: 알약 대신 글자색 (키트 04 문서 5절)
                value = f"<span class='judgment-badge' style='color:{color}'>{html.escape(J.display_name(level))}</span>"
                value += f"<div class='sub'>{html.escape(row['허용 여부'])}</div>"
                if level != row.get("AI 원안 위험성"):
                    value += f"<div class='sub'>수정함 (AI: {html.escape(J.display_name(row['AI 원안 위험성']))})</div>"
                if row.get("확인 필요"):
                    value += "<div class='sub warn'>확인 필요</div>"
                cells.append(f"<td class='nowrap center compact' data-label='{label}'>{value}</td>")
            elif field == "번호":
                cells.append(f"<td class='nowrap center compact' data-label='{label}'>{html.escape(str(row[field]))}</td>")
            elif field == "판단 이유":
                value = html.escape(str(row[field]))
                if row["판정"] != row.get("AI 원안 위험성") and not row.get("판단 이유 고침"):
                    value += "<div class='sub warn'>※ AI가 쓴 이유예요. 아래 '고친 이유'에 적어 주세요.</div>"
                value += f"<div class='sub'>안전조치 {html.escape(row['안전조치 상태'])} · 다치면 {html.escape(row['다치면'])}</div>"
                cells.append(f"<td data-label='{label}'>{value}</td>")
            elif field == "개선가이드":
                value = html.escape(str(row[field]))
                if row["판정"] != "하" and row.get("잠정 조치"):
                    value += f"<div class='sub'>개선 전까지: {html.escape(row['잠정 조치'])}</div>"
                cells.append(f"<td data-label='{label}'>{value}</td>")
            else:
                cells.append(f"<td data-label='{label}'>{html.escape(str(row[field]))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (
        "<table class='risk-table'><thead><tr>" + header + "</tr></thead><tbody>"
        + "".join(body)
        + "</tbody></table>"
    )


# ---------------- 화면 ----------------

st.html(PAGE_STYLE)
# 이 단계에서 하는 일 (모든 단계 같은 자리: 제목·진행 막대 바로 아래 한 줄, 11/22 결정)
from ui.components import step_header, bottom_button, note, risk_bar  # 새 디자인 (docs/redesign)

RISK_TEXT_COLOR = {"상": "#D92D20", "중": "#B54708", "하": "#4E5968"}
step_header(5, "현장의 위험을 판정해요", "사진이나 글로 현장의 위험을 찾아 높음(상)·중간(중)·낮음(하)으로 판정하고 대책을 정해요. 판정이 현장과 다르면 직접 고칠 수 있어요.")

# (필수) 작업 상황 입력칸
work_description = st.text_area(
    "작업 상황 (필수)",
    placeholder=(
        "예: 지게차로 원료 포대를 하역하고, 컨베이어에서 포장 작업을 합니다. "
        "후방 경보음은 있지만 보행 통로 표시는 없고, 컨베이어 덮개는 설치되어 있습니다."
    ),
    help="지금 하고 있는 안전조치(덮개, 난간, 유도자, 보호구 등)도 같이 적어 주세요. "
    "확인할 수 없는 안전조치는 '없음'으로 보고 판정해서, 적지 않으면 위험성이 높게 나와요.",
)

st.caption("지금 하고 있는 안전조치도 같이 적어 주세요. 확인되지 않는 안전조치는 '없음'으로 보고 판정해요.")

# (선택) 사진 올리기 + 안내 문구
st.warning("얼굴이 나오거나 회사 내부 정보가 담긴 사진은 올리지 마세요.")
# 올리기 칸의 글자(Upload, 20MB per file — .streamlit/config.toml maxUploadSize)는 Streamlit이 영어로만 보여줘서 한국어로 먼저 알려 준다 (#23)
st.caption(
    "아래 칸의 **Upload**(파일 고르기)를 누르거나 사진을 끌어다 놓으세요. "
    f"jpg·png 사진 최대 {MAX_PHOTOS}장, 한 장에 20MB까지예요. 휴대폰은 누르면 바로 찍을 수 있어요."
)
uploaded = st.file_uploader(
    f"작업장 사진 (선택, 최대 {MAX_PHOTOS}장)",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True,
    help="휴대폰에서는 누르면 '사진 찍기'를 골라 바로 찍어 올릴 수 있어요. 같은 현장을 여러 방향에서 찍으면 더 정확해요.",
)
photos = list(uploaded or [])
if len(photos) > MAX_PHOTOS:
    st.warning(f"사진은 {MAX_PHOTOS}장까지만 봐요. 앞의 {MAX_PHOTOS}장만 쓸게요.")
    photos = photos[:MAX_PHOTOS]

if ACCIDENT_CONFIG_ERROR is not None:
    # 재해유형 설정 파일을 읽지 못하면 분석하지 않는다 (원인은 서버 기록에만 남긴다)
    logger.error(f"재해유형 설정 파일 읽기 실패 | 파일={ACCIDENT_TYPES_PATH.name} | 오류종류={type(ACCIDENT_CONFIG_ERROR).__name__} | message={ACCIDENT_CONFIG_ERROR}")
    st.info("재해유형 설정 파일을 읽지 못해서 지금은 분석할 수 없어요. 관리자에게 알려 주세요. (관리자: 설정/재해유형.json을 확인해 주세요)")
    st.stop()

site = st.session_state.get("사업장")  # 1단계를 했으면 업종·주요 작업을 같이 보낸다
checklist = st.session_state.get("체크리스트")  # 3·4단계를 했으면 점검 결과를 같이 보낸다 (#58)
FC.ensure_ids(checklist)  # 3단계 편집에서 더한 항목에도 고유번호를 붙인다


def field_answers() -> dict:
    """'현장에서 확인해 주세요' 답 {위험요인 번호: 있음/없음/모름}. 다른 단계에 갔다 와도 남게 따로 둔다."""
    return st.session_state.setdefault("현장확인_답", {})


def base_rows() -> list[dict]:
    """AI 결과에 지금의 4단계 점검 결과와 현장 확인 답을 적용한 것 ('판정 고치기' 전)"""
    original = st.session_state.get("위험평가_원본")
    if not original:
        return []
    return FC.resolve(original["위험요인"], st.session_state.get("체크리스트"), field_answers())

left_col, right_col = st.columns([3, 2])
run_ai = left_col.button("AI로 위험성평가 만들기", type="primary", width="stretch")
run_example = right_col.button(
    "예시로 체험하기",
    width="stretch",
    help="AI를 쓰지 않고, 미리 만든 제조업 예시 결과를 보여줘요. 보고서가 맞게 나오도록 1단계 입력도 예시 사업장으로 바뀌어요.",
)
count_area = st.empty()  # 남은 횟수 안내 자리 (아래에서 채움)


def risk_changed() -> bool:
    """현장 확인에 답했거나, 판정 고치기에서 바꾼 게 있는지 (안전조치 상태·다치면·개선 후 상태·고친 이유)
    4단계 점검 결과는 다시 만들어도 남으니(체크리스트에 저장) 여기서 세지 않는다."""
    current = st.session_state.get("위험평가")
    if not st.session_state.get("위험평가_원본") or not current:
        return False
    if any(field_answers().values()):
        return True
    shape = lambda rows: [
        (r["안전조치 상태"], r["다치면"], r["개선 후 안전조치 상태"], r["판단 이유"]) for r in rows
    ]
    return shape(base_rows()) != shape(current["위험요인"])


# 판정을 고친 게 있으면 다시 만들기 전에 물어본다 (11/28 결정)
choice = confirm_rerun(
    "5단계", risk_changed(), run_ai, run_example,
    "위험성평가를 새로 만들면 '현장에서 확인해 주세요' 답과 '판정 고치기'에서 바꾼 판정·고친 이유가 사라져요. 다시 만들까요?",
)
run_ai, run_example = choice == "ai", choice == "example"

if run_example:
    example = load_example()
    st.session_state["사업장"] = example["사업장"]  # 보고서의 업종·작업이 예시 결과와 맞게
    st.session_state["청취"] = copy.deepcopy(example["청취"])  # 예시 면담 1건 (#53)
    st.session_state["위험평가_원본"] = example["위험평가"]
    st.session_state["위험평가"] = copy.deepcopy(example["위험평가"])
    st.session_state["위험평가_사진"] = None
    st.session_state["위험평가_예시"] = example["작업상황"]
    st.session_state["위험평가_고치기_번호"] = st.session_state.get("위험평가_고치기_번호", 0) + 1
    st.session_state["현장확인_답"] = {}
    st.session_state["위험평가_고친값"] = {}
    st.session_state.pop("위험평가_기준", None)

if run_ai:
    if not work_description.strip():
        st.warning("작업 상황을 먼저 적어주세요.")
    elif not has_api_key():
        st.warning("AI 열쇠(API 키)가 설정되어 있지 않아요. 관리자에게 알려 주세요.")
    else:
        images = tuple(shrink_photo(p.getvalue()) for p in photos)
        try:
            candidates = basis_candidates(site.get("업종") if site else None)
            with st.spinner("AI가 위험요인을 찾고 있어요..."):
                ai_risks = analyze(
                    build_request_text(
                        work_description.strip(), site, candidates, len(images), checklist,
                        st.session_state.get("청취"),
                    ),
                    images,
                    MODEL_NAME,
                    build_system_instruction(ACCIDENT_CONFIG),
                    build_response_schema(ACCIDENT_CONFIG["names"]),
                )
            photo_names = ", ".join(p.name for p in photos) or None  # 여러 장이면 이름을 쉼표로 이어 적음
            result = build_result(
                ai_risks, photo_names, ACCIDENT_CONFIG["names"], candidates, checklist, st.session_state.get("청취")
            )
        except Exception as e:  # 어떤 오류든 원인을 기록하고, 화면에는 쉬운 안내를 보여준다
            st.info(handle_ai_error(e, task="위험평가", has_photo=bool(photos)))
        else:
            # 원본(AI 결과)과 고친 결과를 따로 둔다. 6단계 보고서는 "위험평가"를 쓴다.
            st.session_state["위험평가_원본"] = result
            st.session_state["위험평가"] = copy.deepcopy(result)
            st.session_state.pop("위험평가_예시", None)
            st.session_state["위험평가_사진"] = [data for data, _ in images]
            st.session_state["위험평가_고치기_번호"] = st.session_state.get("위험평가_고치기_번호", 0) + 1
            st.session_state["현장확인_답"] = {}
            st.session_state["위험평가_고친값"] = {}
            st.session_state.pop("위험평가_기준", None)

# 남은 횟수는 버튼을 처리한 뒤에 적는다 (먼저 적으면 방금 쓴 1번이 빠진 숫자가 보임)
count_area.caption(
    f"AI를 {remaining_for_me()}번 더 쓸 수 있어요 (무료 AI를 모두가 나눠 써서 한 사람당 하루 10번). "
    "AI 없이 보려면 \"예시로 체험하기\"를 눌러 주세요."
)

original = st.session_state.get("위험평가_원본")
if original:
    st.html("<div class='ra-band'></div><h2>위험성평가 결과</h2>")
    if st.session_state.get("위험평가_예시"):
        st.info(
            "예시 결과예요. AI를 쓰지 않고 미리 만든 가상의 제조업 사업장 결과를 보여줘요. "
            "판정 고치기와 보고서 다운로드도 똑같이 해 볼 수 있어요."
        )
        st.caption(f"예시 작업 상황: {st.session_state['위험평가_예시']}")
    elif original["사진파일"]:
        st.caption("사진에 보이는 것을 우선 근거로, 적어주신 글을 보조 설명으로 분석했어요.")
        shown = st.session_state.get("위험평가_사진") or []
        if shown:
            st.image(shown, caption=[f"올린 사진 {i}" for i in range(1, len(shown) + 1)], width=160)
    else:
        st.caption("적어주신 글을 근거로 분석했어요.")

    rows = base_rows()  # AI 결과 + 4단계 점검 결과 + 현장 확인 답 (#58)
    # 4단계 결과나 현장 확인 답으로 기준값이 바뀌면 '판정 고치기' 칸을 새로 그린다 (예전 값이 덮어쓰지 않게)
    base_sign = "|".join(r["안전조치 상태"] for r in rows)
    if st.session_state.get("위험평가_기준", base_sign) != base_sign:
        st.session_state["위험평가_고치기_번호"] = st.session_state.get("위험평가_고치기_번호", 0) + 1
    st.session_state["위험평가_기준"] = base_sign
    generation = st.session_state.get("위험평가_고치기_번호", 0)
    if not rows:
        st.info("AI가 뚜렷한 위험요인을 찾지 못했어요. 작업 내용을 조금 더 자세히 적어 주세요.")
    else:
        levels = [r["판정"] for r in rows]
        risk_bar(levels.count("상"), levels.count("중"), levels.count("하"))
        to_check = [r for r in rows if r.get("현장 확인 대상")]
        if to_check:
            # 맨 위 "현장에서 확인해 주세요" 목록 (#58 B안)
            with st.container(border=True):
                st.markdown(f"**현장에서 한 번 더 봐 주세요 ({len(to_check)}건)**")
                st.caption(
                    "사진이나 글로는 안전조치가 있는지 알 수 없었던 큰 위험이에요. 현장에서 보고 답하면 판정이 바로 바뀌어요. "
                    "답하지 않으면 높음(상)과 '확인 필요'로 남아요."
                )

                def save_answer(number: int, key: str) -> None:
                    field_answers()[number] = st.session_state.get(key) or ""

                for r in to_check:
                    key = f"현장확인_{generation}_{r['번호']}"
                    st.markdown(f"**{r['번호']}번** · {r['확인 질문'] or r['내용']}")
                    if r.get("확인 위치"):
                        st.caption(f"확인 위치: {r['확인 위치']} · 위험요인: {r['내용']}")
                    else:
                        st.caption(f"위험요인: {r['내용']}")
                    saved = field_answers().get(r["번호"])
                    st.segmented_control(  # 화면 글자만 바꾸고 저장 값은 있음/없음/모름 그대로 (키트 03 문서 A절 ②)
                        f"{r['번호']}번 현장 확인 답",
                        FC.ANSWERS,
                        default=saved if saved in FC.ANSWERS else None,
                        format_func=lambda v: {"있음": "있어요", "없음": "없어요", "모름": "모르겠어요"}[v],
                        width="stretch",
                        key=key,
                        label_visibility="collapsed",
                        on_change=save_answer,
                        args=(r["번호"], key),
                    )
            if any(r.get("관련체크리스트_id") for r in rows):
                st.caption("4단계에서 점검한 항목은 그 결과로 안전조치 상태를 정해요 (적합 → 잘 되어 있음, 부적합 → 불충분).")
        elif any(r.get("관련체크리스트_id") for r in rows):
            st.caption("4단계에서 점검한 항목은 그 결과로 안전조치 상태를 정해요 (적합 → 잘 되어 있음, 부적합 → 불충분).")

        table_area = st.container()  # 고친 내용이 위 표에 바로 보이게, 표 자리를 먼저 잡아 둔다

        st.markdown("**판정 고치기**")
        st.caption(
            "AI가 고른 안전조치 상태나 다치면이 현장과 다르면 칸을 눌러 고르세요. 위험성이 표에 따라 바로 바뀌어요. "
            "고쳤다면 '고친 이유'도 한 줄 적어 주세요 (보고서의 판단 이유 뒤에 붙어요)."
        )
        # 고친 값은 따로 적어 둔다: 다른 단계에 갔다 오면 표 칸이 처음 값으로 돌아가서, 그때 다시 채워 넣는다
        saved_edits = st.session_state.setdefault("위험평가_고친값", {})
        editor_key = f"위험평가_고치기_{generation}"
        edited = st.data_editor(
            pd.DataFrame(
                [
                    {
                        "번호": r["번호"],
                        "안전조치 상태": r["안전조치 상태"],
                        "다치면": r["다치면"],
                        "개선 후 안전조치 상태": r["개선 후 안전조치 상태"],
                        "고친 이유": "",
                        "유해·위험요인": r["내용"],
                        **saved_edits.get(r["번호"], {}),
                    }
                    for r in rows
                ]
            ),
            column_config={
                "번호": st.column_config.NumberColumn(disabled=True, width=40),
                "안전조치 상태": st.column_config.SelectboxColumn(options=J.SAFETY_STATES, required=True, width=110),
                "다치면": st.column_config.SelectboxColumn(options=J.SEVERITIES, required=True, width=100),
                "개선 후 안전조치 상태": st.column_config.SelectboxColumn(
                    "개선 후 상태", options=J.SAFETY_STATES, required=True, width=110,
                    help="감소대책을 하면 안전조치 상태가 어떻게 되는지",
                ),
                "고친 이유": st.column_config.TextColumn(width=160, help="판정을 고쳤다면 이유를 한 줄로"),
                "유해·위험요인": st.column_config.TextColumn(disabled=True, width=260),
            },
            hide_index=True,
            width="stretch",
            num_rows="fixed",
            key=editor_key,
        )
        for index, change in (st.session_state.get(editor_key) or {}).get("edited_rows", {}).items():
            saved_edits.setdefault(rows[int(index)]["번호"], {}).update(change)
        final_rows = apply_edits(rows, edited)
        # 6단계 보고서로 넘길 때는 약속한 칸만 (화면용 표시 칸 '판단 이유 고침'은 뺀다)
        st.session_state["위험평가"] = {
            **original,
            "위험요인": [{field: row.get(field) for field in RESULT_FIELDS} for row in final_rows],
        }

        with table_area:
            # 약속한 칸 중 화면용 칸만 골라서, 판정에 색을 넣은 표로 보여준다
            st.html(render_result_table(final_rows))
            st.caption(
                "높음(상)은 허용 불가로 바로 개선, 중간(중)은 허용 불가로 7일 이내 개선, "
                "낮음(하)은 허용 가능이에요. 위험성은 안전조치 상태와 다치면으로 정해요 (3단계 판단법)."
            )
            with st.expander("판정 기준 표 보기"):
                st.table(
                    pd.DataFrame(
                        {sev: [J.display_name(J.MATRIX[state][sev]) for state in J.SAFETY_STATES] for sev in J.SEVERITIES},
                        index=pd.Index(J.SAFETY_STATES, name="안전조치 \\ 다치면"),
                    )
                )
                st.caption("출처: 고용노동부 「새로운 위험성평가 안내서」(2023) 3단계 판단법, 우리 팀 판정 기준")
            with st.expander("자세히 보기 (보고서에 들어갈 칸)"):
                detail = pd.DataFrame(final_rows).drop(
                    columns=["관련체크리스트_id", "판단 이유 고침", "현장 확인 대상", "확인 질문", "확인 위치"], errors="ignore"
                )
                detail["관련체크리스트"] = detail["관련체크리스트"].map(lambda ns: ", ".join(f"{n}번" for n in ns or []))
                detail["확인 필요"] = detail["확인 필요"].map(lambda v: "확인 필요" if v else "")
                for col in ["판정", "AI 원안 위험성", "개선 후 위험성"]:
                    detail[col] = detail[col].map(J.display_name)
                st.dataframe(detail, hide_index=True, width="stretch")

        if bottom_button("다음: 보고서 다운로드"):
            st.switch_page("pages/6_보고서다운로드.py")

# 맨 아래 안내 문구
st.divider()
st.caption("AI 결과는 참고용입니다. 최종 판단은 사업주와 안전 전문가의 확인이 필요합니다.")
