"""잉여 전력 계산 통합 서비스"""
from sqlalchemy.orm import Session
from typing import Dict, Optional
import logging
from datetime import datetime

# 모듈 레벨에서 import (scheduler_service.py와 동일한 패턴)
try:
    from repository.power_capacity_repository import PowerCapacityRepository
    from repository.re100_repository import RE100Repository
    from services.wind_calculator import WindCalculator
    from services.solar_calculator import SolarCalculator
    from services.kepco_api_service import KepcoAPIService
    from enums.region_code import RegionCode
except ImportError:
    # 상대 import 시도
    try:
        from ..repository.power_capacity_repository import PowerCapacityRepository
        from ..repository.re100_repository import RE100Repository
        from ..services.wind_calculator import WindCalculator
        from ..services.solar_calculator import SolarCalculator
        from ..services.kepco_api_service import KepcoAPIService
        from ..enums.region_code import RegionCode
    except ImportError:
        # 절대 경로로 import 시도
        import sys
        from pathlib import Path
        
        current_dir = Path(__file__).parent.parent
        if str(current_dir) not in sys.path:
            sys.path.insert(0, str(current_dir))
        
        from repository.power_capacity_repository import PowerCapacityRepository
        from repository.re100_repository import RE100Repository
        from services.wind_calculator import WindCalculator
        from services.solar_calculator import SolarCalculator
        from services.kepco_api_service import KepcoAPIService
        from enums.region_code import RegionCode

logger = logging.getLogger(__name__)

