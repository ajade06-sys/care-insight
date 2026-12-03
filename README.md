# 케어인사이트 — 서울시 장기요양서비스 수요·공급 비교

서울시 25개 자치구의 **65세 이상 장기요양 인정자 수**와 **방문요양·방문간호 기관 수**를 결합해
인정자 1,000명당 기관 수를 비교하는 서비스입니다. 신규 돌봄서비스 개설을 검토하는 사업자가
입지 후보를 비교하는 참고자료로 쓰도록 만들었습니다. (AI개발환경의이해 기말 프로젝트, 팀 케어인사이트)

## 주요 기능
| 기능 | 설명 |
|---|---|
| 조회 | 자치구·서비스 유형을 고르면 인정자 수, 기관 수, 1,000명당 기관 수, 서울 전체와의 차이, 순위 표시 |
| 비교 | 25개 자치구 막대그래프(서울 전체 기준선 포함)와 비교표, 비교 자치구 최대 5개 선택 |
| API 결합 | 2025 KOSIS 기관 수와 2026 API 수집 기관 수를 자치구×서비스(50개 키)로 결합해 변화 표시 |
| 기관 목록 | 선택한 자치구·서비스의 API 수집 기관명·기관기호·유형코드·지정일자 |
| 예외 처리 | 잘못된 입력은 안내 메시지(400), 0건이면 "해당 조건의 조회 결과가 없습니다", 인정자 0이면 "계산 불가", 서버가 꺼져 있으면 샘플 데이터로 자동 전환 |

## 폴더 구조
```
care-insight/
├─ core.py                 데이터 읽기·지표 계산 (서버와 화면이 함께 사용)
├─ backend/main.py         FastAPI 서버
├─ frontend/app.py         Streamlit 화면
├─ data/sample/
│   ├─ indicator_2025_2026.csv     자치구×서비스 50행 (KOSIS 2025 + API 2026 결합)
│   └─ institutions_api_2026.csv   API 방문요양·방문간호 기관 2,836행
├─ requirements.txt
└─ .env.example
```

## 설치
Python 3.10 이상이 필요합니다.
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate
# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

## 실행 (터미널 2개)
프로젝트 폴더(`care-insight`)에서 실행합니다.
```bash
# 터미널 1 — FastAPI 서버
uvicorn backend.main:app --reload
# → http://127.0.0.1:8000/docs 에서 API 확인

# 터미널 2 — Streamlit 화면
streamlit run frontend/app.py
# → 브라우저에서 http://localhost:8501
```
서버를 켜지 않고 터미널 2만 실행해도 `data/sample` 데이터로 화면이 동작합니다(사이드바에 안내 표시).

## 환경변수
인증키 없이도 샘플 데이터로 실행됩니다. API를 다시 수집할 때만 `.env.example`을 복사해 `.env`를 만들고
`SERVICE_KEY`를 넣으세요. `.env`는 `.gitignore`에 포함되어 GitHub에 올라가지 않습니다.

## API 명세
| 주소 | 입력 | 출력 |
|---|---|---|
| `GET /` | — | 서버 상태 |
| `GET /districts` | — | 25개 자치구, 서비스 유형 목록 |
| `GET /indicator` | `gu`, `service` | 선택 자치구 지표, 서울 전체 값, 차이, 순위, 2026 API 기관 수 |
| `GET /ranking` | `service` | 25개 자치구 지표(순위순)와 서울 전체 |
| `GET /institutions` | `gu`, `service` | API 수집 기관 목록과 건수 |

예: `GET /indicator?gu=종로구&service=방문요양`
```json
{"gu": "종로구", "recognized_2025": 2648, "institutions_2025": 38, "per_1000_2025": 14.35,
 "institutions_api_2026": 30, "change_2025_2026": -8, "rank": 17, "service": "방문요양",
 "seoul_per_1000_2025": 16.35, "diff_vs_seoul": -2.0, "total": 25, "note": "..."}
```
잘못된 입력 예: `GET /indicator?gu=강남&service=방문요양` → 400 `{"detail": "서울시 25개 자치구 이름이 아닙니다. (입력값: 강남)"}`

## 지표 정의와 손계산 예시
- 인정자 1,000명당 기관 수 = 해당 서비스 기관 수 ÷ 65세 이상 인정자 수 × 1,000 (2025 KOSIS 기준)
- 인정자 = 판정 전체 − 등급외
- 종로구 방문요양: 38 ÷ 2,648 × 1,000 = **14.35개**
- 서울시 전체 방문요양: 2,667 ÷ 163,110 × 1,000 = **16.35개** (자치구 단순평균 아님)
- 2026 API 기관 수는 지표 계산에 섞지 않고, 2025 대비 변화로만 따로 표시합니다.

## 데이터 출처
- KOSIS 장기요양 등급별·자격별 판정 현황(65세 이상), 2025: https://kosis.kr/statHtml/statHtml.do?orgId=350&tblId=DT_35006_N009
- KOSIS 급여종류별 장기요양기관 현황, 2025: https://kosis.kr/statHtml/statHtml.do?orgId=350&tblId=DT_35006_N021
- 국민건강보험공단 장기요양기관 검색 Open API, 2026-11-19 수집 (서울 6,090건 중 방문요양 B01·C01, 방문간호 B05·C05 2,836건 사용)

## 한계
장기요양 인정자 수는 실제 서비스 이용자 수와 다르고, 기관 수만으로는 정원·종사자 수·접근성·사업성을 판단할 수 없습니다.
2025 KOSIS와 2026 API는 기준 시점·집계 범위가 달라 차이는 단순 비교입니다. 결과는 입지 후보 비교를 위한 참고자료입니다.
