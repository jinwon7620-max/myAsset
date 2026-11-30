# myAsset

개인 자산과 가계부를 한 곳에서 관리하는 시스템입니다. Python과 AI를 활용합니다.

## 로드맵

| 단계 | 기능 | 학습 주제 |
|---|---|---|
| 1. 기반 | 은행/카드/증권 CSV·엑셀을 공통 형식으로 변환해 DB에 저장 | Python, pandas, SQLite, FastAPI |
| 2. AI 분류 | 거래 내역 자동 카테고리 분류 + 정확도 측정 | Claude API, 구조화된 출력, Eval |
| 3. 리포트와 질의 | 월간 리포트, 자연어 질문 응답, 대시보드 | Tool Use, MCP 서버, Streamlit/React |
| 4. 자동화와 목표 | 만기·납부 알림, 부동산 목표 저축액 자동 계산 | Agent, 스케줄링, 배포 |

## 원칙

- 금융 데이터는 로컬(`data/`)에만 저장하고 git에 올리지 않습니다.
- AI에는 계좌번호와 이름을 지운 거래 설명과 금액만 보냅니다.
- 금액 계산은 코드가, 분류와 요약은 AI가 담당합니다.

## 실행

```powershell
uv run myasset
```

## 폴더 구조

```
data/raw/        원본 CSV/엑셀 (git 제외)
src/myasset/     소스 코드
```
