"""
통합 FastAPI 서버
- RE100, Green H2, Biochar, AI Orchestration 모든 도메인 통합
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import logging
import sys
from pathlib import Path

# 프로젝트 루트와 도메인 경로를 Python 경로에 추가
# app/main.py -> app -> reseed
# report_router.py와 동일한 패턴 사용
project_root = Path(__file__).parent.parent
app_dir = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(app_dir))
# 도메인별 경로 추가 (report_router.py와 동일한 패턴)
sys.path.insert(0, str(project_root / "app" / "domain" / "re100"))
sys.path.insert(0, str(project_root / "app" / "domain" / "greenh2.seoeunjin.com"))
sys.path.insert(0, str(project_root / "app" / "domain" / "biochar.seoeunjin.com"))
sys.path.insert(0, str(project_root / "app" / "domain" / "ai.seoeunjin.com"))

# 도메인별 라우터 import (경로 추가 후)
from app.api.v1.re100.report_router import router as report_router
from app.api.v1.h2_router import router as h2_router
from app.api.v1.carbon_router import router as carbon_router
from app.api.v1.re100.surplus_router import router as surplus_router
from app.api.v1.optimization_router import router as optimization_router

# 도메인별 스케줄러 import (각 도메인 경로를 다시 sys.path 맨 앞에 추가하여 import)
re100_domain = str(project_root / "app" / "domain" / "re100")
if re100_domain in sys.path:
    sys.path.remove(re100_domain)
sys.path.insert(0, re100_domain)
# re100 도메인 관련 모듈 다시 로드
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        del sys.modules[module_name]
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
        del sys.modules[module_name]
from services.scheduler_service import EnergyDataScheduler

greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
if greenh2_domain in sys.path:
    sys.path.remove(greenh2_domain)
sys.path.insert(0, greenh2_domain)
# greenh2 도메인 관련 모듈 다시 로드
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        del sys.modules[module_name]
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
        del sys.modules[module_name]
from services.h2_scheduler_service import H2DataScheduler

biochar_domain = str(project_root / "app" / "domain" / "biochar.seoeunjin.com")
if biochar_domain in sys.path:
    sys.path.remove(biochar_domain)
sys.path.insert(0, biochar_domain)
# biochar 도메인 관련 모듈 다시 로드
for module_name in list(sys.modules.keys()):
    if module_name in ['repository', 'models', 'bases', 'enums', 'services']:
        del sys.modules[module_name]
    elif any(module_name.startswith(prefix + '.') for prefix in ['repository', 'models', 'bases', 'enums', 'services']):
        del sys.modules[module_name]
from services.carbon_scheduler_service import CarbonDataScheduler

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 스케줄러 인스턴스 생성
re100_scheduler = EnergyDataScheduler()
h2_scheduler = H2DataScheduler()
carbon_scheduler = CarbonDataScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버 시작/종료 시 실행되는 함수"""
    # 서버 시작 시 모든 스케줄러 시작
    logger.info("🚀 통합 API 서버 시작")
    
    # 테이블 자동 생성 (각 도메인의 초기화 함수 사용)
    try:
        # RE100 도메인 테이블 생성 (DDL 사용)
        re100_domain = str(project_root / "app" / "domain" / "re100")
        # sys.path에 re100 도메인 경로 추가 (importlib 사용 전에 필요)
        if re100_domain not in sys.path:
            sys.path.insert(0, re100_domain)
        
        # importlib을 사용하여 명시적으로 re100 도메인의 __init__.py를 import
        import importlib.util
        re100_init_path = project_root / "app" / "domain" / "re100" / "__init__.py"
        if re100_init_path.exists():
            spec = importlib.util.spec_from_file_location("re100_init", re100_init_path)
            re100_init = importlib.util.module_from_spec(spec)
            # sys.path에 경로가 추가된 상태에서 실행
            spec.loader.exec_module(re100_init)
            re100_init.init_database()
        else:
            logger.warning(f"  ⚠️ RE100 __init__.py 파일을 찾을 수 없습니다: {re100_init_path}")
    except Exception as e:
        logger.warning(f"  ⚠️ RE100 테이블 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
    
    try:
        # Green H2 도메인 테이블 생성 (DDL 사용)
        greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
        # sys.path에 greenh2 도메인 경로 추가 (importlib 사용 전에 필요)
        if greenh2_domain not in sys.path:
            sys.path.insert(0, greenh2_domain)
        
        # importlib을 사용하여 명시적으로 greenh2 도메인의 __init__.py를 import
        import importlib.util
        greenh2_init_path = project_root / "app" / "domain" / "greenh2.seoeunjin.com" / "__init__.py"
        if greenh2_init_path.exists():
            spec = importlib.util.spec_from_file_location("greenh2_init", greenh2_init_path)
            greenh2_init = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(greenh2_init)
            greenh2_init.init_database()
        else:
            logger.warning(f"  ⚠️ Green H2 __init__.py 파일을 찾을 수 없습니다: {greenh2_init_path}")
    except Exception as e:
        logger.warning(f"  ⚠️ Green H2 테이블 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
    
    try:
        # Biochar 도메인 테이블 생성 (DDL 사용)
        biochar_domain = str(project_root / "app" / "domain" / "biochar.seoeunjin.com")
        # sys.path에 biochar 도메인 경로 추가 (importlib 사용 전에 필요)
        if biochar_domain not in sys.path:
            sys.path.insert(0, biochar_domain)
        
        # importlib을 사용하여 명시적으로 biochar 도메인의 __init__.py를 import
        import importlib.util
        biochar_init_path = project_root / "app" / "domain" / "biochar.seoeunjin.com" / "__init__.py"
        if biochar_init_path.exists():
            spec = importlib.util.spec_from_file_location("biochar_init", biochar_init_path)
            biochar_init = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(biochar_init)
            biochar_init.init_database()
        else:
            logger.warning(f"  ⚠️ Biochar __init__.py 파일을 찾을 수 없습니다: {biochar_init_path}")
    except Exception as e:
        logger.warning(f"  ⚠️ Biochar 테이블 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
    
    try:
        # AI 도메인 테이블 생성 (DDL 사용)
        ai_domain = str(project_root / "app" / "domain" / "ai.seoeunjin.com")
        # sys.path에 ai 도메인 경로 추가 (importlib 사용 전에 필요)
        if ai_domain not in sys.path:
            sys.path.insert(0, ai_domain)
        
        # importlib을 사용하여 명시적으로 ai 도메인의 __init__.py를 import
        import importlib.util
        ai_init_path = project_root / "app" / "domain" / "ai.seoeunjin.com" / "__init__.py"
        if ai_init_path.exists():
            spec = importlib.util.spec_from_file_location("ai_init", ai_init_path)
            ai_init = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ai_init)
            ai_init.init_database()
        else:
            logger.warning(f"  ⚠️ AI __init__.py 파일을 찾을 수 없습니다: {ai_init_path}")
    except Exception as e:
        logger.warning(f"  ⚠️ AI 테이블 생성 중 오류 (이미 존재할 수 있음): {str(e)}")
        import traceback
        logger.debug(traceback.format_exc())
    
    # RE100 스케줄러
    re100_scheduler.start()
    logger.info("  ✓ RE100 스케줄러 활성화 (10분 간격)")
    
    # Green H2 스케줄러 (5분 간격 수소 가격 크롤링, 1시간 간격 SMP API 호출)
    h2_scheduler.start()
    logger.info("  ✓ Green H2 스케줄러 활성화 (5분 간격 수소 가격 크롤링, 1시간 간격 SMP API 호출)")
    
    # Biochar 스케줄러
    carbon_scheduler.start()
    logger.info("  ✓ Biochar 스케줄러 활성화 (10분 간격)")
    
    logger.info("✅ 모든 서비스 준비 완료")
    
    yield
    
    # 서버 종료 시 모든 스케줄러 종료
    logger.info("🛑 서버 종료 중...")
    re100_scheduler.shutdown()
    h2_scheduler.shutdown()
    carbon_scheduler.shutdown()
    logger.info("✅ 모든 스케줄러 종료 완료")

app = FastAPI(
    title="Seoeunjin.com Integrated API",
    description="RE100, Green H2, Biochar, AI Orchestration 통합 API 서버",
    version="1.0.0",
    lifespan=lifespan
)

# GZip 압축 미들웨어 (응답 크기 1KB 이상만 압축)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# CORS 설정 (프론트엔드와 통신용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "https://www.seoeunjin.com",
        "http://www.seoeunjin.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 라우터 등록
app.include_router(report_router)  # /api/v1/reports
app.include_router(h2_router)      # /api/v1/h2
app.include_router(carbon_router)  # /api/v1/carbon
app.include_router(surplus_router) # /api/v1/surplus
app.include_router(optimization_router)  # /api/v1/optimization

@app.get("/")
async def root():
    return {
        "message": "Seoeunjin.com Integrated API Server",
        "status": "running",
        "services": {
            "re100": "/api/v1/reports",
            "green_h2": "/api/v1/h2",
            "biochar": "/api/v1/carbon",
            "surplus_calculator": "/api/v1/surplus",
            "optimization": "/api/v1/optimization",
        },
        "docs": "/docs"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "schedulers": {
            "re100": re100_scheduler is not None,
            "green_h2": h2_scheduler is not None,
            "biochar": carbon_scheduler is not None,
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