class SurplusService:
    """잉여 전력 계산 및 저장 서비스"""
    
    def __init__(self, db: Session):
        self.db = db
        
        self.capacity_repo = PowerCapacityRepository(db)
        self.re100_repo = RE100Repository(db)
        self.wind_calc = WindCalculator()
        self.solar_calc = SolarCalculator()
        self.kepco_api = KepcoAPIService()
        self.region_code_enum = RegionCode
    
    def calculate_wind_surplus(
        self,
        region: str,
        wind_speed: float,
        current_demand: Optional[float] = None,
        save_to_db: bool = True,
        use_realtime_demand: bool = True
    ) -> Dict:
        """
        풍력 발전 잉여 전력 계산 및 저장
        
        Args:
            region: 지역명 (예: '강원도 태백시')
            wind_speed: 풍속 (m/s)
            current_demand: 현재 지역 전력 수요 (MW). None이면 실시간 조회
            save_to_db: DB에 저장할지 여부
            use_realtime_demand: 실시간 전력 수요 사용 여부 (기본값: True)
        
        Returns:
            계산 결과 딕셔너리
        """
        # 1. 설비 용량 조회
        installed_capacity = self.capacity_repo.get_wind_capacity(region)
        
        if installed_capacity is None:
            return {
                "error": "해당 지역의 풍력 설비 데이터를 찾을 수 없습니다",
                "region": region
            }
        
        # 2. 전력 수요 조회 (실시간 또는 파라미터 사용)
        if current_demand is None or use_realtime_demand:
            try:
                regional_demand = self.kepco_api.get_regional_demand(region)
                if current_demand is None:
                    current_demand = regional_demand
                else:
                    # 파라미터와 실시간 데이터 모두 있는 경우, 실시간 데이터 우선
                    logger.info(
                        f"실시간 전력 수요 사용: {regional_demand:.2f} MW "
                        f"(파라미터 값: {current_demand:.2f} MW 무시)"
                    )
                    current_demand = regional_demand
                demand_source = "realtime_api"
            except Exception as e:
                logger.warning(f"실시간 전력 수요 조회 실패: {str(e)}. 파라미터 값을 사용합니다.")
                if current_demand is None:
                    # 파라미터도 없으면 기본값 사용
                    current_demand = self.kepco_api.DEFAULT_DEMAND_MW * 0.004  # 기본 지역 비율
                    logger.warning(f"기본값 사용: {current_demand:.2f} MW")
                demand_source = "parameter_or_default"
        else:
            demand_source = "parameter"
        
        # 3. 예상 발전량 계산
        generation_result = self.wind_calc.calculate_generation(
            installed_capacity,
            wind_speed
        )
        
        expected_generation = generation_result['expected_generation_mw']
        
        # 4. 잉여 전력 계산
        surplus_mw = expected_generation - current_demand
        actual_surplus = max(0, surplus_mw)
        
        # 4. 잉여 지속 시간 추정 (간단한 모델: 풍속이 유지된다고 가정)
        # 실제로는 기상 예보 데이터를 활용해야 함
        if actual_surplus > 0:
            # 풍속에 따라 지속 시간 추정 (풍속이 높을수록 더 오래 유지)
            if wind_speed >= self.wind_calc.RATED_SPEED:
                duration_hours = 3.0  # 정격 풍속 이상: 3시간
            elif wind_speed >= 8.0:
                duration_hours = 2.0  # 중간 풍속: 2시간
            else:
                duration_hours = 1.0  # 낮은 풍속: 1시간
        else:
            duration_hours = 0.0
        
        # 5. DB에 저장
        saved_report_id = None
        if save_to_db:
            try:
                region_code = self.region_code_enum.from_region_name(region)
                
                report = self.re100_repo.create_report(
                    region=region,
                    region_code=region_code,
                    energy_type="wind",
                    installed_capacity_mw=installed_capacity,
                    expected_generation_mw=expected_generation,
                    current_demand_mw=current_demand,
                    demand_source=demand_source,
                    surplus_mw=actual_surplus,
                    surplus_power_mw=actual_surplus,
                    surplus_duration_hours=duration_hours,
                    is_curtailment_risk=actual_surplus > 0,
                    efficiency=round(generation_result['efficiency'] * 100, 1)
                )
                
                saved_report_id = report.id
                logger.info(
                    f"✅ 풍력 잉여전력 DB 저장 완료: "
                    f"ID={report.id}, region={region}, "
                    f"surplus={actual_surplus}MW, duration={duration_hours}h"
                )
            except Exception as e:
                logger.error(f"❌ DB 저장 실패: {str(e)}")
        
        # 6. 결과 반환
        return {
            "region": region,
            "energy_type": "wind",
            "installed_capacity_mw": round(installed_capacity, 2),
            "wind_speed_ms": wind_speed,
            "efficiency": round(generation_result['efficiency'] * 100, 1),
            "expected_generation_mw": expected_generation,
            "current_demand_mw": round(current_demand, 2),
            "demand_source": demand_source,  # "realtime_api", "parameter", "parameter_or_default"
            "surplus_mw": round(actual_surplus, 2),
            "surplus_duration_hours": duration_hours,
            "is_curtailment_risk": actual_surplus > 0,
            "saved_to_db": save_to_db,
            "report_id": saved_report_id,
            "timestamp": datetime.now().isoformat()
        }
    
    def calculate_solar_surplus(
        self,
        region: str,
        irradiance: float,
        current_demand: Optional[float] = None,
        cloud_cover: float = 0.0,
        save_to_db: bool = True,
        use_realtime_demand: bool = True
    ) -> Dict:
        """
        태양광 발전 잉여 전력 계산 및 저장
        
        Args:
            region: 지역명
            irradiance: 일사량 (W/m²)
            current_demand: 현재 지역 전력 수요 (MW). None이면 실시간 조회
            cloud_cover: 구름량 (0.0 ~ 1.0)
            save_to_db: DB에 저장할지 여부
            use_realtime_demand: 실시간 전력 수요 사용 여부 (기본값: True)
        
        Returns:
            계산 결과 딕셔너리
        """
        # 1. 설비 용량 조회
        installed_capacity = self.capacity_repo.get_solar_capacity(region)
        
        if installed_capacity is None:
            return {
                "error": "해당 지역의 태양광 설비 데이터를 찾을 수 없습니다",
                "region": region
            }
        
        # 2. 전력 수요 조회 (실시간 또는 파라미터 사용)
        if current_demand is None or use_realtime_demand:
            try:
                regional_demand = self.kepco_api.get_regional_demand(region)
                if current_demand is None:
                    current_demand = regional_demand
                else:
                    # 파라미터와 실시간 데이터 모두 있는 경우, 실시간 데이터 우선
                    logger.info(
                        f"실시간 전력 수요 사용: {regional_demand:.2f} MW "
                        f"(파라미터 값: {current_demand:.2f} MW 무시)"
                    )
                    current_demand = regional_demand
                demand_source = "realtime_api"
            except Exception as e:
                logger.warning(f"실시간 전력 수요 조회 실패: {str(e)}. 파라미터 값을 사용합니다.")
                if current_demand is None:
                    # 파라미터도 없으면 기본값 사용
                    current_demand = self.kepco_api.DEFAULT_DEMAND_MW * 0.004  # 기본 지역 비율
                    logger.warning(f"기본값 사용: {current_demand:.2f} MW")
                demand_source = "parameter_or_default"
        else:
            demand_source = "parameter"
        
        # 3. 예상 발전량 계산
        current_hour = datetime.now().hour
        generation_result = self.solar_calc.calculate_generation(
            installed_capacity,
            irradiance,
            hour=current_hour,
            cloud_cover=cloud_cover
        )
        
        expected_generation = generation_result['expected_generation_mw']
        
        # 4. 잉여 전력 계산
        surplus_mw = expected_generation - current_demand
        actual_surplus = max(0, surplus_mw)
        
        # 4. 잉여 지속 시간 추정 (태양광은 시간대에 따라 다름)
        if actual_surplus > 0:
            # 정오 부근(11-14시)에는 더 오래 지속
            if 11 <= current_hour <= 14:
                duration_hours = 3.0
            elif 9 <= current_hour <= 16:
                duration_hours = 2.0
            else:
                duration_hours = 1.0
            
            # 구름량이 많으면 지속 시간 감소
            duration_hours *= (1.0 - cloud_cover * 0.5)
        else:
            duration_hours = 0.0
        
        # 5. DB에 저장
        saved_report_id = None
        if save_to_db:
            try:
                region_code = self.region_code_enum.from_region_name(region)
                
                report = self.re100_repo.create_report(
                    region=region,
                    region_code=region_code,
                    energy_type="solar",
                    installed_capacity_mw=installed_capacity,
                    expected_generation_mw=expected_generation,
                    current_demand_mw=current_demand,
                    demand_source=demand_source,
                    surplus_mw=actual_surplus,
                    surplus_power_mw=actual_surplus,
                    surplus_duration_hours=duration_hours,
                    is_curtailment_risk=actual_surplus > 0,
                    efficiency=round(generation_result['efficiency'] * 100, 1)
                )
                
                saved_report_id = report.id
                logger.info(
                    f"✅ 태양광 잉여전력 DB 저장 완료: "
                    f"ID={report.id}, region={region}, "
                    f"surplus={actual_surplus}MW, duration={duration_hours}h"
                )
            except Exception as e:
                logger.error(f"❌ DB 저장 실패: {str(e)}")
        
        # 6. 결과 반환
        return {
            "region": region,
            "energy_type": "solar",
            "installed_capacity_mw": round(installed_capacity, 2),
            "irradiance_wm2": irradiance,
            "cloud_cover": cloud_cover,
            "hour": current_hour,
            "efficiency": round(generation_result['efficiency'] * 100, 1),
            "expected_generation_mw": expected_generation,
            "current_demand_mw": round(current_demand, 2),
            "demand_source": demand_source,  # "realtime_api", "parameter", "parameter_or_default"
            "surplus_mw": round(actual_surplus, 2),
            "surplus_duration_hours": round(duration_hours, 2),
            "is_curtailment_risk": actual_surplus > 0,
            "saved_to_db": save_to_db,
            "report_id": saved_report_id,
            "timestamp": datetime.now().isoformat()
        }
    
    def calculate_combined_surplus(
        self,
        region: str,
        wind_speed: float,
        irradiance: float,
        current_demand: Optional[float] = None,
        cloud_cover: float = 0.0,
        save_to_db: bool = True,
        use_realtime_demand: bool = True
    ) -> Dict:
        """
        풍력과 태양광의 합산 잉여 전력 계산 및 저장
        
        Args:
            region: 지역명 (예: '경기도 안산시')
            wind_speed: 풍속 (m/s)
            irradiance: 일사량 (W/m²)
            current_demand: 현재 지역 전력 수요 (MW). None이면 실시간 조회
            cloud_cover: 구름량 (0.0 ~ 1.0)
            save_to_db: DB에 저장할지 여부
            use_realtime_demand: 실시간 전력 수요 사용 여부 (기본값: True)
        
        Returns:
            합산된 계산 결과 딕셔너리
        """
        # 1. 풍력과 태양광 각각 계산 (개별 저장은 하지 않음)
        wind_result = self.calculate_wind_surplus(
            region, wind_speed, current_demand, 
            save_to_db=False, use_realtime_demand=use_realtime_demand
        )
        
        solar_result = self.calculate_solar_surplus(
            region, irradiance, current_demand, cloud_cover,
            save_to_db=False, use_realtime_demand=use_realtime_demand
        )
        
        # 에러 체크
        if "error" in wind_result or "error" in solar_result:
            errors = []
            if "error" in wind_result:
                errors.append(f"풍력: {wind_result['error']}")
            if "error" in solar_result:
                errors.append(f"태양광: {solar_result['error']}")
            return {
                "error": "; ".join(errors),
                "region": region
            }
        
        # 2. 합산 계산
        wind_installed = wind_result.get("installed_capacity_mw", 0)
        solar_installed = solar_result.get("installed_capacity_mw", 0)
        total_installed_capacity = wind_installed + solar_installed
        
        wind_generation = wind_result.get("expected_generation_mw", 0)
        solar_generation = solar_result.get("expected_generation_mw", 0)
        total_expected_generation = wind_generation + solar_generation
        
        # 전력 수요는 한 번만 조회 (둘 다 같은 값 사용)
        current_demand_value = wind_result.get("current_demand_mw", 0)
        demand_source = wind_result.get("demand_source", "realtime_api")
        
        # 합산 잉여 전력
        total_surplus = total_expected_generation - current_demand_value
        actual_total_surplus = max(0, total_surplus)
        
        # 지속 시간은 더 긴 쪽을 사용
        wind_duration = wind_result.get("surplus_duration_hours", 0)
        solar_duration = solar_result.get("surplus_duration_hours", 0)
        duration_hours = max(wind_duration, solar_duration)
        
        # 3. DB에 저장 (합산 결과)
        saved_report_id = None
        if save_to_db:
            try:
                region_code = self.region_code_enum.from_region_name(region)
                
                report = self.re100_repo.create_report(
                    region=region,
                    region_code=region_code,
                    energy_type="combined",  # 합산 타입
                    installed_capacity_mw=total_installed_capacity,
                    expected_generation_mw=total_expected_generation,
                    current_demand_mw=current_demand_value,
                    demand_source=demand_source,
                    surplus_mw=actual_total_surplus,
                    surplus_power_mw=actual_total_surplus,
                    surplus_duration_hours=duration_hours,
                    is_curtailment_risk=actual_total_surplus > 0,
                    efficiency=None  # 합산 효율은 의미 없음
                )
                
                saved_report_id = report.id
                logger.info(
                    f"✅ 합산 잉여전력 DB 저장 완료: "
                    f"ID={report.id}, region={region}, "
                    f"total_surplus={actual_total_surplus}MW, "
                    f"wind={wind_generation}MW, solar={solar_generation}MW"
                )
            except Exception as e:
                logger.error(f"❌ DB 저장 실패: {str(e)}")
        
        # 4. 결과 반환
        return {
            "region": region,
            "energy_type": "combined",
            "installed_capacity_mw": round(total_installed_capacity, 2),
            "expected_generation_mw": round(total_expected_generation, 2),
            "current_demand_mw": round(current_demand_value, 2),
            "demand_source": demand_source,
            "surplus_mw": round(actual_total_surplus, 2),
            "surplus_duration_hours": round(duration_hours, 2),
            "is_curtailment_risk": actual_total_surplus > 0,
            "saved_to_db": save_to_db and actual_total_surplus > 0,
            "report_id": saved_report_id,
            "timestamp": datetime.now().isoformat()
        }

