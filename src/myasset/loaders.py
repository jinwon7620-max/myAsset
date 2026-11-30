"""은행/카드 원본 파일을 읽어서 하나의 '표준 거래 형식'으로 바꾼다.

표준 거래 형식 (모든 로더가 이 컬럼으로 맞춰서 돌려준다):
    date         거래 일시 (datetime)
    description  거래 설명 (가맹점명, 기재내용 등)
    amount       금액 (int). 들어온 돈은 +, 나간 돈은 -
    source       출처 ("bank", "card")
    kind         원본의 거래 종류 (적요, 할부 정보 등)

자바로 치면:
    - 표준 형식 = 공통 DTO
    - 각 load_* 함수 = 같은 인터페이스를 구현한 구현체 (Strategy 패턴)
    - LOADERS 리스트 = 구현체들을 담아 둔 List<TransactionLoader>
"""

from collections.abc import Callable
from pathlib import Path

import pandas as pd

STANDARD_COLUMNS = ["date", "description", "amount", "source", "kind"]


# ---------------------------------------------------------------------------
# 은행 CSV
# ---------------------------------------------------------------------------
BANK_HEADER_KEYWORD = "거래일시"


def _find_header_row(path: Path, keyword: str, encoding: str) -> int:
    """파일 위쪽의 안내 문구를 건너뛰고, 진짜 헤더가 몇 번째 줄인지 찾는다."""
    with path.open(encoding=encoding) as f:
        for i, line in enumerate(f):
            if line.startswith(keyword):
                return i
    raise ValueError(f"{path.name}: '{keyword}' 헤더를 찾지 못했습니다")


def is_bank_csv(path: Path) -> bool:
    if path.suffix.lower() != ".csv":
        return False
    try:
        _find_header_row(path, BANK_HEADER_KEYWORD, "cp949")
        return True
    except (ValueError, UnicodeDecodeError):
        return False


def load_bank_csv(path: Path) -> pd.DataFrame:
    header_row = _find_header_row(path, BANK_HEADER_KEYWORD, "cp949")
    df = pd.read_csv(
        path,
        encoding="cp949",  # 국내 은행 파일 대부분이 CP949
        skiprows=header_row,  # 안내 문구 줄 건너뛰기
        thousands=",",  # "1,234,000" -> 1234000
    )
    return pd.DataFrame(
        {
            "date": pd.to_datetime(df["거래일시"], format="%Y.%m.%d %H:%M:%S"),
            "description": df["기재내용"],
            "amount": df["입금액"] - df["출금액"],  # 입금은 +, 출금은 -
            "source": "bank",
            "kind": df["적요"],
        }
    )


# ---------------------------------------------------------------------------
# 카드 CSV
# ---------------------------------------------------------------------------
CARD_REQUIRED_COLUMNS = {"이용일자", "이용시간", "가맹점명", "이용금액"}


def is_card_csv(path: Path) -> bool:
    if path.suffix.lower() != ".csv":
        return False
    try:
        header = pd.read_csv(path, encoding="cp949", nrows=0).columns  # 헤더만 읽기
    except (UnicodeDecodeError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return False
    return CARD_REQUIRED_COLUMNS.issubset(header)


def load_card_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        encoding="cp949",
        thousands=",",  # "16,800" -> 16800
        # 숫자처럼 보여도 문자열로 읽어야 하는 칸 (승인번호 앞자리 0, "일시불"/3 섞인 할부개월)
        dtype={"이용일자": str, "이용시간": str, "할부개월": str, "승인번호": str},
    )
    return pd.DataFrame(
        {
            "date": pd.to_datetime(df["이용일자"] + " " + df["이용시간"]),
            "description": df["가맹점명"],
            "amount": -df["이용금액"],  # 카드 사용은 나간 돈이므로 -
            "source": "card",
            "kind": "카드결제(" + df["할부개월"] + ")",
        }
    )


# ---------------------------------------------------------------------------
# 로더 선택과 전체 로딩
# ---------------------------------------------------------------------------
# (이 파일을 처리할 수 있나?, 실제로 읽는 함수) 쌍의 목록
# 새 형식을 지원하려면 여기에 한 줄만 추가하면 된다.
Loader = tuple[Callable[[Path], bool], Callable[[Path], pd.DataFrame]]
LOADERS: list[Loader] = [
    (is_bank_csv, load_bank_csv),
    (is_card_csv, load_card_csv),
]


def load_file(path: Path) -> pd.DataFrame:
    for can_load, load in LOADERS:
        if can_load(path):
            return load(path)[STANDARD_COLUMNS]
    raise ValueError(f"지원하지 않는 파일 형식입니다: {path.name}")


def load_all(raw_dir: Path) -> pd.DataFrame:
    """폴더 안의 모든 원본 파일을 읽어서 하나의 표로 합친다."""
    frames = []
    for path in sorted(raw_dir.iterdir()):
        if path.name.startswith((".", "~$")):  # 숨김 파일, 엑셀 임시 파일 제외
            continue
        try:
            frames.append(load_file(path))
            print(f"  [읽음] {path.name}")
        except ValueError as e:
            print(f"  [건너뜀] {e}")
    if not frames:
        return pd.DataFrame(columns=STANDARD_COLUMNS)
    return pd.concat(frames, ignore_index=True).sort_values("date", ignore_index=True)
