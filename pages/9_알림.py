"""알림 설정 (새 디자인 V2Notify, 키트 03 문서 C절)

12/13 범위: 설정 저장 + "보낼 알림 목록"에서 문구 복사까지.
카카오톡 알림톡 자동 발송은 사업자 채널과 발송 대행 비용이 필요해서 로드맵으로 둔다 (키트 01 문서).
"""

import streamlit as st

import store
from ui.components import band, note, section, sub_header

sub_header("알림 설정", back="pages/8_조치.py", back_label="조치")
settings = store.notify_settings()

GROUPS = [
    ("조치 담당에게", [("조치_하루전", "기한 하루 전"), ("조치_기한지남", "기한이 지나면 매일"), ("조치_맡음", "조치를 맡게 되면")]),
    ("근로자에게", [("근로자_평가일정", "평가 일정"), ("근로자_평가결과", "평가 결과 (각자 언어로)"), ("근로자_오늘TBM", "오늘 TBM")]),
    ("나(관리자)에게", [("나_새제보", "새 근로자 제보"), ("나_하루요약", "하루 요약")]),
]
for title, items in GROUPS:
    section(title)
    for key, label in items:
        settings[key] = st.toggle(label, value=settings.get(key, False), key=f"알림_{key}")
    band()

section("보내는 방법")
st.caption("카카오톡(안 되면 문자)으로 보낼 예정이에요. 연락처가 없는 근로자는 현장 게시판의 QR로 봐요. "
           "지금은 자동으로 보내지 않고, 아래 문구를 복사해서 단톡방이나 문자로 보내요.")

band()
outbox = [m for m in store.rows("보낼알림") if not m.get("복사함")]
section("보낼 알림", f"{len(outbox)}개")
if not outbox:
    st.caption("보낼 알림이 없어요. 평가를 마치거나 TBM을 저장하면 여기에 생겨요.")
for m in outbox:
    st.caption(f"{m['받는사람']} · {m['만든때'][:16].replace('T', ' ')}")
    st.code(m["내용"], language=None, wrap_lines=True)
    if st.button("보냈어요", key=f"알림_보냄_{m['id']}"):
        store.update("보낼알림", m["id"], {"복사함": store.now().isoformat(timespec="minutes")})
        store.add("공유기록", {"방법": "전자", "내용": m["내용"][:40]})
        st.rerun()

note("근로자에게 알린 기록은 평가 결과를 알렸다는 증빙으로 남아요 (산업안전보건법 제36조 ④).")
