"""
AI Orchestration 도메인 패키지
최적화 로직 및 에이전트 기능 제공

최적화됨:
- 3중 try-except 제거
- 단순화된 import
"""
import logging
from pathlib import Path
import importlib.util

logger = logging.getLogger(__name__)

_current_dir = Path(__file__).parent


def init_database():
    """
    AI 도메인 데이터베이스 초기화
    테이블 자동 생성
    """
    bases_path = _current_dir / "bases" / "ai_bases.py"
    
    if not bases_path.exists():
        logger.error(f"❌ ai_bases.py를 찾을 수 없습니다: {bases_path}")
        raise ImportError(f"ai_bases.py를 찾을 수 없습니다: {bases_path}")
    
    spec = importlib.util.spec_from_file_location("ai_bases", bases_path)
    if spec and spec.loader:
        ai_bases = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ai_bases)
        tables_created = ai_bases.create_tables()
        if tables_created:
            logger.info("✅ AI 테이블 생성 완료")
        else:
            logger.warning("⚠️ AI 테이블 생성 실패 또는 이미 존재")
        return tables_created
    else:
        logger.error(f"❌ ai_bases 모듈 로드 실패: {bases_path}")
        raise ImportError(f"ai_bases 모듈 로드 실패: {bases_path}")
