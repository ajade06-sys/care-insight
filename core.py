"""데이터 읽기와 지표 계산 (FastAPI 서버와 Streamlit 화면이 함께 사용)"""
from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / "data" / "sample"
SERVICES = ["방문요양", "방문간호"]
NOTE = "2025 KOSIS와 2026 API(2026-11-19 수집)는 기준 시점·집계 범위가 달라 차이는 단순 비교입니다."


@lru_cache
def load_indicator() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "indicator_2025_2026.csv", dtype={"sigungu_code": str})


@lru_cache
def load_institutions() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "institutions_api_2026.csv",
                       dtype={"inst_code": str, "designated_date": str})


def districts() -> list[str]:
    return load_indicator()["gu"].drop_duplicates().tolist()


def per_1000(count, recognized):
    """인정자 1,000명당 기관 수. 인정자가 0이면 계산 불가(None)."""
    if not recognized:
        return None
    return round(count / recognized * 1000, 2)


def check(gu=None, service=None):
    if service is not None and service not in SERVICES:
        raise ValueError(f"서비스 유형은 {', '.join(SERVICES)} 중 하나여야 합니다. (입력값: {service})")
    if gu is not None and gu not in districts():
        raise ValueError(f"서울시 25개 자치구 이름이 아닙니다. (입력값: {gu})")


def seoul_total(service: str) -> dict:
    check(service=service)
    df = load_indicator()
    df = df[df["service"] == service]
    rec, inst, api = int(df["recognized_2025"].sum()), int(df["kosis_2025"].sum()), int(df["api_2026"].sum())
    return {"gu": "서울시 전체", "service": service, "recognized_2025": rec,
            "institutions_2025": inst, "per_1000_2025": per_1000(inst, rec),
            "institutions_api_2026": api, "change_2025_2026": api - inst}


def ranking(service: str) -> dict:
    check(service=service)
    df = load_indicator()
    df = df[df["service"] == service]
    items = []
    for r in df.itertuples():
        items.append({"gu": r.gu, "recognized_2025": int(r.recognized_2025),
                      "institutions_2025": int(r.kosis_2025),
                      "per_1000_2025": per_1000(r.kosis_2025, r.recognized_2025),
                      "institutions_api_2026": int(r.api_2026),
                      "change_2025_2026": int(r.api_2026 - r.kosis_2025)})
    # 지표 높은 순 정렬 (계산 불가는 맨 뒤)
    items.sort(key=lambda x: (x["per_1000_2025"] is None, -(x["per_1000_2025"] or 0)))
    for i, it in enumerate(items, 1):
        it["rank"] = i
    return {"service": service, "base_year": 2025, "seoul": seoul_total(service),
            "items": items, "note": NOTE}


def indicator(gu: str, service: str) -> dict:
    check(gu, service)
    rk = ranking(service)
    row = next(it for it in rk["items"] if it["gu"] == gu)
    seoul = rk["seoul"]["per_1000_2025"]
    diff = None if row["per_1000_2025"] is None else round(row["per_1000_2025"] - seoul, 2)
    return {**row, "service": service, "seoul_per_1000_2025": seoul,
            "diff_vs_seoul": diff, "total": len(rk["items"]), "note": NOTE}


def institutions(gu: str, service: str) -> dict:
    check(gu, service)
    df = load_institutions()
    df = df[(df["gu"] == gu) & (df["service"] == service)]
    items = df[["name", "inst_code", "type_code", "designated_date"]].to_dict("records")
    return {"gu": gu, "service": service, "source": "국민건강보험공단 장기요양기관 API (2026-11-19 수집)",
            "count": len(items), "items": items}
