from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from models.optimization_result import OptimizationResult
from datetime import datetime
from typing import Optional, List
from sqlalchemy import desc
import logging
import json

logger = logging.getLogger(__name__)

class OptimizationRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create_result(
        self, 
        result_data: dict, 
        region_code: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        previous_action: Optional[str] = None,
        last_startup_time: Optional[datetime] = None,
        current_runtime_hours: Optional[float] = None
    ) -> OptimizationResult:
        """최적화 결과 저장"""
        try:
            if timestamp is None:
                timestamp = datetime.utcnow()
            
            # decision, scores, values, carbon_impacts, reason_codes 처리
            decision = result_data.pop('decision', {})
            scores = result_data.pop('scores', {})
            values = result_data.pop('values', {})
            carbon_impacts = result_data.pop('carbon_impacts', {})
            reason_codes = result_data.pop('reason_codes', [])
            
            # 시스템 상태 추적 필드가 result_data에 포함되어 있으면 제거 (중복 방지)
            result_data.pop('previous_action', None)
            # last_startup_time이 문자열이면 datetime으로 변환
            last_startup_time_str = result_data.pop('last_startup_time', None)
            if last_startup_time_str and isinstance(last_startup_time_str, str):
                try:
                    # ISO 형식 문자열 파싱 (예: "2024-01-27T12:00:00")
                    if last_startup_time is None:
                        last_startup_time = datetime.fromisoformat(last_startup_time_str.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    try:
                        # 다른 형식 시도 (dateutil 없이)
                        from datetime import datetime as dt
                        last_startup_time = dt.strptime(last_startup_time_str, '%Y-%m-%dT%H:%M:%S')
                    except Exception:
                        pass  # 파라미터로 전달된 값 사용
            elif last_startup_time is None and last_startup_time_str:
                # result_data에서 가져온 값이 datetime 객체인 경우
                last_startup_time = last_startup_time_str
            
            # current_runtime_hours 처리
            current_runtime_hours_from_data = result_data.pop('current_runtime_hours', None)
            if current_runtime_hours is None and current_runtime_hours_from_data is not None:
                current_runtime_hours = current_runtime_hours_from_data
            
            # OptimizationResult 모델에 정의된 필드만 필터링 (모델에 없는 필드 제거)
            valid_columns = {col.name for col in OptimizationResult.__table__.columns}
            # result_data에서 모델에 없는 필드 제거
            result_data = {k: v for k, v in result_data.items() if k in valid_columns}
            
            result = OptimizationResult(
                timestamp=timestamp,
                region_code=region_code,
                # 분배 비율
                decision_sell=decision.get('sell', 0.0),
                decision_hydrogen=decision.get('hydrogen', 0.0),
                decision_biochar=decision.get('biochar', 0.0),
                decision_storage=decision.get('storage', 0.0),
                # 점수
                score_sell=scores.get('sell'),
                score_hydrogen=scores.get('hydrogen'),
                score_biochar=scores.get('biochar'),
                score_storage=scores.get('storage'),
                # 가치
                value_sell=values.get('sell'),
                value_hydrogen=values.get('hydrogen'),
                value_biochar=values.get('biochar'),
                value_storage=values.get('storage'),
                # 탄소 영향
                carbon_impact_sell=carbon_impacts.get('sell', 0.0),
                carbon_impact_hydrogen=carbon_impacts.get('hydrogen'),
                carbon_impact_biochar=carbon_impacts.get('biochar'),
                carbon_impact_storage=carbon_impacts.get('storage', 0.0),
                # Reason codes (JSON 문자열로 저장)
                reason_codes=json.dumps(reason_codes),
                # 시스템 상태 추적 (정확도 향상용)
                previous_action=previous_action,
                last_startup_time=last_startup_time,
                current_runtime_hours=current_runtime_hours,
                # 나머지 필드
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
