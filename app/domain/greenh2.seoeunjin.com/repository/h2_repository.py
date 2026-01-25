from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.h2_market_indicator import H2MarketIndicator
from models.h2_system_config import H2SystemConfig
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class H2Repository:
    def __init__(self, db: Session):
        self.db = db
    
    # ========== H2MarketIndicator (시계열 시장 데이터) ==========
    
    def create_indicator(
        self,
        region_code: Optional[str] = None,
        smp_price: Optional[float] = None,
        h2_price: Optional[float] = None,
        surplus_mw: Optional[float] = None,
        timestamp: Optional[datetime] = None,
    ) -> H2MarketIndicator:
        """수소 시장 지표 생성 (시계열 데이터)"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(f"시장 지표 생성 시도: region={region_code}, smp={smp_price}, h2={h2_price}")
            
            indicator = H2MarketIndicator(
                timestamp=timestamp,
                region_code=region_code,
                smp_price=smp_price,
                h2_price=h2_price,
                surplus_mw=surplus_mw,
            )
            self.db.add(indicator)
            self.db.commit()
            self.db.refresh(indicator)
            logger.info(f"시장 지표 생성 성공: ID={indicator.id}")
            return indicator
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"시장 지표 생성 실패: {str(e)}")
            raise
    
    def get_indicators(
        self,
        limit: int = 100,
        skip: int = 0,
        region_code: Optional[str] = None,
    ) -> List[H2MarketIndicator]:
        """시장 지표 조회"""
        query = self.db.query(H2MarketIndicator)
        
        if region_code:
            query = query.filter(H2MarketIndicator.region_code == region_code)
        
        return query.order_by(desc(H2MarketIndicator.timestamp)).offset(skip).limit(limit).all()
    
    def get_latest_indicator(self, region_code: Optional[str] = None) -> Optional[H2MarketIndicator]:
        """최신 시장 지표 조회"""
        query = self.db.query(H2MarketIndicator)
        
        if region_code:
            query = query.filter(H2MarketIndicator.region_code == region_code)
        
        return query.order_by(desc(H2MarketIndicator.timestamp)).first()
    
    # ========== H2SystemConfig (설비 설정) ==========
    
    def create_system_config(
        self,
        config_name: str,
        region_code: str,
        system_limit_mw: float = 3.3,
        kg_per_mwh: float = 18.5,
        efficiency_pct: float = 95.0,
        water_cost_per_kg: float = 100.0,
        maintenance_cost_per_hour: float = 0.0,
        startup_cost: float = 50000.0,
        storage_limit_kg: float = 10000.0,
        description: Optional[str] = None,
    ) -> H2SystemConfig:
        """시스템 설정 생성"""
        try:
            config = H2SystemConfig(
                config_name=config_name,
                region_code=region_code,
                system_limit_mw=system_limit_mw,
                kg_per_mwh=kg_per_mwh,
                efficiency_pct=efficiency_pct,
                water_cost_per_kg=water_cost_per_kg,
                maintenance_cost_per_hour=maintenance_cost_per_hour,
                startup_cost=startup_cost,
                storage_limit_kg=storage_limit_kg,
                description=description,
            )
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
            logger.info(f"시스템 설정 생성 성공: {config_name}")
            return config
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"시스템 설정 생성 실패: {str(e)}")
            raise
    
    def get_active_config(self, region_code: Optional[str] = None) -> Optional[H2SystemConfig]:
        """활성화된 시스템 설정 조회"""
        query = self.db.query(H2SystemConfig).filter(H2SystemConfig.is_active == True)
        
        if region_code:
            query = query.filter(H2SystemConfig.region_code == region_code)
        
        return query.first()
    
    def get_config_by_name(self, config_name: str) -> Optional[H2SystemConfig]:
        """이름으로 시스템 설정 조회"""
        return self.db.query(H2SystemConfig).filter(
            H2SystemConfig.config_name == config_name
        ).first()

