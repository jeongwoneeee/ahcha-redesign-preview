"""4단계: 체크리스트 점검 화면 (③ 화면)

3단계에서 저장한 st.session_state["체크리스트"]를 꺼내 항목마다 보여주고,
현장에서 확인한 결과를 고르게 한다. 항목 고치기·지우기·추가는 3단계에서 한다.
3단계를 아직 안 했으면 예시 체크리스트(ai/예시/체험예시.json)로 볼 수 있다.
형식은 기능설계메모 v2의 데이터 약속을 따른다:
    [{"번호": 1, "항목": "...", "근거": "...", "출처": "AI생성", "결과": "", "메모": ""}, ...]

만든 것 (이슈 #16, #58):
    - 항목마다 적합·부적합·해당없음 선택과 메모 → 각 항목의 "결과", "메모" 칸에 저장
      (아직 고르지 않은 항목은 "결과"가 빈칸 "")
이 결과는 ② AI가 5단계 판정에 연결한다 (#58).
"""

import html

import streamlit as st

from ai.examples import load_example
from pages.checklist_editor import SOURCE_OWN, reset_editor_state

MAX_MEMO_LENGTH = 200
RESULTS = ["적합", "부적합", "해당없음"]  # 기능설계메모 v2 약속: 결과는 이 셋 중 하나
UNKNOWN = "모름"  # 화면에서만 쓰는 값 ("모르겠어요"). 체크리스트에는 빈칸으로 저장한다


def use_example() -> None:
    """AI 없이 예시 사업장과 예시 체크리스트를 넣는다 (3단계의 예시로 체험하기와 같은 값)."""
    example = load_example()
    st.session_state["사업장"] = example["사업장"]
    st.session_state["체크리스트"] = example["체크리스트"]
    st.session_state["체크리스트_사업장"] = dict(st.session_state["사업장"])
    st.session_state["체크리스트_예시"] = True
    reset_editor_state()


from ui.components import step_header, bottom_button, note  # 새 디자인 (docs/redesign)
step_header(4, "현장을 돌며 하나씩 확인해 주세요", "안전조치가 있으면 있어요, 없으면 없어요를 골라요. 이 결과는 5단계 판정에 쓰여요.")

checklist = st.session_state.get("체크리스트")

# 3단계를 아직 안 했으면 먼저 하게 안내한다
if checklist is None:
    st.info("먼저 3단계에서 체크리스트를 만들어 주세요.")
    st.page_link("pages/3_체크리스트만들기.py", label="3단계 체크리스트 만들기로 가기", icon=":material/arrow_forward:")
    if st.button("예시로 체험하기", help="가상의 제조업 사업장으로 미리 만든 체크리스트를 보여줘요."):
        use_example()
        st.rerun()
    st.stop()

# 3단계 편집에서 항목을 다 지운 경우
if not checklist:
    st.info("점검할 항목이 없어요. 3단계에서 항목을 넣어 주세요.")
    st.page_link("pages/3_체크리스트만들기.py", label="3단계 체크리스트 만들기로 가기", icon=":material/arrow_forward:")
    st.stop()

if st.session_state.get("체크리스트_예시"):
    st.info("예시 체크리스트예요. 가상의 제조업 사업장 결과를 보여줘요. 내 사업장으로 하려면 1단계부터 다시 입력해 주세요.")

site = st.session_state.get("사업장")
if site:
    st.caption(f"{site['업종']} · 근로자 {site['근로자수']}명 · 주요 작업: {', '.join(site['주요작업'])}")

# 새 디자인(V2Check): 한 화면에 항목 하나, 아래 이전·다음. 저장 값은 기존 그대로 (키트 03 문서 A절 ①)
#   있어요 → 적합 / 없어요 → 부적합 / 해당 없어요 → 해당없음 / 모르겠어요 → 비워 둠(= 점검 안 함)
SHOW = {"적합": "있어요", "부적합": "없어요", "해당없음": "해당 없어요", UNKNOWN: "모르겠어요"}
unknown = st.session_state.setdefault("점검_모름", [])  # '모르겠어요'를 고른 항목 (저장 값은 빈칸)
summary_area = st.empty()  # 몇 개 확인했는지 안내 자리 (항목을 그린 뒤 채움)

pos = min(max(st.session_state.get("점검_현재", 0), 0), len(checklist) - 1)
row = checklist[pos]
number = row["번호"]
item_key = f"{number}_{row['항목']}"
basis = row.get("근거") or "-"
source = "직접 추가" if row.get("출처") == SOURCE_OWN else "AI"

