"""
최적화 결과 레포지토리

최적화됨:
- 불필요한 import 제거
- 코드 정리
"""
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import desc
from datetime import datetime
from typing import Optional, List
import logging
import json
from pathlib import Path
import importlib.util

logger = logging.getLogger(__name__)

# OptimizationResult 모델 로드
_current_dir = Path(__file__).parent.parent
_model_path = _current_dir / "models" / "optimization_result.py"

if _model_path.exists():
    spec = importlib.util.spec_from_file_location("optimization_result_model", _model_path)
    if spec and spec.loader:
        _model_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_model_module)
        OptimizationResult = _model_module.OptimizationResult
    else:
        raise ImportError(f"optimization_result 모듈 로드 실패: {_model_path}")
else:
    raise ImportError(f"optimization_result.py를 찾을 수 없습니다: {_model_path}")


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
            
            # result_data 복사 (원본 수정 방지)
            data = dict(result_data)
            
            # decision, scores, values, carbon_impacts, reason_codes 처리
            decision = data.pop('decision', {})
            scores = data.pop('scores', {})
            values = data.pop('values', {})
            carbon_impacts = data.pop('carbon_impacts', {})
            reason_codes = data.pop('reason_codes', [])
            
            # 시스템 상태 추적 필드 처리
            data.pop('previous_action', None)
            last_startup_time_str = data.pop('last_startup_time', None)
            if last_startup_time_str and isinstance(last_startup_time_str, str) and last_startup_time is None:
                try:
                    last_startup_time = datetime.fromisoformat(last_startup_time_str.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    pass
            
            current_runtime_hours_from_data = data.pop('current_runtime_hours', None)
            if current_runtime_hours is None and current_runtime_hours_from_data is not None:
                current_runtime_hours = current_runtime_hours_from_data
            
            # OptimizationResult 모델에 정의된 필드만 필터링
            valid_columns = {col.name for col in OptimizationResult.__table__.columns}
            data = {k: v for k, v in data.items() if k in valid_columns}
            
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
                # 시스템 상태 추적
                previous_action=previous_action,
                last_startup_time=last_startup_time,
                current_runtime_hours=current_runtime_hours,
                # 나머지 필드
                **data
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
