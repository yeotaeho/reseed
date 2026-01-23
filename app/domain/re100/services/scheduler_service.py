from apscheduler.schedulers.asyncio import AsyncIOScheduler
import logging

logger = logging.getLogger(__name__)


class EnergyDataScheduler:
    """
    RE100 도메인용 스케줄러.

    예전에는 프론트에서 받은 surplus 데이터를 10분마다 자동 저장했지만,
    해당 로직은 제거되었습니다. 현재는 예약 작업을 수행하지 않는
    빈 스케줄러로 남겨둡니다(향후 확장용).
    """

    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """스케줄러 시작 (현재는 예약 작업 없음)"""
        self.scheduler.start()
        logger.info("✅ RE100 스케줄러 시작 (예약 작업 없음)")

    def shutdown(self):
        """스케줄러 종료"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("RE100 스케줄러 종료")

