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
    from services.weather_api_service import WeatherAPIService
    from enums.region_code import RegionCode
    from enums.config import (
        DEFAULT_REGION_RATIO,
        WIND_DURATION_HIGH_SPEED,
        WIND_DURATION_MID_SPEED,
        WIND_DURATION_LOW_SPEED,
        WIND_MID_SPEED_THRESHOLD,
        SOLAR_DURATION_PEAK,
        SOLAR_DURATION_DAY,
        SOLAR_DURATION_OTHER,
        SOLAR_PEAK_HOUR_START,
        SOLAR_PEAK_HOUR_END,
        SOLAR_DAY_HOUR_START,
        SOLAR_DAY_HOUR_END,
        SOLAR_CLOUD_DURATION_FACTOR,
        WEATHER_FORECAST_HOURS
    )
except ImportError:
    # 상대 import 시도
    try:
        from ..repository.power_capacity_repository import PowerCapacityRepository
        from ..repository.re100_repository import RE100Repository
        from ..services.wind_calculator import WindCalculator
        from ..services.solar_calculator import SolarCalculator
        from ..services.kepco_api_service import KepcoAPIService
        from ..services.weather_api_service import WeatherAPIService
        from ..enums.region_code import RegionCode
        from ..enums.config import (
            DEFAULT_REGION_RATIO,
            WIND_DURATION_HIGH_SPEED,
            WIND_DURATION_MID_SPEED,
            WIND_DURATION_LOW_SPEED,
            WIND_MID_SPEED_THRESHOLD,
            SOLAR_DURATION_PEAK,
            SOLAR_DURATION_DAY,
            SOLAR_DURATION_OTHER,
            SOLAR_PEAK_HOUR_START,
            SOLAR_PEAK_HOUR_END,
            SOLAR_DAY_HOUR_START,
            SOLAR_DAY_HOUR_END,
            SOLAR_CLOUD_DURATION_FACTOR
        )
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
        from services.weather_api_service import WeatherAPIService
        from enums.region_code import RegionCode
        from enums.config import (
            DEFAULT_REGION_RATIO,
            WIND_DURATION_HIGH_SPEED,
            WIND_DURATION_MID_SPEED,
            WIND_DURATION_LOW_SPEED,
            WIND_MID_SPEED_THRESHOLD,
            SOLAR_DURATION_PEAK,
            SOLAR_DURATION_DAY,
            SOLAR_DURATION_OTHER,
            SOLAR_PEAK_HOUR_START,
            SOLAR_PEAK_HOUR_END,
            SOLAR_DAY_HOUR_START,
            SOLAR_DAY_HOUR_END,
            SOLAR_CLOUD_DURATION_FACTOR
        )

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
        self.weather_api = WeatherAPIService()
        self.region_code_enum = RegionCode
    
    def _get_demand(
        self,
        region: str,
        current_demand: Optional[float],
        use_realtime_demand: bool
    ) -> tuple[float, str]:
        """
        전력 수요 조회 (공통 메서드)
        
        Args:
            region: region_code (예: "KR-SU") 또는 지역명
            current_demand: 파라미터로 전달된 전력 수요
            use_realtime_demand: 실시간 전력 수요 사용 여부
        
        Returns:
            (demand_mw, demand_source) 튜플
        """
        # region_code인 경우 권역별 수요 합산, 아니면 지역명으로 조회
        if region.startswith("KR-"):
            # 권역코드인 경우: 권역별 수요 합산
            try:
                from enums.region_code import RegionCode
                region_names = RegionCode.get_region_names_by_code(region)
            except ImportError:
                try:
                    from ..enums.region_code import RegionCode
                    region_names = RegionCode.get_region_names_by_code(region)
                except ImportError:
                    logger.warning(f"RegionCode를 import할 수 없습니다. 기본 지역명 사용")
                    region_names = []
            
            if current_demand is None or use_realtime_demand:
                try:
                    # 권역코드에 해당하는 모든 세부 지역의 수요 합산
                    total_demand = 0.0
                    for region_name in region_names:
                        try:
                            regional_demand = self.kepco_api.get_regional_demand(region_name)
                            total_demand += regional_demand
                        except Exception as e:
                            logger.debug(f"지역 {region_name} 수요 조회 실패: {e}")
                    
                    if total_demand > 0:
                        current_demand = total_demand
                        demand_source = "realtime_api"
                        logger.info(f"권역코드 {region} 수요 합산: {total_demand:.2f} MW ({len(region_names)}개 지역)")
                    else:
                        raise ValueError("권역별 수요 합산 실패")
                except Exception as e:
                    logger.warning(f"권역별 수요 합산 실패: {str(e)}. 기본값 사용")
                    if current_demand is None:
                        # 권역별 기본 수요 비율 사용 (전국 수요의 약 30% - 수도권 기준)
                        national_demand = self.kepco_api.get_national_demand()
                        region_ratio = {"KR-SU": 0.30, "KR-GW": 0.05, "KR-CC": 0.10, 
                                       "KR-HN": 0.10, "KR-GN": 0.20, "KR-JJ": 0.02}.get(region, 0.10)
                        current_demand = national_demand * region_ratio
                        logger.warning(f"권역별 기본 비율 사용: {region} = {current_demand:.2f} MW ({region_ratio:.1%})")
                    demand_source = "parameter_or_default"
            else:
                demand_source = "parameter"
        else:
            # 지역명인 경우: 기존 로직 사용
            if current_demand is None or use_realtime_demand:
                try:
                    regional_demand = self.kepco_api.get_regional_demand(region)
                    if current_demand is None:
                        current_demand = regional_demand
                    else:
                        logger.info(
                            f"실시간 전력 수요 사용: {regional_demand:.2f} MW "
                            f"(파라미터 값: {current_demand:.2f} MW 무시)"
                        )
                        current_demand = regional_demand
                    demand_source = "realtime_api"
                except Exception as e:
                    logger.warning(f"실시간 전력 수요 조회 실패: {str(e)}. 파라미터 값을 사용합니다.")
                    if current_demand is None:
                        current_demand = self.kepco_api.DEFAULT_DEMAND_MW * DEFAULT_REGION_RATIO
                        logger.warning(f"기본값 사용: {current_demand:.2f} MW")
                    demand_source = "parameter_or_default"
            else:
                demand_source = "parameter"
        
        return current_demand, demand_source
    
    def calculate_wind_surplus(
        self,
        region: str,
        wind_speed: float,
        current_demand: Optional[float] = None,
        installed_capacity: Optional[float] = None,
        save_to_db: bool = True,
        use_realtime_demand: bool = True
    ) -> Dict:
        """
        풍력 발전 잉여 전력 계산 및 저장
        
        Args:
            region: 지역명 (예: '강원도 태백시')
            wind_speed: 풍속 (m/s)
            current_demand: 현재 지역 전력 수요 (MW). None이면 실시간 조회
            installed_capacity: 설비 용량 (MW). None이면 DB에서 조회
            save_to_db: DB에 저장할지 여부
            use_realtime_demand: 실시간 전력 수요 사용 여부 (기본값: True)
        
        Returns:
            계산 결과 딕셔너리
        """
        # 1. 설비 용량 조회 (GreenH2 방식: region은 이미 region_code)
        # 우선순위: 파라미터 > 최신 리포트 (region_code로 조회) > wind_power 테이블 (권역코드별 합산)
        if installed_capacity is None:
            # 최신 리포트에서 설비 용량 조회 시도 (region_code 사용)
            try:
                region_code = region  # 이미 region_code라고 가정
                latest_reports = self.re100_repo.get_reports(limit=1, region_code=region_code)
                if latest_reports and len(latest_reports) > 0:
                    latest_report = latest_reports[0]
                    if latest_report.installed_capacity_mw is not None:
                        installed_capacity = latest_report.installed_capacity_mw
                        logger.info(f"최신 리포트에서 풍력 설비 용량 조회: {region_code} = {installed_capacity}MW")
            except Exception as e:
                logger.debug(f"최신 리포트에서 설비 용량 조회 실패: {e}")
        
        # 여전히 없으면 wind_power 테이블에서 권역코드별 합산 조회
        if installed_capacity is None:
            try:
                region_code = region  # 이미 region_code라고 가정
                installed_capacity = self.capacity_repo.get_wind_capacity_by_region_code(region_code)
                if installed_capacity > 0:
                    logger.info(f"wind_power 테이블에서 권역코드별 합산: {region_code} = {installed_capacity}MW")
            except Exception as e:
                logger.warning(f"wind_power 테이블 권역코드별 합산 조회 실패: {e}")
        
        if installed_capacity is None or installed_capacity == 0:
            return {
                "error": "해당 권역의 풍력 설비 데이터를 찾을 수 없습니다",
                "region_code": region
            }
        
        # 2. 전력 수요 조회 (공통 메서드 사용)
        current_demand, demand_source = self._get_demand(region, current_demand, use_realtime_demand)
        
        # 3. 예상 발전량 계산
        generation_result = self.wind_calc.calculate_generation(
            installed_capacity,
            wind_speed
        )
        
        expected_generation = generation_result['expected_generation_mw']
        
        # 4. 잉여 전력 계산
        surplus_mw = expected_generation - current_demand
        actual_surplus = max(0, surplus_mw)
        
        # 4. 잉여 지속 시간 추정 (기상 예보 API 기반)
        if actual_surplus > 0:
            # 기상 예보 API를 사용하여 정확한 지속 시간 추정
            try:
                duration_hours = self.weather_api.estimate_surplus_duration(
                    region=region,
                    energy_type="wind",
                    current_wind_speed=wind_speed,
                    forecast_hours=WEATHER_FORECAST_HOURS
                )
                logger.info(f"기상 예보 기반 풍력 잉여 지속 시간: {duration_hours}시간")
            except Exception as e:
                logger.warning(f"기상 예보 조회 실패, 기본 모델 사용: {str(e)}")
                # API 실패 시 기본 모델 사용
                if wind_speed >= self.wind_calc.RATED_SPEED:
                    duration_hours = WIND_DURATION_HIGH_SPEED
                elif wind_speed >= WIND_MID_SPEED_THRESHOLD:
                    duration_hours = WIND_DURATION_MID_SPEED
                else:
                    duration_hours = WIND_DURATION_LOW_SPEED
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
        installed_capacity: Optional[float] = None,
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
            installed_capacity: 설비 용량 (MW). None이면 DB에서 조회
            cloud_cover: 구름량 (0.0 ~ 1.0)
            save_to_db: DB에 저장할지 여부
            use_realtime_demand: 실시간 전력 수요 사용 여부 (기본값: True)
        
        Returns:
            계산 결과 딕셔너리
        """
        # 1. 설비 용량 조회 (GreenH2 방식: region은 이미 region_code)
        # 우선순위: 파라미터 > 최신 리포트 (region_code로 조회) > solar_power 테이블 (권역코드별 합산)
        if installed_capacity is None:
            # 최신 리포트에서 설비 용량 조회 시도 (region_code 사용)
            try:
                region_code = region  # 이미 region_code라고 가정
                latest_reports = self.re100_repo.get_reports(limit=1, region_code=region_code)
                if latest_reports and len(latest_reports) > 0:
                    latest_report = latest_reports[0]
                    if latest_report.installed_capacity_mw is not None:
                        installed_capacity = latest_report.installed_capacity_mw
                        logger.info(f"최신 리포트에서 태양광 설비 용량 조회: {region_code} = {installed_capacity}MW")
            except Exception as e:
                logger.debug(f"최신 리포트에서 설비 용량 조회 실패: {e}")
        
        # 여전히 없으면 solar_power 테이블에서 권역코드별 합산 조회
        if installed_capacity is None:
            try:
                region_code = region  # 이미 region_code라고 가정
                installed_capacity = self.capacity_repo.get_solar_capacity_by_region_code(region_code)
                if installed_capacity > 0:
                    logger.info(f"solar_power 테이블에서 권역코드별 합산: {region_code} = {installed_capacity}MW")
            except Exception as e:
                logger.warning(f"solar_power 테이블 권역코드별 합산 조회 실패: {e}")
        
        if installed_capacity is None or installed_capacity == 0:
            return {
                "error": "해당 권역의 태양광 설비 데이터를 찾을 수 없습니다",
                "region_code": region
            }
        
        # 2. 전력 수요 조회 (공통 메서드 사용)
        current_demand, demand_source = self._get_demand(region, current_demand, use_realtime_demand)
        
        # 3. 예상 발전량 계산 (기상 예보 데이터 활용)
        current_hour = datetime.now().hour
        
        # 기상 예보에서 하늘상태, 강수형태 가져오기
        sky_code = None
        pty_code = None
        try:
            weather_data = self.weather_api.get_weather_forecast(region, forecast_hours=1)
            if weather_data:
                sky_code = weather_data.get('sky')
                pty_code = weather_data.get('pty')
                logger.info(f"기상 예보 데이터 사용: sky={sky_code}, pty={pty_code}")
        except Exception as e:
            logger.debug(f"기상 예보 조회 실패 (기본값 사용): {str(e)}")
        
        generation_result = self.solar_calc.calculate_generation(
            installed_capacity,
            irradiance,
            hour=current_hour,
            cloud_cover=cloud_cover,
            region=region,
            sky_code=sky_code,
            pty_code=pty_code
        )
        
        expected_generation = generation_result['expected_generation_mw']
        
        # 4. 잉여 전력 계산
        surplus_mw = expected_generation - current_demand
        actual_surplus = max(0, surplus_mw)
        
        # 4. 잉여 지속 시간 추정 (기상 예보 API 기반)
        if actual_surplus > 0:
            # 기상 예보 API를 사용하여 정확한 지속 시간 추정
            try:
                duration_hours = self.weather_api.estimate_surplus_duration(
                    region=region,
                    energy_type="solar",
                    current_hour=current_hour,
                    forecast_hours=WEATHER_FORECAST_HOURS
                )
                logger.info(f"기상 예보 기반 태양광 잉여 지속 시간: {duration_hours}시간")
            except Exception as e:
                logger.warning(f"기상 예보 조회 실패, 기본 모델 사용: {str(e)}")
                # API 실패 시 기본 모델 사용
                if SOLAR_PEAK_HOUR_START <= current_hour <= SOLAR_PEAK_HOUR_END:
                    duration_hours = SOLAR_DURATION_PEAK
                elif SOLAR_DAY_HOUR_START <= current_hour <= SOLAR_DAY_HOUR_END:
                    duration_hours = SOLAR_DURATION_DAY
                else:
                    duration_hours = SOLAR_DURATION_OTHER
                
                # 구름량이 많으면 지속 시간 감소
                duration_hours *= (1.0 - cloud_cover * SOLAR_CLOUD_DURATION_FACTOR)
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
        wind_capacity: Optional[float] = None,
        solar_capacity: Optional[float] = None,
        total_capacity: Optional[float] = None,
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
            wind_capacity: 풍력 설비 용량 (MW). None이면 DB 조회
            solar_capacity: 태양광 설비 용량 (MW). None이면 DB 조회
            total_capacity: 전체 설비 용량 (MW). wind_capacity와 solar_capacity가 없을 때 사용 (50:50 분할)
            cloud_cover: 구름량 (0.0 ~ 1.0)
            save_to_db: DB에 저장할지 여부
            use_realtime_demand: 실시간 전력 수요 사용 여부 (기본값: True)
        
        Returns:
            합산된 계산 결과 딕셔너리
        """
        # 설비 용량 조회 (우선순위: 파라미터 > 최신 리포트 > wind_power/solar_power 테이블)
        # total_capacity가 있으면 풍력/태양광으로 분할 (기본 50:50)
        if total_capacity is not None and wind_capacity is None and solar_capacity is None:
            wind_capacity = total_capacity * 0.5
            solar_capacity = total_capacity * 0.5
            logger.info(f"전체 용량을 풍력/태양광으로 분할: {total_capacity}MW → 풍력 {wind_capacity}MW, 태양광 {solar_capacity}MW")
        elif total_capacity is None and wind_capacity is None and solar_capacity is None:
            # 최신 리포트에서 설비 용량 조회 시도 (region_code 사용, GreenH2 방식)
            try:
                region_code = region  # 이미 region_code라고 가정
                latest_reports = self.re100_repo.get_reports(limit=1, region_code=region_code)
                if latest_reports and len(latest_reports) > 0:
                    latest_report = latest_reports[0]
                    if latest_report.installed_capacity_mw is not None:
                        # mixed 타입이면 50:50 분할
                        total_capacity = latest_report.installed_capacity_mw
                        wind_capacity = total_capacity * 0.5
                        solar_capacity = total_capacity * 0.5
                        logger.info(f"최신 리포트에서 설비 용량 조회: {region_code} = {total_capacity}MW (50:50 분할)")
            except Exception as e:
                logger.debug(f"최신 리포트에서 설비 용량 조회 실패: {e}")
            
            # 여전히 없으면 wind_power/solar_power 테이블에서 권역코드별 합산 조회
            if total_capacity is None:
                try:
                    region_code = region  # 이미 region_code라고 가정
                    wind_capacity = self.capacity_repo.get_wind_capacity_by_region_code(region_code)
                    solar_capacity = self.capacity_repo.get_solar_capacity_by_region_code(region_code)
                    total_capacity = wind_capacity + solar_capacity
                    if total_capacity > 0:
                        logger.info(f"wind_power/solar_power 테이블에서 권역코드별 합산: {region_code} = 풍력 {wind_capacity:.2f}MW + 태양광 {solar_capacity:.2f}MW = {total_capacity:.2f}MW")
                except Exception as e:
                    logger.warning(f"wind_power/solar_power 테이블 권역코드별 합산 조회 실패: {e}")
        
        # 1. 풍력과 태양광 각각 계산 (개별 저장은 하지 않음)
        wind_result = self.calculate_wind_surplus(
            region, wind_speed, current_demand, 
            installed_capacity=wind_capacity,
            save_to_db=False, use_realtime_demand=use_realtime_demand
        )
        
        solar_result = self.calculate_solar_surplus(
            region, irradiance, current_demand, 
            installed_capacity=solar_capacity,
            cloud_cover=cloud_cover,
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

