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
        region_code: Optional[str] = None,
        surplus_power_mw: Optional[float] = None,
        surplus_duration_hours: Optional[float] = None,
        timestamp: Optional[datetime] = None,
        # 새로운 필드들
        region: Optional[str] = None,
        energy_type: Optional[str] = None,
        installed_capacity_mw: Optional[float] = None,
        expected_generation_mw: Optional[float] = None,
        current_demand_mw: Optional[float] = None,
        demand_source: Optional[str] = None,
        surplus_mw: Optional[float] = None,
        is_curtailment_risk: Optional[bool] = None,
        efficiency: Optional[float] = None,
    ) -> RenewableEnergyReport:
        """재생에너지 리포트 생성 (API 응답 JSON 구조에 맞춘 전체 필드 지원)
        
        Args:
            region_code: 지역 코드 (기존 호환성 유지)
            surplus_power_mw: 잉여 전력량(MW) (기존 호환성 유지)
            surplus_duration_hours: 잉여 지속 예상 시간(시간) (기존 호환성 유지)
            timestamp: 데이터 생성 시간 (None이면 현재 시간)
            region: 지역명 (예: '경기도 안산시')
            energy_type: 에너지 타입 ("solar" 또는 "wind")
            installed_capacity_mw: 설비 용량 (MW)
            expected_generation_mw: 예상 발전량 (MW)
            current_demand_mw: 현재 전력 수요 (MW)
            demand_source: 수요 데이터 출처 ("realtime_api", "parameter", "parameter_or_default")
            surplus_mw: 잉여 전력량 (MW) - surplus_power_mw와 동일
            is_curtailment_risk: 잉여 전력 존재 여부
            efficiency: 효율 (%)
        
        Returns:
            생성된 리포트 객체
        """
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            # surplus_mw와 surplus_power_mw 중 하나가 있으면 사용
            if surplus_mw is not None:
                actual_surplus_mw = surplus_mw
            elif surplus_power_mw is not None:
                actual_surplus_mw = surplus_power_mw
            else:
                actual_surplus_mw = 0.0
            
            # surplus_duration_hours가 없으면 기본값 0
            if surplus_duration_hours is None:
                surplus_duration_hours = 0.0
            
            # kWh 자동 계산: MW * 시간 = MWh, MWh * 1000 = kWh
            surplus_power_kwh = actual_surplus_mw * surplus_duration_hours * 1000
            
            logger.info(f"리포트 생성 시도: region={region}, energy_type={energy_type}, surplus_mw={actual_surplus_mw}MW, duration={surplus_duration_hours}h")
            
            report = RenewableEnergyReport(
                timestamp=timestamp,
                region=region,
                region_code=region_code,
                energy_type=energy_type,
                installed_capacity_mw=installed_capacity_mw,
                expected_generation_mw=expected_generation_mw,
                current_demand_mw=current_demand_mw,
                demand_source=demand_source,
                surplus_mw=actual_surplus_mw,
                surplus_power_mw=actual_surplus_mw,  # 기존 호환성 유지
                surplus_power_kwh=surplus_power_kwh,
                surplus_duration_hours=surplus_duration_hours,
                is_curtailment_risk=is_curtailment_risk,
                efficiency=efficiency,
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
