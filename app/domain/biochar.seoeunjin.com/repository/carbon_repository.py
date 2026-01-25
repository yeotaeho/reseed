from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.carbon_market_indicator import EnvironmentalIndicator
from models.environmental_config import EnvironmentalConfig
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class CarbonRepository:
    def __init__(self, db: Session):
        self.db = db
    
    # ========== EnvironmentalIndicator (시계열 데이터) ==========
    
    def create_indicator(
        self,
        carbon_credit_price_ton: float,
        timestamp: Optional[datetime] = None,
    ) -> EnvironmentalIndicator:
        """환경 지표 생성 (시계열 데이터)"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(f"환경 지표 생성 시도: carbon_credit_price_ton={carbon_credit_price_ton}")
            
            indicator = EnvironmentalIndicator(
                timestamp=timestamp,
                carbon_credit_price_ton=carbon_credit_price_ton,
            )
            self.db.add(indicator)
            self.db.commit()
            self.db.refresh(indicator)
            logger.info(f"환경 지표 생성 성공: ID={indicator.id}")
            return indicator
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"환경 지표 생성 실패: {str(e)}")
            raise
    
    def get_indicators(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> List[EnvironmentalIndicator]:
        """환경 지표 조회 (시계열 데이터)"""
        query = self.db.query(EnvironmentalIndicator)
        
        return query.order_by(desc(EnvironmentalIndicator.timestamp)).offset(skip).limit(limit).all()
    
    def get_latest_indicator(self) -> Optional[EnvironmentalIndicator]:
        """최신 환경 지표 조회"""
        return self.db.query(EnvironmentalIndicator).order_by(desc(EnvironmentalIndicator.timestamp)).first()
    
    # ========== EnvironmentalConfig (설정값) ==========
    
    def create_config(
        self,
        config_name: str,
        benchmark_emission_factor: float = 9.1,
        green_h2_subsidy: float = 2500.0,
        grid_emission_factor: float = 0.45,
        description: Optional[str] = None,
        is_active: bool = True,
    ) -> EnvironmentalConfig:
        """환경 설정 생성"""
        try:
            config = EnvironmentalConfig(
                config_name=config_name,
                benchmark_emission_factor=benchmark_emission_factor,
                green_h2_subsidy=green_h2_subsidy,
                grid_emission_factor=grid_emission_factor,
                description=description,
                is_active=is_active,
            )
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
            logger.info(f"환경 설정 생성 성공: ID={config.id}, Name={config_name}")
            return config
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"환경 설정 데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"환경 설정 생성 실패: {str(e)}")
            raise
    
    def get_config_by_name(self, config_name: str) -> Optional[EnvironmentalConfig]:
        """이름으로 환경 설정 조회"""
        return self.db.query(EnvironmentalConfig).filter(
            EnvironmentalConfig.config_name == config_name
        ).first()
    
    def get_active_config(self) -> Optional[EnvironmentalConfig]:
        """활성화된 환경 설정 조회"""
        return self.db.query(EnvironmentalConfig).filter(
            EnvironmentalConfig.is_active == True
        ).first()
    
    def update_config_status(self, config_id: int, is_active: bool) -> Optional[EnvironmentalConfig]:
        """환경 설정 활성화/비활성화"""
        try:
            config = self.db.query(EnvironmentalConfig).filter(EnvironmentalConfig.id == config_id).first()
            if config:
                config.is_active = is_active
                self.db.commit()
                self.db.refresh(config)
                logger.info(f"환경 설정 ID={config_id} 활성 상태 변경: {is_active}")
            return config
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"환경 설정 상태 업데이트 데이터베이스 오류: {str(e)}")
            raise

