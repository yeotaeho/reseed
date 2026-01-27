from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging
import sys
from pathlib import Path
import importlib.util

logger = logging.getLogger(__name__)


class H2DataScheduler:
    """
    Green H2 도메인용 스케줄러.
    
    - SMP 데이터: 1시간 간격 (API 호출)
    - 수소 가격: 5분 간격 (웹 크롤링)
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """스케줄러 시작 (자동 작업 없음 - 저장 버튼 클릭 시에만 실행)"""
        self.scheduler.start()
        logger.info("✅ Green H2 스케줄러 시작 (자동 작업 없음 - 저장 버튼 클릭 시에만 실행)")

    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Green H2 스케줄러 종료")

