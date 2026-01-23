from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import traceback
import logging
import sys
from pathlib import Path

# RE100 도메인 경로 추가
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root / "app" / "domain" / "re100"))

from repository.re100_repository import RE100Repository
from bases.re100_bases import get_db
from enums.region_code import RegionCode

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/reports", tags=["renewable-energy"])

# 요청 스키마
class EnergyReportRequest(BaseModel):
    region_code: Optional[str] = None
    region_name: Optional[str] = None
    surplus_power_mw: float
    predicted_duration_hours: int  # 프론트엔드에서 시간 단위로 전달

# 응답 스키마
class EnergyReportResponse(BaseModel):
    success: bool
    report_id: int
    message: str

def get_repository(db: Session = Depends(get_db)):
    return RE100Repository(db)

@router.post("/energy", response_model=EnergyReportResponse)
async def save_energy_report(
    request: EnergyReportRequest,
    repository: RE100Repository = Depends(get_repository)
):
    """재생에너지 리포트 저장"""
    try:
        logger.info(f"리포트 저장 요청 받음: {request.dict()}")
        
        # 권역코드 결정 (region_name이 있으면 변환, 없으면 region_code 사용)
        if request.region_name:
            region_code = RegionCode.from_region_name(request.region_name)
        elif request.region_code:
            region_code = request.region_code
        else:
            region_code = RegionCode.SEOUL.value  # 기본값
        
        logger.info(f"저장할 데이터: region_code={region_code}, surplus_power_mw={request.surplus_power_mw}MW, surplus_duration_hours={request.predicted_duration_hours}h")
        
        report = repository.create_report(
            region_code=region_code,
            surplus_power_mw=request.surplus_power_mw,
            surplus_duration_hours=request.predicted_duration_hours,
        )
        
        logger.info(f"리포트 저장 성공: ID={report.id}")
        
        return EnergyReportResponse(
            success=True,
            report_id=report.id,
            message="재생에너지 리포트가 성공적으로 저장되었습니다."
        )
    except Exception as e:
        error_trace = traceback.format_exc()
        logger.error(f"리포트 저장 실패: {str(e)}\n{error_trace}")
        raise HTTPException(status_code=500, detail=f"저장 실패: {str(e)}")

@router.get("/energy")
async def get_energy_reports(
    limit: int = 100,
    skip: int = 0,
    region_code: Optional[str] = None,
    repository: RE100Repository = Depends(get_repository)
):
    """재생에너지 리포트 조회"""
    reports = repository.get_reports(limit=limit, skip=skip, region_code=region_code)
    return {"reports": reports, "count": len(reports)}
