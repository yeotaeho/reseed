from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.h2_market_indicator import H2MarketIndicator
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class H2Repository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_indicator(
        self,
        region_code: Optional[str] = None,
        smp_price: Optional[float] = None,
        h2_price: Optional[float] = None,
        timestamp: Optional[datetime] = None,
        # 새로운 필드들
        system_limit_mw: Optional[float] = None,
        kg_per_mwh: Optional[float] = None,
        efficiency_pct: Optional[float] = None,
        is_available: Optional[bool] = None,
        storage_limit: Optional[float] = None,
        current_storage_kg: Optional[float] = None,
        h2_sale_price: Optional[float] = None,
        grid_buy_price: Optional[float] = None,
    ) -> H2MarketIndicator:
        """수소 시장 지표 생성 (확장된 스키마 지원)"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(f"지표 생성 시도: region_code={region_code}, system_limit_mw={system_limit_mw}, kg_per_mwh={kg_per_mwh}")
            
            indicator = H2MarketIndicator(
                timestamp=timestamp,
                region_code=region_code,
                smp_price=smp_price,
                h2_price=h2_price,
                system_limit_mw=system_limit_mw,
                kg_per_mwh=kg_per_mwh,
                efficiency_pct=efficiency_pct,
                is_available=is_available,
                storage_limit=storage_limit,
                current_storage_kg=current_storage_kg,
                h2_sale_price=h2_sale_price,
                grid_buy_price=grid_buy_price,
            )
            self.db.add(indicator)
            self.db.commit()
            self.db.refresh(indicator)
            logger.info(f"지표 생성 성공: ID={indicator.id}")
            return indicator
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"지표 생성 실패: {str(e)}")
            raise
    
    def get_indicators(
        self,
        limit: int = 100,
        skip: int = 0,
        region_code: Optional[str] = None,
    ) -> List[H2MarketIndicator]:
        """지표 조회"""
        query = self.db.query(H2MarketIndicator)
        
        if region_code:
            query = query.filter(H2MarketIndicator.region_code == region_code)
        
        return query.order_by(desc(H2MarketIndicator.timestamp)).offset(skip).limit(limit).all()

