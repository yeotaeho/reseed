import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
import csv

logger = logging.getLogger(__name__)


# KPX EPSIS 시간별 SMP 기본 페이지 URL
# 실제 CSV 다운로드용 URL/파라미터는 브라우저 개발자도구(Network 탭)로 확인 후 수정해야 할 수 있습니다.
BASE_URL = "https://epsis.kpx.or.kr/epsisnew/selectEkmaSmpShdChart.do"


def download_smp_csv(
    output_dir: str = "app/data",
    date: Optional[datetime] = None,
) -> Path:
    """
    KPX EPSIS 시간별 SMP 페이지에서 CSV를 다운로드해서 로컬에 저장합니다.

    주의:
        - 현재는 기본 페이지 URL에 요청을 보내는 형태로 작성되었습니다.
        - 실제 CSV 다운로드용 URL/파라미터는 EPSIS 사이트의 변경에 따라 달라질 수 있으므로,
          브라우저 개발자 도구(Network 탭)에서 CSV 다운로드 요청을 확인해
          BASE_URL 및 params를 조정해야 합니다.
    """
    if date is None:
        date = datetime.now()

    # 날짜별 파일 이름 (예: SMP_20260123.csv)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    filename = f"SMP_{date.strftime('%Y%m%d')}.csv"
    out_path = out_dir / filename

    # EPSIS 쿼리 파라미터 (예시 값, 필요시 수정)
    params = {
        "menuId": "040202",
        # 아래 파라미터들은 실제 CSV 다운로드 요청 형식에 맞게 조정해야 합니다.
        # "year": date.strftime("%Y"),
        # "month": date.strftime("%m"),
        # "day": date.strftime("%d"),
    }

    try:
        logger.info(f"시간별 SMP CSV 다운로드 시도: url={BASE_URL}, params={params}")
        resp = requests.get(BASE_URL, params=params, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        logger.error(f"SMP CSV 다운로드 실패: {e}")
        raise

    # 응답 내용을 그대로 저장 (CSV라고 가정)
    out_path.write_bytes(resp.content)
    logger.info(f"SMP CSV 다운로드 완료: {out_path}")
    return out_path


def parse_latest_daily_avg_smp(csv_path: Path) -> float:
    """
    HOME_전력거래_계통한계가격_시간별SMP.csv 형식에서
    가장 최근 날짜 행의 '일평균SMP' 값을 읽어서 반환합니다.

    CSV 예시 (UTF-8 BOM 포함):
        기간,01시,...,24시,최대,최소,일평균SMP
        2026/01/23,97.61,...,123.37,5.96,83.72
    """
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        rows = [row for row in reader if row]  # 빈 행 제거

    if len(rows) < 2:
        raise ValueError(f"SMP CSV에 데이터가 없습니다: {csv_path}")

    header = rows[0]
    data_rows = rows[1:]

    # 마지막 컬럼이 '일평균SMP'이므로, 각 데이터 행의 마지막 값을 사용
    last_row = data_rows[0]  # 파일이 최신일수록 위에 있으면 0번 사용
    try:
        avg_val_raw = last_row[-1].replace(",", "").strip()
        avg_val = float(avg_val_raw)
    except Exception as e:
        logger.error(f"일평균SMP 파싱 실패: row={last_row}, error={e}")
        raise

    logger.info(f"CSV에서 파싱한 일평균 SMP: {avg_val} 원/kWh (파일: {csv_path.name})")
    return avg_val


def download_and_parse_daily_avg_smp(
    output_dir: str = "app/data",
    date: Optional[datetime] = None,
) -> float:
    """
    CSV를 다운로드하고, 해당 파일에서 일평균 SMP를 파싱해 반환합니다.
    """
    csv_path = download_smp_csv(output_dir=output_dir, date=date)
    return parse_latest_daily_avg_smp(csv_path)


