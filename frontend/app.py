"""케어인사이트 Streamlit 화면  —  실행: streamlit run frontend/app.py"""
import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import core  # noqa: E402  (서버가 꺼져 있을 때 샘플 데이터로 직접 계산)

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
LOCAL = {"/indicator": core.indicator, "/ranking": core.ranking, "/institutions": core.institutions}

st.set_page_config(page_title="케어인사이트", page_icon="🏠", layout="wide")


def call(path: str, **params):
    """FastAPI를 호출하고, 서버에 연결할 수 없으면 샘플 데이터로 대신 계산한다."""
    try:
        r = requests.get(API_URL + path, params=params, timeout=5)
    except requests.RequestException:
        st.session_state["mode"] = "sample"
        try:
            return LOCAL[path](*params.values())
        except ValueError as e:
            st.error(str(e))
            st.stop()
    if r.status_code == 400:
        st.error(r.json().get("detail", "입력값을 확인해 주세요."))
        st.stop()
    r.raise_for_status()
    st.session_state["mode"] = "server"
    return r.json()


def fmt(v, unit=""):
    return "계산 불가" if v is None else f"{v:,}{unit}"


# ---------------- 사이드바: 입력 ----------------
st.sidebar.header("조회 조건")
gu = st.sidebar.selectbox("자치구", core.districts())
service = st.sidebar.radio("서비스 유형", core.SERVICES, horizontal=True)
compare = st.sidebar.multiselect("비교할 자치구", [g for g in core.districts() if g != gu], max_selections=5)

ind = call("/indicator", gu=gu, service=service)
rk = call("/ranking", service=service)
inst = call("/institutions", gu=gu, service=service)

if st.session_state.get("mode") == "server":
    st.sidebar.success(f"FastAPI 서버 연결됨\n\n{API_URL}")
else:
    st.sidebar.warning("서버에 연결할 수 없어 data/sample 샘플 데이터로 표시 중입니다.")

# ---------------- 제목 ----------------
st.title("🏠 케어인사이트")
st.caption("서울시 장기요양서비스 수요·공급 비교 — 신규 돌봄서비스 입지 후보 탐색용 참고자료")

# ---------------- 주요 지표 ----------------
st.subheader(f"{gu} · {service}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("65세 이상 인정자 (2025)", fmt(ind["recognized_2025"], "명"))
c2.metric("기관 수 (2025 KOSIS)", fmt(ind["institutions_2025"], "개"))
c3.metric("인정자 1,000명당 기관 수", fmt(ind["per_1000_2025"], "개"),
          delta=None if ind["diff_vs_seoul"] is None else f"{ind['diff_vs_seoul']:+.2f} (서울 {ind['seoul_per_1000_2025']})")
c4.metric("기관 수 (2026 API)", fmt(ind["institutions_api_2026"], "개"),
          delta=f"{ind['change_2025_2026']:+d} (2025 대비)")
st.caption(f"서울 25개 구 중 {ind['rank']}위 (1,000명당 기관 수가 많은 순) · "
           f"계산: {ind['institutions_2025']} ÷ {ind['recognized_2025']:,} × 1,000 = {fmt(ind['per_1000_2025'])}")

tab1, tab2, tab3 = st.tabs(["📊 자치구 비교", "🔄 2025 → 2026 변화 (API 결합)", "📋 API 기관 목록"])

COLS = {"rank": "순위", "gu": "자치구", "recognized_2025": "인정자(2025)",
        "institutions_2025": "기관 수(2025)", "per_1000_2025": "1,000명당",
        "institutions_api_2026": "기관 수(2026 API)", "change_2025_2026": "차이"}
table = pd.DataFrame(rk["items"])
seoul = rk["seoul"]

# ---------------- 탭1: 비교표·그래프 ----------------
with tab1:
    chart_df = table.assign(구분=table["gu"].map(
        lambda g: "선택 자치구" if g == gu else ("비교 자치구" if g in compare else "기타")))
    bars = alt.Chart(chart_df).mark_bar().encode(
        x=alt.X("gu:N", sort="-y", title=None),
        y=alt.Y("per_1000_2025:Q", title="인정자 1,000명당 기관 수"),
        color=alt.Color("구분:N", scale=alt.Scale(domain=["선택 자치구", "비교 자치구", "기타"],
                                                range=["#e4572e", "#f3a712", "#a9b4c2"]),
                        legend=alt.Legend(orient="top")),
        tooltip=["gu", "recognized_2025", "institutions_2025", "per_1000_2025", "rank"])
    rule = alt.Chart(pd.DataFrame({"y": [seoul["per_1000_2025"]]})).mark_rule(
        strokeDash=[6, 4], color="black").encode(y="y:Q")
    st.altair_chart(bars + rule, use_container_width=True)
    st.caption(f"점선 = 서울시 전체 {seoul['per_1000_2025']}개 (전체 기관 수 ÷ 전체 인정자 × 1,000, 자치구 단순평균 아님)")

    if compare:
        st.markdown("**선택·비교 자치구**")
        sel = table[table["gu"].isin([gu, *compare])]
        st.dataframe(pd.concat([sel, pd.DataFrame([seoul])]).drop(columns=["service"], errors="ignore")
                     .rename(columns=COLS),
                     hide_index=True, use_container_width=True)

    st.markdown("**25개 자치구 전체 (1,000명당 기관 수 순)**")
    st.dataframe(table[["rank", "gu", "recognized_2025", "institutions_2025", "per_1000_2025"]]
                 .rename(columns=COLS), hide_index=True, use_container_width=True)

# ---------------- 탭2: API 결합 ----------------
with tab2:
    st.info(rk["note"])
    chg = table[["gu", "institutions_2025", "institutions_api_2026", "change_2025_2026"]] \
        .sort_values("change_2025_2026", ascending=False).rename(columns=COLS)
    st.dataframe(chg, hide_index=True, use_container_width=True)
    st.caption(f"서울시 전체: 2025년 {seoul['institutions_2025']:,}개 → 2026년 API {seoul['institutions_api_2026']:,}개 "
               f"({seoul['change_2025_2026']:+d})")

# ---------------- 탭3: 기관 목록 ----------------
with tab3:
    st.caption(inst["source"])
    if inst["count"] == 0:
        st.warning("해당 조건의 조회 결과가 없습니다.")
    else:
        st.write(f"{gu} {service} 기관 **{inst['count']}곳**")
        st.dataframe(pd.DataFrame(inst["items"]).rename(columns={
            "name": "기관명", "inst_code": "기관기호", "type_code": "기관유형코드", "designated_date": "지정일자"}),
            hide_index=True, use_container_width=True)

st.divider()
st.caption("출처: KOSIS 장기요양 등급별·자격별 판정 현황(2025), KOSIS 급여종류별 장기요양기관 현황(2025), "
           "국민건강보험공단 장기요양기관 검색 API(2026-11-19 수집). "
           "인정자 수는 실제 이용자 수와 다르며, 기관 수만으로 정원·인력·접근성·사업성을 판단할 수 없습니다.")
