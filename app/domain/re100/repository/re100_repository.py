from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.renewable_energy_report import RenewableEnergyReport
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class RE100Repository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_report(
        self,
        region_code: str,
        surplus_power_mw: float,
        surplus_duration_hours: float,
        timestamp: Optional[datetime] = None,
    ) -> RenewableEnergyReport:
        """재생에너지 리포트 생성
        
        Args:
            region_code: 지역 코드
            surplus_power_mw: 잉여 전력량(MW)
            surplus_duration_hours: 잉여 지속 예상 시간(시간)
            timestamp: 데이터 생성 시간 (None이면 현재 시간)
        
        Returns:
            생성된 리포트 객체
        """
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            # kWh 자동 계산: MW * 시간 = MWh, MWh * 1000 = kWh
            surplus_power_kwh = surplus_power_mw * surplus_duration_hours * 1000
            
            logger.info(f"리포트 생성 시도: region_code={region_code}, surplus_power_mw={surplus_power_mw}MW, surplus_duration_hours={surplus_duration_hours}h, surplus_power_kwh={surplus_power_kwh:.2f}kWh")
            
            report = RenewableEnergyReport(
                timestamp=timestamp,
                region_code=region_code,
                surplus_power_mw=surplus_power_mw,
                surplus_power_kwh=surplus_power_kwh,
                surplus_duration_hours=surplus_duration_hours,
            )
            self.db.add(report)
            self.db.commit()
            self.db.refresh(report)
            logger.info(f"리포트 생성 성공: ID={report.id}")
            return report
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"리포트 생성 실패: {str(e)}")
            raise
    
    def get_reports(
        self,
        limit: int = 100,
        skip: int = 0,
        region_code: Optional[str] = None,
    ) -> List[RenewableEnergyReport]:
        """리포트 조회"""
        query = self.db.query(RenewableEnergyReport)
        
        if region_code:
            query = query.filter(RenewableEnergyReport.region_code == region_code)
        
        return query.order_by(desc(RenewableEnergyReport.timestamp)).offset(skip).limit(limit).all()
