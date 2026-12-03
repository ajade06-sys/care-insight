"""케어인사이트 FastAPI 서버  —  실행: uvicorn backend.main:app --reload"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI, HTTPException, Query  # noqa: E402

import core  # noqa: E402

app = FastAPI(title="케어인사이트 API", description="서울시 장기요양 수요·공급 비교")


def run(func, *args):
    try:
        return func(*args)
    except ValueError as e:  # 잘못된 입력 → 서버는 멈추지 않고 안내 메시지 반환
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/")
def health():
    return {"status": "ok", "message": "케어인사이트 API 서버가 실행 중입니다."}


@app.get("/districts")
def get_districts():
    return {"districts": core.districts(), "services": core.SERVICES}


@app.get("/indicator")
def get_indicator(gu: str = Query(..., description="자치구, 예: 종로구"),
                  service: str = Query(..., description="방문요양 또는 방문간호")):
    return run(core.indicator, gu, service)


@app.get("/ranking")
def get_ranking(service: str = Query(..., description="방문요양 또는 방문간호")):
    return run(core.ranking, service)


@app.get("/institutions")
def get_institutions(gu: str = Query(...), service: str = Query(...)):
    return run(core.institutions, gu, service)
