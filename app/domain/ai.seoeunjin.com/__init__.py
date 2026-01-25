"""
AI Orchestration 도메인 패키지
최적화 로직 및 에이전트 기능 제공
"""
import logging
import sys
from pathlib import Path
import importlib.util

logger = logging.getLogger(__name__)

def init_database():
    """
    AI 도메인 데이터베이스 초기화
    테이블 자동 생성
    """
    current_dir = Path(__file__).parent
    
    # 함수 시작 부분에서 sys.path 설정
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))

    # 테이블 생성
    try:
        # 상대 import 시도
        from .bases.ai_bases import create_tables
        tables_created = create_tables()
        if tables_created:
            logger.info("✅ AI 테이블 생성 완료 (상대 import)")
        else:
            logger.warning("⚠️ AI 테이블 생성 실패 또는 이미 존재 (상대 import)")
        return tables_created
    except ImportError:
        # 절대 import 시도
        try:
            from bases.ai_bases import create_tables
            tables_created = create_tables()
            if tables_created:
                logger.info("✅ AI 테이블 생성 완료 (절대 import)")
            else:
                logger.warning("⚠️ AI 테이블 생성 실패 또는 이미 존재 (절대 import)")
            return tables_created
        except ImportError as e:
            # 직접 경로로 import
            bases_path = current_dir / "bases" / "ai_bases.py"
            
            if bases_path.exists():
                spec = importlib.util.spec_from_file_location("ai_bases", bases_path)
                ai_bases = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(ai_bases)
                tables_created = ai_bases.create_tables()
                if tables_created:
                    logger.info("✅ AI 테이블 생성 완료 (직접 경로)")
                else:
                    logger.warning("⚠️ AI 테이블 생성 실패 또는 이미 존재 (직접 경로)")
                return tables_created
            else:
                logger.error(f"❌ ai_bases.py를 찾을 수 없습니다: {bases_path}")
                raise ImportError(f"ai_bases.py를 찾을 수 없습니다: {bases_path}") from e
