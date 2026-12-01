"""근로자 제보 관리 (새 디자인 V2DWorker, 키트 03 문서 C절)

근로자가 QR로 보낸 제보를 보고: 평가에 넣기 / 조치로 바로 만들기 / 보관.
아차사고 제보는 평가에 넣으면 근로자 청취(아차사고 예)로 들어가 다음 판정에 꼭 들어간다 (기존 청취 규칙과 같은 취지).
"""

from datetime import timedelta

import qrcode
import io
import streamlit as st

import store
from ai import interview as IV
from ui.components import band, main_tabs, note, page_title, row, rows, section

ss = st.session_state
page_title("근로자 제보")
reports = store.rows("제보")
new_tab, done_tab = st.tabs([f"새 제보 {sum(r['상태'] == '새것' for r in reports)}",
                             f"처리한 것 {sum(r['상태'] != '새것' for r in reports)}"])

with new_tab:
    fresh = [r for r in reports if r["상태"] == "새것"]
    if not fresh:
        st.caption("새 제보가 없어요. 아래 QR을 현장에 붙여 두면 근로자가 이름 없이 알려줄 수 있어요.")
    for r in reversed(fresh):
        title = f"{r['종류']} · {'아차사고 · ' if r['아차사고'] else ''}{r['만든때'][5:16].replace('T', ' ')}"
        with st.expander(title, expanded=True):
            if r.get("사진"):
                st.image(r["사진"], width=240)
            st.write(r.get("설명") or "(설명 없음)")
            st.caption(f"언어: {r.get('언어', '한국어')} · 이름 없음")
            a, b, c = st.columns(3)
            if a.button("평가에 넣기", key=f"제보_평가_{r['id']}", type="primary", use_container_width=True):
                record = {"기록번호": "", "직군": "근로자 제보", "면담일": store.today().isoformat(),
                          "경험담": r.get("설명") or f"{r['종류']} 위험 제보 (사진)",
                          "근로자 의견": "", "평가자 의견": "", "아차사고": IV.YES if r["아차사고"] else IV.NO}
                ss["청취"] = IV.clean([*(ss.get("청취") or []), record])
                store.update("제보", r["id"], {"상태": "평가에 넣음"})
                st.toast("근로자 청취로 넣었어요. 다음 판정에 들어가요.")
                st.rerun()
            if b.button("조치로", key=f"제보_조치_{r['id']}", use_container_width=True):
                store.add("조치", {"평가id": None, "번호": None, "재해유형": r["종류"], "작업": "",
                                   "조치": r.get("설명") or f"{r['종류']} 위험 고치기", "내용": "근로자 제보",
                                   "판정": "중", "다치면": "휴업", "담당": "",
                                   "기한": (store.today() + timedelta(days=7)).isoformat(), "상태": "해야함"})
                store.update("제보", r["id"], {"상태": "조치로"})
                st.rerun()
            if c.button("보관", key=f"제보_보관_{r['id']}", use_container_width=True):
                store.update("제보", r["id"], {"상태": "보관"})
                st.rerun()
            if r["아차사고"]:
                st.caption("아차사고는 평가에 꼭 넣어 주세요.")

with done_tab:
    done = [r for r in reports if r["상태"] != "새것"]
    if done:
        rows([row(r.get("설명") or r["종류"], sub=f"{r['만든때'][:10]} · {r['종류']}", right=r["상태"], hazard=r["종류"])
              for r in reversed(done)])
    else:
        st.caption("처리한 제보가 없어요.")

band()
section("현장에 붙일 QR")
parts = (st.context.url or "").split("/")
worker_url = (f"{parts[0]}//{parts[2]}" if len(parts) > 2 else "") + f"/?site={store.site_code()}&view=report"
buf = io.BytesIO()
qrcode.make(worker_url).save(buf, format="PNG")
st.image(buf.getvalue(), width=160, caption="위험한 곳을 봤나요? 찍어서 알려 주세요")
st.caption(worker_url)
note("제보는 이름 없이 받아요. 사진에 얼굴이 보이면 보관하기 전에 지워 주세요.")
main_tabs()
