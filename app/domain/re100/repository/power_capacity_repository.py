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