st.html(f"<div class='ra-row-sub' style='margin-top:8px'>항목 {number} / {len(checklist)} · 만든 곳: {source}</div>"
        f"<h2 style='font-size:22px;line-height:1.4;margin:6px 0 4px'>{html.escape(row['항목'])}</h2>")

# 점검 결과와 메모. 칸 이름(key)에 번호와 항목 글을 함께 넣어 다른 항목과 섞이지 않게 한다
saved_result = row.get("결과", "")
current = saved_result if saved_result in RESULTS else (UNKNOWN if item_key in unknown else None)
picked = st.segmented_control(
    f"{number}번 점검 결과",
    [*RESULTS, UNKNOWN],
    default=current,
    format_func=lambda v: SHOW[v],
    key=f"점검_결과_{number}_{row['항목']}",
    label_visibility="collapsed",
    width="stretch",
)
row["결과"] = picked if picked in RESULTS else ""
if picked == UNKNOWN and item_key not in unknown:
    unknown.append(item_key)
elif picked != UNKNOWN and item_key in unknown:
    unknown.remove(item_key)
HINT = {"적합": "안전조치가 되어 있다는 근거로 5단계 판정에 쓰여요.",
        "부적합": "없는 항목은 5단계 판정에서 안전조치 '불충분'으로 들어가요.",
        "해당없음": "우리 현장에 없는 작업이면 판정 근거에서 빠져요.",
        UNKNOWN: "확인하지 않은 항목으로 남겨 두고, 판정 화면에서 필요하면 다시 물어봐요."}
if picked:
    st.caption(HINT[picked])
memo = st.text_area(
    f"{number}번 메모",
    value=row.get("메모", ""),
    max_chars=MAX_MEMO_LENGTH,
    placeholder="메모 (부적합이면 무엇이 문제인지 적어 주세요)",
    key=f"점검_메모_{number}_{row['항목']}",
    height=80,
)
row["메모"] = memo.strip()
if row["결과"] == "부적합" and not row["메모"]:
    st.caption("부적합이면 무엇이 문제인지 메모를 남겨 주세요. 5단계 판정에 도움이 돼요.")
st.caption(f"근거 법령 · {basis}")

with st.container(key="ra_rownav"):
    prev_col, next_col = st.columns([1, 2])
    go_prev = prev_col.button("이전 항목", use_container_width=True, disabled=pos == 0)
    go_next = next_col.button("다음 항목", use_container_width=True, disabled=pos == len(checklist) - 1)
if go_prev or go_next:
    st.session_state["점검_현재"] = pos + (1 if go_next else -1)
    st.rerun()

with st.expander(f"전체 항목 {len(checklist)}개 보기"):
    st.caption("항목을 고치거나 더 넣으려면 3단계에서 \"항목 편집하기\"를 켜 주세요.")
    for i, r in enumerate(checklist):
        mark = SHOW.get(r.get("결과") or (UNKNOWN if f"{r['번호']}_{r['항목']}" in unknown else ""), "아직")
        if st.button(f"{r['번호']}. {r['항목']} · {mark}", key=f"점검_이동_{i}", type="tertiary"):
            st.session_state["점검_현재"] = i
            st.rerun()

# 몇 개 확인했는지 위쪽에 알려 준다
done = sum(1 for row in checklist if row.get("결과") in RESULTS)
bad = sum(1 for row in checklist if row.get("결과") == "부적합")
summary_area.html(f"<div class='ra-progress'><span class='ra-progress-num'>확인한 항목 {done} / {len(checklist)}개 · 부적합 {bad}개</span>"
                  f"<div class='ra-progress-line'><span style='width:{done / len(checklist) * 100:.0f}%'></span></div></div>")

if done == len(checklist):
    st.success(f"모든 항목을 확인했어요. 부적합 {bad}개는 다음 단계에서 위험 평가에 참고해요.")
else:
    st.info(f"아직 확인하지 않은 항목이 {len(checklist) - done}개 있어요. 나중에 다시 와서 이어서 해도 돼요.")
if bottom_button("다음: 현장 위험 평가"):
    st.switch_page("pages/5_현장위험평가.py")

note("AI 결과는 참고용 초안입니다. 최종 판단은 사업주와 안전 전문가가 확인해 주세요.")
