from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.battery_status import BatteryStatus
from models.battery_system_config import BatterySystemConfig
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class BatteryRepository:
    """배터리 상태 및 설정 저장소"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========== BatteryStatus (시간별 상태) ==========
    
    def create_status(
        self,
        region_code: Optional[str],
        soc_pct: float,
        available_capacity_kwh: Optional[float] = None,
        expected_future_smp: Optional[float] = None,
        forecast_hours: int = 6,
        timestamp: Optional[datetime] = None,
    ) -> BatteryStatus:
        """배터리 상태 생성"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(
                f"배터리 상태 생성 시도: region={region_code}, "
                f"soc={soc_pct}%, available={available_capacity_kwh}kWh, "
                f"expected_smp={expected_future_smp}원/kWh"
            )
            
            status = BatteryStatus(
                region_code=region_code,
                soc_pct=soc_pct,
                available_capacity_kwh=available_capacity_kwh,
                expected_future_smp=expected_future_smp,
                forecast_hours=forecast_hours,
                timestamp=timestamp,
            )
            self.db.add(status)
            self.db.commit()
            self.db.refresh(status)
            logger.info(f"배터리 상태 생성 성공: ID={status.id}")
            return status
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"배터리 상태 생성 실패: {str(e)}")
            raise
    
    def get_latest_status(
        self,
        region_code: Optional[str] = None
    ) -> Optional[BatteryStatus]:
        """최신 배터리 상태 조회"""
        query = self.db.query(BatteryStatus)
        
        if region_code:
            query = query.filter(BatteryStatus.region_code == region_code)
        
        return query.order_by(desc(BatteryStatus.timestamp)).first()
    
    def get_statuses(
        self,
        region_code: Optional[str] = None,
        limit: int = 100,
        skip: int = 0,
    ) -> List[BatteryStatus]:
        """배터리 상태 목록 조회"""
        query = self.db.query(BatteryStatus)
        
        if region_code:
            query = query.filter(BatteryStatus.region_code == region_code)
        
        return query.order_by(desc(BatteryStatus.timestamp)).offset(skip).limit(limit).all()
    
    # ========== BatterySystemConfig (설비 설정) ==========
    
    def create_config(
        self,
        config_name: str,
        region_code: Optional[str] = None,
        capacity_kwh: float = 1000.0,
        round_trip_efficiency_pct: float = 85.0,
        max_charge_rate_kw: float = 500.0,
        max_discharge_rate_kw: float = 500.0,
        battery_type: str = 'lithium_ion',
        operating_temperature_c: float = 25.0,
        charge_discharge_rate_c: float = 1.0,
        cycle_count: int = 0,
        scale_category: str = 'medium',
        use_calculated_efficiency: bool = True,
        use_calculated_capacity: bool = False,
        target_power_mw: Optional[float] = None,
        current_soc_pct: float = 60.0,
        cycle_degradation_cost: float = 100.0,
        use_calculated_cycle_cost: bool = False,
        initial_investment_cost: Optional[float] = None,
        replacement_cost: float = 0.0,
        total_cycle_life: Optional[int] = None,
        description: Optional[str] = None,
        is_active: bool = True,
    ) -> BatterySystemConfig:
        """배터리 시스템 설정 생성"""
        try:
            config = BatterySystemConfig(
                config_name=config_name,
                region_code=region_code,
                capacity_kwh=capacity_kwh,
                round_trip_efficiency_pct=round_trip_efficiency_pct,
                max_charge_rate_kw=max_charge_rate_kw,
                max_discharge_rate_kw=max_discharge_rate_kw,
                battery_type=battery_type,
                operating_temperature_c=operating_temperature_c,
                charge_discharge_rate_c=charge_discharge_rate_c,
                cycle_count=cycle_count,
                scale_category=scale_category,
                use_calculated_efficiency=use_calculated_efficiency,
                use_calculated_capacity=use_calculated_capacity,
                target_power_mw=target_power_mw,
                current_soc_pct=current_soc_pct,
                cycle_degradation_cost=cycle_degradation_cost,
                use_calculated_cycle_cost=use_calculated_cycle_cost,
                initial_investment_cost=initial_investment_cost,
                replacement_cost=replacement_cost,
                total_cycle_life=total_cycle_life,
                description=description,
                is_active=is_active,
            )
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
            logger.info(f"배터리 시스템 설정 생성 성공: {config_name}")
            return config
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"배터리 시스템 설정 생성 데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"배터리 시스템 설정 생성 실패: {str(e)}")
            raise
    
    def get_active_config(
        self,
        region_code: Optional[str] = None
    ) -> Optional[BatterySystemConfig]:
        """활성화된 배터리 시스템 설정 조회"""
        query = self.db.query(BatterySystemConfig).filter(
            BatterySystemConfig.is_active == True
        )
        
        if region_code:
            query = query.filter(BatterySystemConfig.region_code == region_code)
        
        return query.first()
    
    def get_config_by_name(
        self,
        config_name: str
    ) -> Optional[BatterySystemConfig]:
        """이름으로 배터리 시스템 설정 조회"""
        return self.db.query(BatterySystemConfig).filter(
            BatterySystemConfig.config_name == config_name
        ).first()
    
    def update_config_calculated_values(
        self,
        config_id: int
    ) -> Optional[BatterySystemConfig]:
        """
        PDF 기반 계산값으로 배터리 시스템 설정 업데이트
        
        Args:
            config_id: 설정 ID
        
        Returns:
            업데이트된 BatterySystemConfig 또는 None
        """
        try:
            config = self.db.query(BatterySystemConfig).filter(
                BatterySystemConfig.id == config_id
            ).first()
            
            if not config:
                logger.warning(f"배터리 시스템 설정을 찾을 수 없습니다: ID={config_id}")
                return None
            
            # 계산 서비스 import
            import sys
            from pathlib import Path
            
            current_file = Path(__file__)
            re100_domain = current_file.parent.parent
            re100_domain_str = str(re100_domain)
            
            # RE100 도메인 경로를 sys.path 맨 앞에 확실히 배치
            if re100_domain_str in sys.path:
                sys.path.remove(re100_domain_str)
            sys.path.insert(0, re100_domain_str)
            
            # 모듈 캐시 정리 (services 패키지 및 관련 모듈 제거)
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name == 'services' or any(module_name.startswith(prefix) for prefix in [
                    'services.battery_efficiency_calculator',
                    'services.battery_capacity_calculator',
                    'services.battery_cost_calculator'
                ]):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            
            from services.battery_efficiency_calculator import get_round_trip_efficiency_pct_from_config
            from services.battery_capacity_calculator import get_capacity_and_rates_from_config
            from services.battery_cost_calculator import get_cycle_degradation_cost_from_config
            
            # PDF 기반 계산값으로 업데이트
            updated = False
            
            # 1. 왕복 효율 계산
            if config.use_calculated_efficiency:
                calculated_efficiency = get_round_trip_efficiency_pct_from_config(config)
                if calculated_efficiency != config.round_trip_efficiency_pct:
                    config.round_trip_efficiency_pct = calculated_efficiency
                    updated = True
            
            # 2. 용량 및 충방전 속도 계산
            if config.use_calculated_capacity:
                capacity_data = get_capacity_and_rates_from_config(config)
                if capacity_data['capacity_kwh'] != config.capacity_kwh:
                    config.capacity_kwh = capacity_data['capacity_kwh']
                    updated = True
                if capacity_data['max_charge_rate_kw'] != config.max_charge_rate_kw:
                    config.max_charge_rate_kw = capacity_data['max_charge_rate_kw']
                    updated = True
                if capacity_data['max_discharge_rate_kw'] != config.max_discharge_rate_kw:
                    config.max_discharge_rate_kw = capacity_data['max_discharge_rate_kw']
                    updated = True
            
            # 3. 사이클 저하 비용 계산
            if config.use_calculated_cycle_cost:
                calculated_cost = get_cycle_degradation_cost_from_config(config)
                if calculated_cost != config.cycle_degradation_cost:
                    config.cycle_degradation_cost = calculated_cost
                    updated = True
            
            if updated:
                config.updated_at = datetime.utcnow()
                self.db.commit()
                self.db.refresh(config)
                
                logger.info(
                    f"배터리 시스템 설정 계산값 업데이트 완료: ID={config_id}, "
                    f"효율={config.round_trip_efficiency_pct:.2f}%, "
                    f"용량={config.capacity_kwh:.1f}kWh, "
                    f"충전속도={config.max_charge_rate_kw:.1f}kW, "
                    f"방전속도={config.max_discharge_rate_kw:.1f}kW, "
                    f"사이클비용={config.cycle_degradation_cost:.2f}원/사이클"
                )
            
            return config
        
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"배터리 시스템 설정 업데이트 데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"배터리 시스템 설정 업데이트 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    def get_configs(
        self,
        limit: int = 100,
        skip: int = 0,
        region_code: Optional[str] = None,
    ) -> List[BatterySystemConfig]:
        """배터리 시스템 설정 목록 조회"""
        query = self.db.query(BatterySystemConfig)
        
        if region_code:
            query = query.filter(BatterySystemConfig.region_code == region_code)
        
        return query.order_by(desc(BatterySystemConfig.created_at)).offset(skip).limit(limit).all()

