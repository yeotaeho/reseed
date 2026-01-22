from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from api.v1.h2_router import router as h2_router, set_scheduler
from services.h2_scheduler_service import H2DataScheduler

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 스케줄러 인스턴스 생성
scheduler = H2DataScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버 시작/종료 시 실행되는 함수"""
    # 서버 시작 시 스케줄러 시작
    scheduler.start()
    set_scheduler(scheduler)  # API 라우터에 스케줄러 전달
    logger.info("🚀 수소 API 서버 시작 - 백엔드 스케줄러 활성화 (10분 간격 자동 저장)")
    
    yield
    
    # 서버 종료 시 스케줄러 종료
    scheduler.shutdown()
    logger.info("수소 API 서버 종료")

app = FastAPI(
    title="Green H2 API",
    description="그린수소 시장 지표 API",
    version="1.0.0",
    lifespan=lifespan
)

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
app.include_router(h2_router)

@app.get("/")
async def root():
    return {"message": "Green H2 API Server", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)

