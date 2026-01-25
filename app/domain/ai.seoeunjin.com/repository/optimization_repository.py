from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.optimization_result import OptimizationResult
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class OptimizationRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_result(
        self, 
        result_data: dict, 
        region_code: Optional[str] = None,
        timestamp: Optional[datetime] = None
    ) -> OptimizationResult:
        """최적화 결과 저장"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            result = OptimizationResult(
                timestamp=timestamp,
                region_code=region_code,
                **result_data
            )
            self.db.add(result)
            self.db.commit()
            self.db.refresh(result)
            logger.info(f"최적화 결과 저장 성공: ID={result.id}, Action={result.action}, Profit={result.expected_profit}")
            return result
        except SQLAlchemyError as e:
            self.db.rollback()
            logger.error(f"데이터베이스 오류: {str(e)}")
            raise
        except Exception as e:
            self.db.rollback()
            logger.error(f"최적화 결과 저장 실패: {str(e)}")
            raise
    
    def get_latest_result(self, region_code: Optional[str] = None) -> Optional[OptimizationResult]:
        """최신 최적화 결과 조회"""
        query = self.db.query(OptimizationResult)
        if region_code:
            query = query.filter(OptimizationResult.region_code == region_code)
        return query.order_by(desc(OptimizationResult.timestamp)).first()
    
    def get_results(
        self, 
        limit: int = 100, 
        region_code: Optional[str] = None,
        skip: int = 0
    ) -> List[OptimizationResult]:
        """최적화 결과 목록 조회"""
        query = self.db.query(OptimizationResult)
        if region_code:
            query = query.filter(OptimizationResult.region_code == region_code)
        return query.order_by(desc(OptimizationResult.timestamp)).offset(skip).limit(limit).all()
