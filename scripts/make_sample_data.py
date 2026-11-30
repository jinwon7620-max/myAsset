"""실습용 가짜 금융 데이터를 만든다.

실제 은행/카드사 파일에서 자주 보이는 "지저분함"을 일부러 재현한다.
- 은행 CSV: CP949 인코딩, 위쪽에 안내 문구 몇 줄, 금액에 쉼표("1,234,000")
- 카드 CSV: CP949 인코딩, 금액에 쉼표, 날짜와 시간이 다른 칸, 할부 개월 칸

실행: uv run python scripts/make_sample_data.py
"""

import csv
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
START = date(2026, 9, 1)
END = date(2026, 11, 30)

# 고정 시드: 몇 번을 실행해도 같은 데이터가 나온다 (테스트 재현성)
rng = random.Random(42)

CARD_MERCHANTS = [
    # (가맹점명, 최소금액, 최대금액, 한 달 평균 횟수)
    ("스타벅스 강남점", 4_500, 12_000, 10),
    ("GS25 역삼점", 1_500, 15_000, 12),
    ("배달의민족", 15_000, 38_000, 8),
    ("쿠팡", 8_000, 120_000, 5),
    ("이마트 성수점", 30_000, 150_000, 3),
    ("카카오T 택시", 6_000, 25_000, 4),
    ("김밥천국 선릉점", 5_000, 9_000, 6),
    ("CGV 왕십리", 14_000, 30_000, 1),
    ("올리브영 강남본점", 10_000, 60_000, 2),
    ("SK에너지 주유소", 50_000, 90_000, 2),
]
CARD_SUBSCRIPTIONS = [("넷플릭스", 17_000, 5), ("유튜브프리미엄", 14_900, 12)]


def each_day():
    d = START
    while d <= END:
        yield d
        d += timedelta(days=1)


def make_card_rows() -> list[dict]:
    rows = []
    for d in each_day():
        for name, lo, hi, per_month in CARD_MERCHANTS:
            if rng.random() < per_month / 30:
                amount = rng.randrange(lo, hi, 100)
                big = amount >= 100_000
                rows.append(
                    {
                        "이용일자": d.strftime("%Y-%m-%d"),
                        "이용시간": time(rng.randint(8, 22), rng.randint(0, 59)).strftime("%H:%M"),
                        "가맹점명": name,
                        "이용금액": amount,
                        "할부개월": rng.choice([3, 6]) if big and rng.random() < 0.5 else "일시불",
                        "승인번호": f"{rng.randint(10_000_000, 99_999_999)}",
                    }
                )
        for name, amount, day in CARD_SUBSCRIPTIONS:
            if d.day == day:
                rows.append(
                    {
                        "이용일자": d.strftime("%Y-%m-%d"),
                        "이용시간": "00:05",
                        "가맹점명": name,
                        "이용금액": amount,
                        "할부개월": "일시불",
                        "승인번호": f"{rng.randint(10_000_000, 99_999_999)}",
                    }
                )
    rows.sort(key=lambda r: (r["이용일자"], r["이용시간"]))
    return rows


def make_bank_rows(card_rows: list[dict]) -> list[dict]:
    events = []  # (datetime, 적요, 기재내용, 출금액, 입금액, 거래점)

    def add(d: date, hhmm: str, kind: str, memo: str, out: int = 0, inn: int = 0, branch: str = "인터넷"):
        events.append((datetime.combine(d, time.fromisoformat(hhmm)), kind, memo, out, inn, branch))

    for d in each_day():
        if d.day == 25:
            add(d, "09:00", "급여", "(주)한빛소프트", inn=4_350_000, branch="본점")
        if d.day == 1:
            add(d, "10:00", "자동이체", "월세 집주인", out=850_000)
            add(d, "10:01", "자동이체", "OO적금", out=500_000)
        if d.day == 10:
            add(d, "07:30", "자동이체", "OO아파트관리비", out=rng.randrange(150_000, 230_000, 10))
            add(d, "07:31", "자동이체", "SK텔레콤", out=69_000)
        if d.day == 15:
            # 카드대금: 지난달 카드 사용액 합계가 통장에서 빠져나간다
            prev_month = (d.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
            used = sum(r["이용금액"] for r in card_rows if r["이용일자"].startswith(prev_month))
            if used:
                add(d, "06:00", "카드대금", "OO카드", out=used)
        if rng.random() < 0.05:
            add(d, f"{rng.randint(9, 21):02d}:{rng.randint(0, 59):02d}", "ATM출금", "OO은행ATM", out=rng.choice([50_000, 100_000]), branch="ATM")
        if rng.random() < 0.06:
            add(d, f"{rng.randint(9, 23):02d}:{rng.randint(0, 59):02d}", "타행이체", rng.choice(["홍길동", "김철수", "이영희"]), out=rng.randrange(10_000, 100_000, 1_000))
        if rng.random() < 0.03:
            add(d, f"{rng.randint(9, 23):02d}:{rng.randint(0, 59):02d}", "타행입금", rng.choice(["김철수", "이영희"]), inn=rng.randrange(10_000, 60_000, 1_000))

    events.sort()
    balance = 12_400_000
    rows = []
    for dt, kind, memo, out, inn, branch in events:
        balance += inn - out
        rows.append(
            {
                "거래일시": dt.strftime("%Y.%m.%d %H:%M:%S"),
                "적요": kind,
                "기재내용": memo,
                "출금액": f"{out:,}" if out else "0",
                "입금액": f"{inn:,}" if inn else "0",
                "잔액": f"{balance:,}",
                "거래점": branch,
            }
        )
    return rows


def write_bank_csv(rows: list[dict], path: Path) -> None:
    # 국내 은행 다운로드 파일은 대부분 CP949(EUC-KR)이고, 표 위에 안내 문구가 붙어 있다
    with path.open("w", encoding="cp949", newline="") as f:
        w = csv.writer(f)
        w.writerow(["거래내역조회"])
        w.writerow([f"조회기간 : {START:%Y.%m.%d} ~ {END:%Y.%m.%d}", "", "계좌번호 : 123-45-****78"])
        w.writerow([])
        w.writerow(list(rows[0].keys()))
        for r in rows:
            w.writerow(list(r.values()))


def write_card_csv(rows: list[dict], path: Path) -> None:
    # 카드사 CSV도 CP949가 많다. 금액은 은행과 마찬가지로 쉼표가 붙은 문자열
    with path.open("w", encoding="cp949", newline="") as f:
        w = csv.writer(f)
        w.writerow(list(rows[0].keys()))
        for r in rows:
            w.writerow([f"{v:,}" if k == "이용금액" else v for k, v in r.items()])


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    card_rows = make_card_rows()
    bank_rows = make_bank_rows(card_rows)

    bank_path = RAW_DIR / "bank_sample.csv"
    card_path = RAW_DIR / "card_sample.csv"
    write_bank_csv(bank_rows, bank_path)
    write_card_csv(card_rows, card_path)

    print(f"은행 거래 {len(bank_rows)}건 -> {bank_path}")
    print(f"카드 거래 {len(card_rows)}건 -> {card_path}")


if __name__ == "__main__":
    main()
