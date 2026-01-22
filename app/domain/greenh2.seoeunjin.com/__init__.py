"""
Green H2 도메인 패키지
수소 시장 지표 관련 기능 제공
"""

def init_database():
    """
    Green H2 도메인 데이터베이스 초기화
    테이블 자동 생성 및 초기 설정
    """
    try:
        # 상대 import 시도
        from .bases.greenh2_bases import create_tables
        return create_tables()
    except ImportError:
        # 절대 import 시도 (sys.path에 경로가 추가된 경우)
        try:
            from bases.greenh2_bases import create_tables
            return create_tables()
        except ImportError as e:
            # 직접 경로로 import
            import sys
            from pathlib import Path
            import importlib.util
            
            # 현재 파일의 디렉토리 경로
            current_dir = Path(__file__).parent
            bases_path = current_dir / "bases" / "greenh2_bases.py"
            
            if bases_path.exists():
                spec = importlib.util.spec_from_file_location("greenh2_bases", bases_path)
                greenh2_bases = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(greenh2_bases)
                return greenh2_bases.create_tables()
            else:
                raise ImportError(f"greenh2_bases.py를 찾을 수 없습니다: {bases_path}") from e
