"""발전 설비 용량 조회 리포지토리"""
from sqlalchemy.orm import Session
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)

class PowerCapacityRepository:
    """재생에너지 설비 용량 조회"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_wind_capacity(self, region: str) -> Optional[float]:
        """
        풍력 발전 설비 용량 조회
        
        Args:
            region: 세부지역명 (예: '강원도 태백시')
        
        Returns:
            설비 용량 (MW), 없으면 None
        """
        try:
            from models.wind_power import WindPower
        except ImportError:
            try:
                from ..models.wind_power import WindPower
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "wind_power.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("wind_power", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    WindPower = model_module.WindPower
                else:
                    raise ImportError(f"wind_power.py를 찾을 수 없습니다: {model_path}")
        
        result = self.db.query(WindPower).filter(
            WindPower.region == region
        ).first()
        
        if result:
            logger.info(f"풍력 설비 용량 조회: {region} = {result.capacity_mw} MW")
            return result.capacity_mw
        
        logger.warning(f"풍력 설비 용량 없음: {region}")
        return None
    
    def get_solar_capacity(self, region: str) -> Optional[float]:
        """
        태양광 발전 설비 용량 조회
        
        Args:
            region: 세부지역명 (예: '경기도 안산시')
        
        Returns:
            설비 용량 (MW), 없으면 None
        """
        try:
            from models.solar_power import SolarPower
        except ImportError:
            try:
                from ..models.solar_power import SolarPower
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "solar_power.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("solar_power", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    SolarPower = model_module.SolarPower
                else:
                    raise ImportError(f"solar_power.py를 찾을 수 없습니다: {model_path}")
        
        result = self.db.query(SolarPower).filter(
            SolarPower.region == region
        ).first()
        
        if result:
            logger.info(f"태양광 설비 용량 조회: {region} = {result.capacity_mw} MW")
            return result.capacity_mw
        
        logger.warning(f"태양광 설비 용량 없음: {region}")
        return None
    
    def get_all_wind_regions(self) -> List[str]:
        """풍력 설비가 있는 모든 지역 조회"""
        try:
            from models.wind_power import WindPower
        except ImportError:
            try:
                from ..models.wind_power import WindPower
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "wind_power.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("wind_power", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    WindPower = model_module.WindPower
                else:
                    raise ImportError(f"wind_power.py를 찾을 수 없습니다: {model_path}")
        
        results = self.db.query(WindPower.region).distinct().all()
        return [r[0] for r in results]
    
    def get_all_solar_regions(self) -> List[str]:
        """태양광 설비가 있는 모든 지역 조회"""
        try:
            from models.solar_power import SolarPower
        except ImportError:
            try:
                from ..models.solar_power import SolarPower
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "solar_power.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("solar_power", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    SolarPower = model_module.SolarPower
                else:
                    raise ImportError(f"solar_power.py를 찾을 수 없습니다: {model_path}")
        
        results = self.db.query(SolarPower.region).distinct().all()
        return [r[0] for r in results]
    
    def get_wind_capacity_by_region_code(self, region_code: str) -> float:
        """
        권역코드별 풍력 발전 설비 용량 합산 조회
        
        Args:
            region_code: 권역코드 (예: 'KR-SU')
        
        Returns:
            합산된 설비 용량 (MW), 없으면 0.0
        """
        try:
            from enums.region_code import RegionCode
            region_names = RegionCode.get_region_names_by_code(region_code)
        except ImportError:
            try:
                from ..enums.region_code import RegionCode
                region_names = RegionCode.get_region_names_by_code(region_code)
            except ImportError:
                logger.warning(f"RegionCode를 import할 수 없습니다. 빈 리스트 반환")
                return 0.0
        
        if not region_names:
            logger.warning(f"권역코드 {region_code}에 해당하는 지역명이 없습니다")
            return 0.0
        
        try:
            from models.wind_power import WindPower
        except ImportError:
            try:
                from ..models.wind_power import WindPower
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "wind_power.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("wind_power", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    WindPower = model_module.WindPower
                else:
                    logger.warning(f"wind_power.py를 찾을 수 없습니다: {model_path}")
                    return 0.0
        
        # 권역코드에 해당하는 모든 세부 지역의 설비 용량 합산
        total_capacity = 0.0
        found_regions = []
        processed_regions = set()  # 중복 제거용
        
        for region_name in region_names:
            # 세부 지역명으로 조회 (예: "서울", "수원" 등)
            # 실제 DB에는 "서울특별시", "경기도 수원시" 등으로 저장되어 있을 수 있음
            # 부분 매칭 시도
            results = self.db.query(WindPower).filter(
                WindPower.region.contains(region_name)
            ).all()
            
            for result in results:
                # 중복 제거 (같은 레코드를 여러 번 합산하지 않도록)
                if result.id not in processed_regions:
                    if result.capacity_mw:
                        total_capacity += result.capacity_mw
                        found_regions.append(result.region)
                        processed_regions.add(result.id)
        
        if total_capacity > 0:
            logger.info(f"권역코드 {region_code} 풍력 설비 용량 합산: {total_capacity:.2f} MW (지역 수: {len(found_regions)})")
        else:
            logger.warning(f"권역코드 {region_code}에 해당하는 풍력 설비 용량을 찾을 수 없습니다")
        
        return total_capacity
    
    def get_solar_capacity_by_region_code(self, region_code: str) -> float:
        """
        권역코드별 태양광 발전 설비 용량 합산 조회
        
        Args:
            region_code: 권역코드 (예: 'KR-SU')
        
        Returns:
            합산된 설비 용량 (MW), 없으면 0.0
        """
        try:
            from enums.region_code import RegionCode
            region_names = RegionCode.get_region_names_by_code(region_code)
        except ImportError:
            try:
                from ..enums.region_code import RegionCode
                region_names = RegionCode.get_region_names_by_code(region_code)
            except ImportError:
                logger.warning(f"RegionCode를 import할 수 없습니다. 빈 리스트 반환")
                return 0.0
        
        if not region_names:
            logger.warning(f"권역코드 {region_code}에 해당하는 지역명이 없습니다")
            return 0.0
        
        try:
            from models.solar_power import SolarPower
        except ImportError:
            try:
                from ..models.solar_power import SolarPower
            except ImportError:
                import sys
                from pathlib import Path
                import importlib.util
                
                current_dir = Path(__file__).parent.parent
                model_path = current_dir / "models" / "solar_power.py"
                
                if model_path.exists():
                    spec = importlib.util.spec_from_file_location("solar_power", model_path)
                    model_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(model_module)
                    SolarPower = model_module.SolarPower
                else:
                    logger.warning(f"solar_power.py를 찾을 수 없습니다: {model_path}")
                    return 0.0
        
        # 권역코드에 해당하는 모든 세부 지역의 설비 용량 합산
        total_capacity = 0.0
        found_regions = []
        processed_regions = set()  # 중복 제거용
        
        for region_name in region_names:
            # 세부 지역명으로 조회 (예: "서울", "수원" 등)
            # 실제 DB에는 "서울특별시", "경기도 수원시" 등으로 저장되어 있을 수 있음
            # 부분 매칭 시도
            results = self.db.query(SolarPower).filter(
                SolarPower.region.contains(region_name)
            ).all()
            
            for result in results:
                # 중복 제거 (같은 레코드를 여러 번 합산하지 않도록)
                if result.id not in processed_regions:
                    if result.capacity_mw:
                        total_capacity += result.capacity_mw
                        found_regions.append(result.region)
                        processed_regions.add(result.id)
        
        if total_capacity > 0:
            logger.info(f"권역코드 {region_code} 태양광 설비 용량 합산: {total_capacity:.2f} MW (지역 수: {len(found_regions)})")
        else:
            logger.warning(f"권역코드 {region_code}에 해당하는 태양광 설비 용량을 찾을 수 없습니다")
        
        return total_capacity

