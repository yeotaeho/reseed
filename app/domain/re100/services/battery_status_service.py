"""
배터리 상태 관리 서비스
- SOC 계산 및 업데이트
- 사용 가능한 용량 계산
- 예상 미래 SMP 예측
"""
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from sqlalchemy.orm import Session

from models.battery_status import BatteryStatus
from models.battery_system_config import BatterySystemConfig
from repository.battery_repository import BatteryRepository

logger = logging.getLogger(__name__)

# Green H2 도메인 경로를 한 번만 설정 (모듈 레벨)
_greenh2_initialized = False

def _init_greenh2_path():
    """Green H2 도메인 경로 초기화 (한 번만 실행)"""
    global _greenh2_initialized
    if _greenh2_initialized:
        return
    
    import sys
    from pathlib import Path
    
    current_file = Path(__file__)
    project_root = current_file.parent.parent.parent.parent.parent
    greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
    
    if greenh2_domain not in sys.path:
        sys.path.insert(0, greenh2_domain)
    
    _greenh2_initialized = True


class BatteryStatusService:
    """배터리 상태 관리 서비스"""
    
    def __init__(self, db: Session):
        self.db = db
        self.repository = BatteryRepository(db)
    
    def calculate_expected_future_smp(
        self,
        current_smp: float,
        region_code: str,
        forecast_hours: int = 6,
        current_time: Optional[datetime] = None
    ) -> float:
        """
        KEPCO API를 활용하여 예상 미래 SMP 계산
        
        Args:
            current_smp: 현재 SMP (원/kWh)
            region_code: 지역 코드
            forecast_hours: 예측 시간 (시간)
            current_time: 현재 시간 (기본값: 현재)
        
        Returns:
            예상 미래 SMP (원/kWh)
        """
        if current_time is None:
            current_time = datetime.now()
        
        try:
            # Green H2 도메인의 SMP 서비스 import (동적 로드)
            import sys
            import importlib.util
            import types
            from pathlib import Path
            
            project_root = Path(__file__).parent.parent.parent.parent.parent
            greenh2_domain = str(project_root / "app" / "domain" / "greenh2.seoeunjin.com")
            
            # sys.path에 추가
            if greenh2_domain not in sys.path:
                sys.path.insert(0, greenh2_domain)
            
            # Green H2 도메인의 패키지들을 sys.modules에 등록 (smp_service의 의존성 해결)
            greenh2_bases_path = project_root / "app" / "domain" / "greenh2.seoeunjin.com" / "bases"
            greenh2_repository_path = project_root / "app" / "domain" / "greenh2.seoeunjin.com" / "repository"
            greenh2_enums_path = project_root / "app" / "domain" / "greenh2.seoeunjin.com" / "enums"
            greenh2_models_path = project_root / "app" / "domain" / "greenh2.seoeunjin.com" / "models"
            
            # bases 패키지 등록
            if "bases" not in sys.modules:
                bases_package = types.ModuleType("bases")
                bases_package.__path__ = [str(greenh2_bases_path)]
                sys.modules["bases"] = bases_package
            else:
                existing_bases = sys.modules["bases"]
                if hasattr(existing_bases, "__path__"):
                    if str(greenh2_bases_path) not in existing_bases.__path__:
                        existing_bases.__path__.insert(0, str(greenh2_bases_path))
            
            # bases.greenh2_bases 모듈 로드
            greenh2_bases_file = greenh2_bases_path / "greenh2_bases.py"
            if greenh2_bases_file.exists():
                bases_spec = importlib.util.spec_from_file_location("bases.greenh2_bases", greenh2_bases_file)
                if bases_spec and bases_spec.loader:
                    greenh2_bases_module = importlib.util.module_from_spec(bases_spec)
                    greenh2_bases_module.__file__ = str(greenh2_bases_file)
                    greenh2_bases_module.__package__ = "bases"
                    bases_spec.loader.exec_module(greenh2_bases_module)
                    sys.modules["bases.greenh2_bases"] = greenh2_bases_module
            
            # models 패키지 등록 (h2_repository가 models를 사용하므로 필요)
            if "models" not in sys.modules:
                models_package = types.ModuleType("models")
                models_package.__path__ = [str(greenh2_models_path)]
                sys.modules["models"] = models_package
            else:
                existing_models = sys.modules["models"]
                if hasattr(existing_models, "__path__"):
                    if str(greenh2_models_path) not in existing_models.__path__:
                        existing_models.__path__.insert(0, str(greenh2_models_path))
            
            # repository 패키지 등록
            if "repository" not in sys.modules:
                repository_package = types.ModuleType("repository")
                repository_package.__path__ = [str(greenh2_repository_path)]
                sys.modules["repository"] = repository_package
            else:
                existing_repository = sys.modules["repository"]
                if hasattr(existing_repository, "__path__"):
                    if str(greenh2_repository_path) not in existing_repository.__path__:
                        existing_repository.__path__.insert(0, str(greenh2_repository_path))
            
            # enums 패키지 등록
            if "enums" not in sys.modules:
                enums_package = types.ModuleType("enums")
                enums_package.__path__ = [str(greenh2_enums_path)]
                sys.modules["enums"] = enums_package
            else:
                existing_enums = sys.modules["enums"]
                if hasattr(existing_enums, "__path__"):
                    if str(greenh2_enums_path) not in existing_enums.__path__:
                        existing_enums.__path__.insert(0, str(greenh2_enums_path))
            
            # importlib.util로 직접 모듈 로드
            smp_service_path = project_root / "app" / "domain" / "greenh2.seoeunjin.com" / "services" / "smp_service.py"
            spec = importlib.util.spec_from_file_location("smp_service", smp_service_path)
            if spec and spec.loader:
                smp_service_module = importlib.util.module_from_spec(spec)
                smp_service_module.__file__ = str(smp_service_path)
                smp_service_module.__package__ = "services"
                spec.loader.exec_module(smp_service_module)
                fetch_smp_from_api = smp_service_module.fetch_smp_from_api
            else:
                raise ImportError(f"Could not load smp_service from {smp_service_path}")
            
            # 지역에 따라 육지/제주 구분
            area = "제주" if region_code == "KR-JJ" else "육지"
            
            # API에서 시간대별 SMP 데이터 가져오기
            api_items = fetch_smp_from_api(date=current_time, area=area)
            
            if not api_items:
                logger.warning("SMP API에서 데이터를 받지 못했습니다. 기본 추정값 사용")
                return self._estimate_future_smp_by_current(current_smp)
            
            # 현재 시간 이후 forecast_hours 시간의 SMP 추출
            current_hour = current_time.hour
            future_smp_values = []
            
            for item in api_items:
                # 시간 필드 확인
                hour_field = item.get('hour') or item.get('tradeHour') or item.get('time')
                if not hour_field:
                    continue
                
                try:
                    item_hour = int(hour_field)
                except (ValueError, TypeError):
                    continue
                
                # 현재 시간 이후 forecast_hours 시간 범위 내
                if current_hour < item_hour <= (current_hour + forecast_hours):
                    # SMP 필드 확인
                    smp_fields = ['smp', 'smpPrice', 'systemMarginalPrice', 'price']
                    smp_value = None
                    
                    for field in smp_fields:
                        if field in item:
                            try:
                                smp_value = float(item[field])
                                break
                            except (ValueError, TypeError):
                                continue
                    
                    if smp_value and smp_value > 0:
                        future_smp_values.append(smp_value)
            
            if future_smp_values:
                # 평균 계산
                expected_future_smp = sum(future_smp_values) / len(future_smp_values)
                logger.info(
                    f"예상 미래 SMP 계산 완료: {len(future_smp_values)}개 데이터 기반, "
                    f"평균={expected_future_smp:.2f}원/kWh"
                )
                return expected_future_smp
            else:
                logger.warning("미래 시간대의 SMP 데이터를 찾지 못했습니다. 기본 추정값 사용")
                return self._estimate_future_smp_by_current(current_smp)
        
        except Exception as e:
            logger.error(f"예상 미래 SMP 계산 실패: {str(e)}")
            import traceback
            logger.debug(traceback.format_exc())
            return self._estimate_future_smp_by_current(current_smp)
    
    def _estimate_future_smp_by_current(self, current_smp: float) -> float:
        """
        현재 SMP 기반으로 미래 SMP 추정 (API 실패 시 폴백)
        
        Args:
            current_smp: 현재 SMP (원/kWh)
        
        Returns:
            추정된 미래 SMP (원/kWh)
        """
        if current_smp < 50.0:
            # SMP가 매우 낮으면 미래 상승 가능성 높음
            return current_smp * 1.5
        elif current_smp > 150.0:
            # SMP가 높으면 미래 하락 가능성
            return current_smp * 0.9
        else:
            # 기본값: 현재의 1.2배
            return current_smp * 1.2
    
    def calculate_available_capacity(
        self,
        capacity_kwh: float,
        soc_pct: float
    ) -> float:
        """
        사용 가능한 배터리 용량 계산
        
        Args:
            capacity_kwh: 배터리 총 용량 (kWh)
            soc_pct: 현재 충전 상태 (%)
        
        Returns:
            사용 가능한 용량 (kWh)
        """
        # 최대 95%까지만 충전 가능하다고 가정
        available_capacity = capacity_kwh * (95.0 - soc_pct) / 100.0
        return max(0.0, available_capacity)
    
    def calculate_soc_after_action(
        self,
        previous_soc_pct: float,
        capacity_kwh: float,
        action: str,
        energy_kwh: float = 0.0
    ) -> float:
        """
        충방전 후 SOC 계산
        
        Args:
            previous_soc_pct: 이전 SOC (%)
            capacity_kwh: 배터리 총 용량 (kWh)
            action: 행동 ('STORE_BATTERY', 'DISCHARGE', 또는 기타)
            energy_kwh: 충전/방전된 에너지 (kWh)
        
        Returns:
            새로운 SOC (%)
        """
        if action == 'STORE_BATTERY' and energy_kwh > 0:
            # 충전: SOC 증가
            soc_increase = (energy_kwh / capacity_kwh) * 100.0
            new_soc = min(95.0, previous_soc_pct + soc_increase)
            logger.info(
                f"SOC 업데이트 (충전): {previous_soc_pct:.2f}% -> {new_soc:.2f}% "
                f"(+{soc_increase:.2f}%, {energy_kwh:.2f}kWh)"
            )
            return new_soc
        elif action == 'DISCHARGE' and energy_kwh > 0:
            # 방전: SOC 감소
            soc_decrease = (energy_kwh / capacity_kwh) * 100.0
            new_soc = max(5.0, previous_soc_pct - soc_decrease)
            logger.info(
                f"SOC 업데이트 (방전): {previous_soc_pct:.2f}% -> {new_soc:.2f}% "
                f"(-{soc_decrease:.2f}%, {energy_kwh:.2f}kWh)"
            )
            return new_soc
        else:
            # 변화 없음
            return previous_soc_pct
    
    def create_or_update_status(
        self,
        region_code: str,
        battery_config: BatterySystemConfig,
        current_smp: float,
        previous_status: Optional[BatteryStatus] = None,
        optimization_result: Optional[Dict] = None,
        forecast_hours: int = 6
    ) -> BatteryStatus:
        """
        배터리 상태 생성 또는 업데이트
        
        Args:
            region_code: 지역 코드
            battery_config: 배터리 시스템 설정
            current_smp: 현재 SMP (원/kWh)
            previous_status: 이전 배터리 상태 (없으면 초기값 사용)
            optimization_result: 최적화 결과 (충방전 정보 포함)
            forecast_hours: 예측 시간 (시간)
        
        Returns:
            생성된 배터리 상태
        """
        try:
            # 1. SOC 계산
            if previous_status:
                previous_soc = previous_status.soc_pct
            else:
                previous_soc = battery_config.current_soc_pct or 60.0
            
            # 최적화 결과에서 충방전 정보 추출
            action = None
            storage_kwh = 0.0
            
            if optimization_result:
                decision = optimization_result.get('decision', {})
                storage_ratio = decision.get('storage', 0.0)
                
                if storage_ratio > 0:
                    # 배터리 저장이 결정된 경우
                    action = 'STORE_BATTERY'
                    storage_kwh = optimization_result.get('storage_kwh', 0.0)
                    # TODO: 방전 로직은 향후 구현
                    # elif discharge_ratio > 0:
                    #     action = 'DISCHARGE'
                    #     discharge_kwh = ...
            
            # SOC 업데이트
            capacity_kwh = battery_config.capacity_kwh or 1000.0
            new_soc = self.calculate_soc_after_action(
                previous_soc_pct=previous_soc,
                capacity_kwh=capacity_kwh,
                action=action or 'NONE',
                energy_kwh=storage_kwh
            )
            
            # 2. 사용 가능한 용량 계산
            available_capacity_kwh = self.calculate_available_capacity(
                capacity_kwh=capacity_kwh,
                soc_pct=new_soc
            )
            
            # 3. 예상 미래 SMP 계산
            expected_future_smp = self.calculate_expected_future_smp(
                current_smp=current_smp,
                region_code=region_code,
                forecast_hours=forecast_hours
            )
            
            # 4. 배터리 상태 생성
            battery_status = self.repository.create_status(
                region_code=region_code,
                soc_pct=new_soc,
                available_capacity_kwh=available_capacity_kwh,
                expected_future_smp=expected_future_smp,
                forecast_hours=forecast_hours
            )
            
            logger.info(
                f"배터리 상태 생성 완료: region={region_code}, "
                f"soc={new_soc:.2f}%, available={available_capacity_kwh:.2f}kWh, "
                f"expected_smp={expected_future_smp:.2f}원/kWh"
            )
            
            return battery_status
        
        except Exception as e:
            logger.error(f"배터리 상태 생성/업데이트 실패: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            raise

