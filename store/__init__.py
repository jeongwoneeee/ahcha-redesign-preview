"""여러 화면·여러 사람이 같이 보는 기록 (키트 06 문서)

지금은 '메모리' 방식이다: 서버가 켜져 있는 동안 모든 접속자가 같은 기록을 본다.
관리자 휴대폰과 근로자 휴대폰이 같은 현장 코드로 같은 TBM·제보를 본다.
서버가 다시 시작되면 사라지므로, 기록 화면의 "작업 파일로 저장"으로 내려받아 둔다.
Supabase(키트 06 문서 추천)를 붙일 때는 이 파일 안만 바꾸고 화면 코드는 그대로 둔다.

현장 코드는 지금 예시 현장 DEMO01 하나만 쓴다 (로그인·관리자 비밀번호는 2단계 저장 작업에서).
"""

from __future__ import annotations

import copy
import json
import threading
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

KST = ZoneInfo("Asia/Seoul")
DEMO_SITE = "DEMO01"
STORE_KIND = "memory"

# 표 이름 (키트 06 문서의 표와 같은 뜻)
TABLES = ["평가기록", "조치", "TBM", "참석", "제보", "알림설정", "보낼알림", "공유기록"]

DEFAULT_NOTIFY = {
    "조치_하루전": True, "조치_기한지남": True, "조치_맡음": True,
    "근로자_평가일정": True, "근로자_평가결과": True, "근로자_오늘TBM": True,
    "나_새제보": True, "나_하루요약": False,
}


def now() -> datetime:
    return datetime.now(KST)


def today() -> date:
    return now().date()


def new_id() -> str:
    return uuid.uuid4().hex[:8]


@st.cache_resource
def _db() -> dict:
    """서버 전체가 같이 쓰는 저장 공간. {현장코드: {표이름: 목록 또는 dict}}"""
    return {"lock": threading.Lock(), "sites": {}}


def _site(code: str = DEMO_SITE) -> dict:
    db = _db()
    with db["lock"]:
        site = db["sites"].setdefault(code, {})
        for t in TABLES:
            site.setdefault(t, copy.deepcopy(DEFAULT_NOTIFY) if t == "알림설정" else [])
        return site


def site_code() -> str:
    """주소의 ?site= 값, 없으면 예시 현장"""
    code = str(st.query_params.get("site") or DEMO_SITE).strip().upper()
    return code[:12] or DEMO_SITE


def rows(table: str, code: str | None = None) -> list:
    return _site(code or site_code())[table]


def add(table: str, row: dict, code: str | None = None) -> dict:
    row = {"id": new_id(), "만든때": now().isoformat(timespec="minutes"), **row}
    site = _site(code or site_code())
    with _db()["lock"]:
        site[table].append(row)
    return row


def update(table: str, row_id: str, changes: dict, code: str | None = None) -> dict | None:
    site = _site(code or site_code())
    with _db()["lock"]:
        for r in site[table]:
            if r.get("id") == row_id:
                r.update(changes)
                return r
    return None


def notify_settings(code: str | None = None) -> dict:
    return _site(code or site_code())["알림설정"]


# ---------------- 보관 기한 (법 제36조 ⑤, 시행규칙 제37조의4: 대책 수립 완료 다음 날부터 3년) ----------------

def keep_until(plan_done: date) -> date:
    start = plan_done + timedelta(days=1)
    try:
        return start.replace(year=start.year + 3)
    except ValueError:  # 2월 29일
        return start.replace(year=start.year + 3, day=28)


# ---------------- 작업 파일로 저장 / 불러오기 (키트 06 문서 '임시 저장') ----------------

SESSION_KEYS = ["사업장", "청취", "체크리스트", "체크리스트_원본", "체크리스트_사업장", "체크리스트_예시",
                "위험평가_원본", "위험평가", "위험평가_예시", "현장확인_답", "위험평가_고친값", "평가_구분"]


def _default(o):
    if isinstance(o, (date, datetime)):
        return o.isoformat()
    if isinstance(o, bytes):
        return None  # 사진은 파일에 넣지 않는다
    raise TypeError(type(o).__name__)


def export_json(session: dict, code: str | None = None) -> bytes:
    data = {
        "형식": "위험성평가도우미 작업 파일 v1",
        "저장한때": now().isoformat(timespec="minutes"),
        "현장코드": code or site_code(),
        "작성중": {k: session.get(k) for k in SESSION_KEYS if k in session},
        "기록": {t: _site(code or site_code())[t] for t in TABLES},
    }
    return json.dumps(data, ensure_ascii=False, indent=1, default=_default).encode("utf-8")


def import_json(raw: bytes, session, code: str | None = None) -> str:
    data = json.loads(raw.decode("utf-8"))
    if data.get("형식") != "위험성평가도우미 작업 파일 v1":
        raise ValueError("이 앱에서 저장한 작업 파일이 아니에요.")
    for k, v in (data.get("작성중") or {}).items():
        if k in SESSION_KEYS:
            session[k] = v
    site = _site(code or site_code())
    with _db()["lock"]:
        for t in TABLES:
            if t in (data.get("기록") or {}):
                site[t] = data["기록"][t]
    return data.get("저장한때", "")
