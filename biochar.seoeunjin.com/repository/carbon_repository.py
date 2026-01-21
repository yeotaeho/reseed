from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.carbon_market_indicator import CarbonMarketIndicator
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class CarbonRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_indicator(
        self,
        region_code: str,
        carbon_credit_price: float,
        timestamp: Optional[datetime] = None,
    ) -> CarbonMarketIndicator:
        """탄소 시장 지표 생성"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            logger.info(f"지표 생성 시도: region_code={region_code}, carbon_credit_price={carbon_credit_price}")
            
            indicator = CarbonMarketIndicator(
                timestamp=timestamp,
                region_code=region_code,
                carbon_credit_price=carbon_credit_price,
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
    ) -> List[CarbonMarketIndicator]:
        """지표 조회"""
        query = self.db.query(CarbonMarketIndicator)
        
        if region_code:
            query = query.filter(CarbonMarketIndicator.region_code == region_code)
        
        return query.order_by(desc(CarbonMarketIndicator.timestamp)).offset(skip).limit(limit).all()

