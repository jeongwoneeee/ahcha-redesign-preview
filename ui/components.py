"""새 디자인 부품 모음 (docs/redesign/docs/04_디자인_시스템.md)

화면 파일에서 이렇게 쓴다:

    from ui.components import page_title, progress, band, rows, row, risk_text, bottom_button

    page_title("어떤 작업을 평가할까요?", "평소 하는 작업을 모두 골라 주세요")
    rows([
        row("사다리 위 조명 교체", sub="담당 반장 · 12월 5일까지", right=risk_text("높음"), hazard="떨어짐"),
        row("젖은 바닥 청소", right=risk_text("중간"), hazard="넘어짐"),
    ])
    band()
    if bottom_button("다음"):
        ...

app.py 에서는 st.set_page_config(...) 바로 다음에 inject_css() 를 한 번 부른다.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

_CSS_PATH = Path(__file__).with_name("style.css")

# 설정/재해유형.json 의 20개 이름 → (Material Symbols 아이콘, 목록에 쓰는 짧은 이름)
HAZARD_ICONS: dict[str, tuple[str, str]] = {
    "떨어짐": ("falling", "떨어짐"),
    "넘어짐": ("directions_walk", "넘어짐"),
    "물체에 맞음": ("package_2", "맞음"),
    "부딪힘": ("forklift", "부딪힘"),
    "깔림·뒤집힘": ("weight", "깔림"),
    "무너짐": ("destruction", "무너짐"),
    "끼임": ("precision_manufacturing", "끼임"),
    "절단·베임·찔림": ("content_cut", "베임"),
    "감전": ("electric_bolt", "감전"),
    "화재": ("local_fire_department", "화재"),
    "폭발·파열": ("brightness_alert", "폭발"),
    "화학물질 누출·접촉": ("science", "화학물질"),
    "이상온도 접촉": ("thermostat", "고온·저온"),
    "산소결핍": ("air", "산소결핍"),
    "불균형 및 무리한 동작": ("accessibility_new", "무리한 동작"),
    "사업장 내 교통사고": ("local_shipping", "교통사고"),
    "동물상해": ("pets", "동물"),
    "근골격계질환": ("back_hand", "근골격계"),
    "온열·한랭질환": ("device_thermostat", "온열·한랭"),
    "기타": ("warning", "기타"),
}

RISK_CLASS = {"높음": "ra-risk-high", "중간": "ra-risk-mid", "낮음": "ra-risk-low"}
RISK_COLOR = {"높음": "#D92D20", "중간": "#F79009", "낮음": "#D1D6DB"}


def inject_css() -> None:
    """style.css 를 화면에 넣는다. app.py 에서 한 번만 부른다."""
    css = _CSS_PATH.read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")


def wide_page() -> None:
    """데스크톱 관리 화면처럼 넓게 쓸 화면에서 부른다."""
    st.html(
        "<style>.block-container, [data-testid='stMainBlockContainer'] { max-width: 1200px; }"
        " .ra-band { margin-left: 0; margin-right: 0; } .ra-list { margin: 0; }</style>"
    )


# ---------- 제목·진행 ----------

def page_title(title: str, lead: str | None = None) -> None:
    """화면 맨 위 큰 질문형 제목과 (있으면) 한 줄 설명."""
    st.html(f"<h1>{escape(title)}</h1>" + (f"<p class='ra-lead'>{escape(lead)}</p>" if lead else ""))


def progress(current: int, total: int) -> None:
    """'5/7' 과 2px 진행선."""
    pct = 0 if total <= 0 else max(0, min(100, round(current / total * 100)))
    st.html(
        f"<div class='ra-progress'><span class='ra-progress-num'>{current}/{total}</span>"
        f"<div class='ra-progress-line'><span style='width:{pct}%'></span></div></div>"
    )


def band() -> None:
    """구역 사이 10px 회색 띠 (카드 대신 쓴다)."""
    st.html("<div class='ra-band'></div>")


def section(title: str, right: str | None = None) -> None:
    """구역 제목. right 는 오른쪽 작은 글(예: '3개')."""
    r = f"<span style='font-size:14px;color:#6B7684;font-weight:400'>{escape(right)}</span>" if right else ""
    st.html(f"<h2 style='display:flex;justify-content:space-between;align-items:baseline'>{escape(title)}{r}</h2>")


# ---------- 작은 표시 ----------

def icon(name: str, size: int = 20, color: str = "#4E5968") -> str:
    return f"<span class='material-symbols-rounded' aria-hidden='true' style='font-size:{size}px;color:{color}'>{escape(name)}</span>"


def hazard_icon(hazard_type: str) -> str:
    """위험 종류 아이콘 22px + 11px 이름. 모르는 이름이면 '기타'."""
    name, label = HAZARD_ICONS.get(hazard_type, HAZARD_ICONS["기타"])
    return (
        f"<span class='ra-haz' title='{escape(hazard_type)}'>{icon(name, 22)}"
        f"<span class='ra-haz-label'>{escape(label)}</span></span>"
    )


def risk_text(level: str) -> str:
    """위험성 글자: 높음(빨강 굵게) / 중간(주황) / 낮음(회색). 배지 아님."""
    cls = RISK_CLASS.get(level, "ra-risk-low")
    return f"<span class='{cls}'>{escape(level)}</span>"


def risk_dot(level: str) -> str:
    return f"<span class='ra-dot' style='background:{RISK_COLOR.get(level, '#D1D6DB')}'></span>"


def ai_tag(label: str = "AI 제안") -> str:
    """AI가 만든 것 옆 작은 표시: 'AI 제안', 'AI 추천', 'AI 번역', 'AI 확인'."""
    return f"<span class='ra-ai'>{icon('auto_awesome', 14, '#2B63D9')}{escape(label)}</span>"


def human_tag(reason: str | None = None) -> str:
    """사람이 판정을 바꿨을 때."""
    tail = f" · {escape(reason)}" if reason else ""
    return f"<span class='ra-human'>사람이 고침{tail}</span>"


def notice(text: str) -> None:
    """주의 띠: '현장에서 한 번 더 봐 주세요', 빈 칸 알림 등."""
    st.html(f"<div class='ra-notice'>{escape(text)}</div>")


def risk_bar(high: int, mid: int, low: int) -> None:
    """높음·중간·낮음 개수를 막대 하나로. 색 상자 통계 대신 쓴다."""
    total = high + mid + low
    if total == 0:
        return
    parts = "".join(
        f"<span style='width:{n / total * 100:.1f}%;background:{RISK_COLOR[k]}'></span>"
        for k, n in (("높음", high), ("중간", mid), ("낮음", low)) if n
    )
    legend = " &nbsp; ".join(
        f"{risk_dot(k)}{k} {n}" for k, n in (("높음", high), ("중간", mid), ("낮음", low))
    )
    st.html(f"<div class='ra-bar'>{parts}</div><div style='font-size:13px;color:#4E5968'>{legend}</div>")


# ---------- 목록 ----------

def row(
    title: str,
    sub: str | None = None,
    right: str | None = None,
    hazard: str | None = None,
    left_icon: str | None = None,
    href: str | None = None,
) -> str:
    """목록 줄 하나의 HTML. rows([...]) 에 넣어 그린다.

    right 는 HTML 을 그대로 넣는다(risk_text 등). title·sub 는 글자로 처리한다.
    href 를 주면 줄 전체가 링크가 된다(같은 앱 안 주소, 예: '/actions?id=3').
    """
    lead = hazard_icon(hazard) if hazard else (icon(left_icon, 22) if left_icon else "")
    sub_html = f"<div class='ra-row-sub'>{escape(sub)}</div>" if sub else ""
    right_html = f"<div class='ra-row-right'>{right}</div>" if right else ""
    inner = (
        f"{lead}<div class='ra-row-main'><div class='ra-row-title'>{escape(title)}</div>{sub_html}</div>{right_html}"
    )
    if href:
        return f"<a class='ra-row' href='{escape(href)}' target='_self'>{inner}</a>"
    return f"<div class='ra-row'>{inner}</div>"


def rows(items: list[str]) -> None:
    """row() 로 만든 줄들을 한 목록으로 그린다."""
    st.html("<div class='ra-list'>" + "".join(items) + "</div>")


# ---------- 버튼·메뉴 ----------

def bottom_button(label: str, key: str = "ra_bottom_btn", disabled: bool = False, help: str | None = None) -> bool:
    """화면 아래에 붙는 큰 파란 버튼. 한 화면에 하나만 쓴다."""
    with st.container(key="ra_bottom"):
        return st.button(label, key=key, type="primary", use_container_width=True, disabled=disabled, help=help)


def tab_bar(pages: list[tuple[str, str, str]]) -> None:
    """아래 탭 메뉴. pages = [(페이지 파일 또는 st.Page, 이름, 아이콘), ...]

    예) tab_bar([("pages/home.py", "홈", "home"), ("pages/assess.py", "평가", "assignment"),
                 ("pages/actions.py", "조치", "build"), ("pages/records.py", "기록", "folder_open")])
    아래 고정 버튼(bottom_button)이 있는 화면에서는 부르지 않는다(겹침).
    """
    with st.container(key="ra_tabbar"):
        cols = st.columns(len(pages))
        for col, (page, label, icon_name) in zip(cols, pages):
            with col:
                st.page_link(page, label=label, icon=f":material/{icon_name}:")


# ---------- 앱 틀 (app.py 메뉴와 같이 쓴다) ----------

STEPS = [
    ("pages/1_사업장정보.py", "사업장 정보"),
    ("pages/2_관련법령.py", "관련 법령"),
    ("pages/3_체크리스트만들기.py", "체크리스트 만들기"),
    ("pages/4_체크리스트점검.py", "현장 점검"),
    ("pages/5_현장위험평가.py", "판정"),
    ("pages/6_보고서다운로드.py", "보고서"),
]

TABS = [
    ("pages/0_홈.py", "홈", "home"),
    ("pages/1_사업장정보.py", "평가", "assignment"),
    ("pages/8_조치.py", "조치", "build"),
    ("pages/11_기록.py", "기록", "folder_open"),
]


def step_header(step: int, title: str, lead: str | None = None) -> None:
    """평가 단계 화면 맨 위: 뒤로(홈) · 단계 이름 · 'n/6' + 진행선 + 큰 질문형 제목.

    오른쪽 '단계' 버튼으로 홈과 1~6단계 어디로든 바로 갈 수 있다 (회귀 체크리스트 3번).
    """
    with st.container(key="ra_stephead"):
        left, mid, right = st.columns([1, 4, 1.4], vertical_alignment="center")
        left.page_link("pages/0_홈.py", label="홈", icon=":material/arrow_back_ios:")
        mid.html(f"<div class='ra-stephead-title'>{escape(STEPS[step - 1][1])}</div>")
        with right.popover("단계", use_container_width=True):
            st.page_link("pages/0_홈.py", label="홈", icon=":material/home:")
            for i, (page, label) in enumerate(STEPS, start=1):
                st.page_link(page, label=f"{i} {label}", icon=":material/check_small:" if i < step else None)
    progress(step, 6)
    page_title(title, lead)


def sub_header(title: str, back: str = "pages/0_홈.py", back_label: str = "홈") -> None:
    """단계 밖 화면(조치·TBM·기록 등) 맨 위 뒤로 가기 줄."""
    with st.container(key="ra_stephead"):
        left, mid, right = st.columns([1.4, 4, 1.4], vertical_alignment="center")
        left.page_link(back, label=back_label, icon=":material/arrow_back_ios:")
        mid.html(f"<div class='ra-stephead-title'>{escape(title)}</div>")


def main_tabs() -> None:
    """홈·조치·기록 화면 아래 탭 메뉴 (아래 고정 버튼이 없는 화면에서만)."""
    tab_bar(TABS)


def note(text: str) -> None:
    """맨 아래 회색 안내 (참고용 초안 등)."""
    st.html(f"<p class='ra-foot'>{escape(text)}</p>")
