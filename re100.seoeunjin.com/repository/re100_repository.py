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
        predicted_duration_mins: int,
        timestamp: Optional[datetime] = None,
    ) -> RenewableEnergyReport:
        """재생에너지 리포트 생성"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(f"리포트 생성 시도: region_code={region_code}, surplus_power_mw={surplus_power_mw}, predicted_duration_mins={predicted_duration_mins}")
            
            report = RenewableEnergyReport(
                timestamp=timestamp,
                region_code=region_code,
                surplus_power_mw=surplus_power_mw,
                predicted_duration_mins=predicted_duration_mins,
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
