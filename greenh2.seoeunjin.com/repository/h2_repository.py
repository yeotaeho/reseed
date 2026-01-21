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
        region_code: str,
        smp_price: float,
        h2_price: float,
        timestamp: Optional[datetime] = None,
    ) -> H2MarketIndicator:
        """수소 시장 지표 생성"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(f"지표 생성 시도: region_code={region_code}, smp_price={smp_price}, h2_price={h2_price}")
            
            indicator = H2MarketIndicator(
                timestamp=timestamp,
                region_code=region_code,
                smp_price=smp_price,
                h2_price=h2_price,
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

