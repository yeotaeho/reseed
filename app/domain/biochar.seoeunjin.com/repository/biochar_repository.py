from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.biochar_system_config import BiocharSystemConfig
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class BiocharRepository:
    """바이오차 시스템 설정 저장소"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========== BiocharSystemConfig (설비 설정) ==========
    
    def create_config(
        self,
        config_name: str,
        region_code: Optional[str] = None,
        conversion_rate_pct: float = 30.0,
        carbon_removal_factor: float = 2.18,
        power_assist_kwh_per_ton: float = 50.0,
        operating_cost_per_ton: float = 200000.0,
        biomass_capacity_ton_per_day: float = 100.0,
        biomass_type: str = 'agricultural',
        pyrolysis_temperature: float = 500.0,
        residence_time_min: float = 30.0,
        heating_rate: float = 10.0,
        moisture_content_pct: float = 15.0,
        use_calculated_rate: bool = True,
        carbon_content_pct: Optional[float] = None,
        renewable_energy_ratio: float = 0.5,
        scale_category: str = 'medium',
        hourly_capacity_kg: Optional[float] = None,
        operating_hours_per_day: float = 20.0,
        equipment_efficiency: float = 0.90,
        biomass_available: bool = True,
        description: Optional[str] = None,
        is_active: bool = True,
    ) -> BiocharSystemConfig:
        """바이오차 시스템 설정 생성"""
        try:
            config = BiocharSystemConfig(
                config_name=config_name,
                region_code=region_code,
                conversion_rate_pct=conversion_rate_pct,
                carbon_removal_factor=carbon_removal_factor,
                power_assist_kwh_per_ton=power_assist_kwh_per_ton,
                operating_cost_per_ton=operating_cost_per_ton,
                biomass_capacity_ton_per_day=biomass_capacity_ton_per_day,
                biomass_type=biomass_type,
                pyrolysis_temperature=pyrolysis_temperature,
                residence_time_min=residence_time_min,
                heating_rate=heating_rate,
                moisture_content_pct=moisture_content_pct,
                use_calculated_rate=use_calculated_rate,
                carbon_content_pct=carbon_content_pct,
                renewable_energy_ratio=renewable_energy_ratio,
                scale_category=scale_category,
                hourly_capacity_kg=hourly_capacity_kg,
                operating_hours_per_day=operating_hours_per_day,
                equipment_efficiency=equipment_efficiency,
                biomass_available=biomass_available,
                description=description,
                is_active=is_active,
            )
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
            logger.info(f"바이오차 시스템 설정 생성 성공: {config_name}")
            return config
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"바이오차 시스템 설정 생성 데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"바이오차 시스템 설정 생성 실패: {str(e)}")
            raise
    
    def update_config_calculated_values(
        self,
        config_id: int
    ) -> Optional[BiocharSystemConfig]:
        """
        PDF 기반 계산값으로 바이오차 시스템 설정 업데이트
        
        Args:
            config_id: 설정 ID
        
        Returns:
            업데이트된 BiocharSystemConfig 또는 None
        """
        try:
            config = self.db.query(BiocharSystemConfig).filter(
                BiocharSystemConfig.id == config_id
            ).first()
            
            if not config:
                logger.warning(f"바이오차 시스템 설정을 찾을 수 없습니다: ID={config_id}")
                return None
            
            # 계산 서비스 import
            import sys
            from pathlib import Path
            
            current_file = Path(__file__)
            biochar_domain = current_file.parent.parent
            biochar_domain_str = str(biochar_domain)
            
            # Biochar 도메인 경로를 sys.path 맨 앞에 확실히 배치
            if biochar_domain_str in sys.path:
                sys.path.remove(biochar_domain_str)
            sys.path.insert(0, biochar_domain_str)
            
            # 모듈 캐시 정리 (services 패키지 및 관련 모듈 제거)
            modules_to_remove = []
            for module_name in list(sys.modules.keys()):
                if module_name == 'services' or module_name == 'services.biochar_conversion_calculator' or module_name.startswith('services.biochar_conversion_calculator.'):
                    modules_to_remove.append(module_name)
            for module_name in modules_to_remove:
                try:
                    del sys.modules[module_name]
                except KeyError:
                    pass
            
            from services.biochar_conversion_calculator import (
                get_conversion_rate_from_config,
                get_carbon_removal_factor_from_config,
                get_power_assist_kwh_per_ton_from_config,
                get_operating_cost_per_ton_from_config,
                get_biomass_capacity_ton_per_day_from_config
            )
            
            # PDF 기반 계산값으로 업데이트
            if config.use_calculated_rate:
                config.conversion_rate_pct = get_conversion_rate_from_config(config)
                config.carbon_removal_factor = get_carbon_removal_factor_from_config(config)
                config.power_assist_kwh_per_ton = get_power_assist_kwh_per_ton_from_config(config)
                config.operating_cost_per_ton = get_operating_cost_per_ton_from_config(config)
                config.biomass_capacity_ton_per_day = get_biomass_capacity_ton_per_day_from_config(config)
                
                config.updated_at = datetime.utcnow()
                self.db.commit()
                self.db.refresh(config)
                
                logger.info(
                    f"바이오차 시스템 설정 계산값 업데이트 완료: ID={config_id}, "
                    f"전환율={config.conversion_rate_pct:.2f}%, "
                    f"탄소제거계수={config.carbon_removal_factor:.2f}tCO₂/ton, "
                    f"전력보조={config.power_assist_kwh_per_ton:.2f}kWh/ton, "
                    f"운영비용={config.operating_cost_per_ton:,.0f}원/ton, "
                    f"처리용량={config.biomass_capacity_ton_per_day:.2f}ton/day"
                )
            
            return config
        
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"바이오차 시스템 설정 업데이트 데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"바이오차 시스템 설정 업데이트 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    def get_active_config(
        self,
        region_code: Optional[str] = None
    ) -> Optional[BiocharSystemConfig]:
        """활성화된 바이오차 시스템 설정 조회"""
        query = self.db.query(BiocharSystemConfig).filter(
            BiocharSystemConfig.is_active == True
        )
        
        if region_code:
            query = query.filter(BiocharSystemConfig.region_code == region_code)
        
        return query.first()
    
    def get_config_by_name(
        self,
        config_name: str
    ) -> Optional[BiocharSystemConfig]:
        """이름으로 바이오차 시스템 설정 조회"""
        return self.db.query(BiocharSystemConfig).filter(
            BiocharSystemConfig.config_name == config_name
        ).first()
    
    def get_configs(
        self,
        limit: int = 100,
        skip: int = 0,
        region_code: Optional[str] = None,
    ) -> List[BiocharSystemConfig]:
        """바이오차 시스템 설정 목록 조회"""
        query = self.db.query(BiocharSystemConfig)
        
        if region_code:
            query = query.filter(BiocharSystemConfig.region_code == region_code)
        
        return query.order_by(desc(BiocharSystemConfig.created_at)).offset(skip).limit(limit).all()

