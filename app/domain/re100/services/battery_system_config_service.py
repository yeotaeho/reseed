"""
배터리 시스템 설정 관리 서비스
- PDF 기반 계산값으로 컬럼 자동 업데이트
"""
import logging
from typing import Optional
from sqlalchemy.orm import Session

from models.battery_system_config import BatterySystemConfig
from repository.battery_repository import BatteryRepository

logger = logging.getLogger(__name__)


class BatterySystemConfigService:
    """배터리 시스템 설정 관리 서비스"""
    
    def __init__(self, db: Session):
        self.db = db
        self.repository = BatteryRepository(db)
    
    def update_calculated_values(
        self,
        config_id: Optional[int] = None,
        config_name: Optional[str] = None,
        region_code: Optional[str] = None
    ) -> Optional[BatterySystemConfig]:
        """
        PDF 기반 계산값으로 배터리 시스템 설정 업데이트
        
        Args:
            config_id: 설정 ID (우선순위 1)
            config_name: 설정 이름 (우선순위 2)
            region_code: 지역 코드 (활성 설정 조회, 우선순위 3)
        
        Returns:
            업데이트된 BatterySystemConfig 또는 None
        """
        try:
            # 설정 조회
            config = None
            
            if config_id:
                config = self.db.query(BatterySystemConfig).filter(
                    BatterySystemConfig.id == config_id
                ).first()
            elif config_name:
                config = self.repository.get_config_by_name(config_name)
            elif region_code:
                config = self.repository.get_active_config(region_code)
            else:
                # 활성 설정 조회 (지역 코드 없음)
                config = self.repository.get_active_config()
            
            if not config:
                logger.warning(
                    f"배터리 시스템 설정을 찾을 수 없습니다: "
                    f"config_id={config_id}, config_name={config_name}, region_code={region_code}"
                )
                return None
            
            # 계산값 업데이트
            updated_config = self.repository.update_config_calculated_values(config.id)
            
            return updated_config
        
        except Exception as e:
            logger.error(f"배터리 시스템 설정 계산값 업데이트 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            raise
    
    def update_all_active_configs(self) -> int:
        """
        모든 활성 배터리 시스템 설정의 계산값 업데이트
        
        Returns:
            업데이트된 설정 개수
        """
        try:
            active_configs = self.db.query(BatterySystemConfig).filter(
                BatterySystemConfig.is_active == True
            ).all()
            
            updated_count = 0
            for config in active_configs:
                try:
                    # 계산 모드가 하나라도 활성화되어 있으면 업데이트
                    if (config.use_calculated_efficiency or 
                        config.use_calculated_capacity or 
                        config.use_calculated_cycle_cost):
                        self.repository.update_config_calculated_values(config.id)
                        updated_count += 1
                except Exception as e:
                    logger.error(
                        f"배터리 시스템 설정 ID={config.id} 업데이트 실패: {str(e)}"
                    )
                    continue
            
            logger.info(f"배터리 시스템 설정 계산값 일괄 업데이트 완료: {updated_count}개")
            return updated_count
        
        except Exception as e:
            logger.error(f"배터리 시스템 설정 일괄 업데이트 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            raise

