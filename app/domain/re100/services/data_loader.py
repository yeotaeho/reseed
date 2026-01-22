"""
CSV 데이터를 NeonDB에 로드하는 서비스
태양광 및 풍력 발전 설비 용량 데이터를 읽어서 DB에 저장
"""
import csv
import logging
from pathlib import Path as PathLib
from typing import List, Dict
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


def load_solar_power_data(db: Session, csv_file_path: str) -> int:
    """
    태양광 발전 설비 용량 CSV 데이터를 DB에 로드
    
    Args:
        db: SQLAlchemy 세션
        csv_file_path: CSV 파일 경로
    
    Returns:
        로드된 행 수
    """
    try:
        # 모델 import (순환 참조 방지)
        try:
            from models.solar_power import SolarPower
        except ImportError:
            try:
                from ..models.solar_power import SolarPower
            except ImportError:
                import sys
                import importlib.util
                
                current_dir = PathLib(__file__).parent.parent
                solar_power_path = current_dir / "models" / "solar_power.py"
                
                if solar_power_path.exists():
                    spec = importlib.util.spec_from_file_location("solar_power", solar_power_path)
                    solar_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(solar_module)
                    SolarPower = solar_module.SolarPower
                else:
                    raise ImportError(f"solar_power.py를 찾을 수 없습니다: {solar_power_path}")
        
        csv_path = PathLib(csv_file_path)
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV 파일을 찾을 수 없습니다: {csv_file_path}")
        
        logger.info(f"태양광 데이터 로드 시작: {csv_path}")
        
        # 기존 데이터 삭제 (재로드를 위해)
        deleted_count = db.query(SolarPower).delete()
        db.commit()
        logger.info(f"기존 태양광 데이터 {deleted_count}개 삭제")
        
        # CSV 파일 읽기
        records = []
        with open(csv_path, 'r', encoding='utf-8-sig', newline='') as csvfile:
            reader = csv.DictReader(csvfile)
            
            for row in reader:
                # 빈 행 건너뛰기
                if not row.get('세부지역') or row.get('세부지역').strip() == '':
                    continue
                
                try:
                    capacity = float(row.get('설비용량', 0))
                except (ValueError, TypeError):
                    logger.warning(f"설비용량 변환 실패: {row}")
                    continue
                
                record = SolarPower(
                    region=row.get('세부지역', '').strip(),
                    energy_source=row.get('발전원', '').strip(),
                    province=row.get('광역지역', '').strip(),
                    capacity_mw=capacity
                )
                records.append(record)
        
        # 벌크 삽입
        if records:
            db.bulk_save_objects(records)
            db.commit()
            logger.info(f"✅ 태양광 데이터 {len(records)}개 로드 완료")
        else:
            logger.warning("로드할 태양광 데이터가 없습니다")
        
        return len(records)
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ 태양광 데이터 로드 실패: {str(e)}")
        raise


def load_wind_power_data(db: Session, csv_file_path: str) -> int:
    """
    풍력 발전 설비 용량 CSV 데이터를 DB에 로드
    
    Args:
        db: SQLAlchemy 세션
        csv_file_path: CSV 파일 경로
    
    Returns:
        로드된 행 수
    """
    try:
        # 모델 import (순환 참조 방지)
        try:
            from models.wind_power import WindPower
        except ImportError:
            try:
                from ..models.wind_power import WindPower
            except ImportError:
                import sys
                import importlib.util
                
                current_dir = PathLib(__file__).parent.parent
                wind_power_path = current_dir / "models" / "wind_power.py"
                
                if wind_power_path.exists():
                    spec = importlib.util.spec_from_file_location("wind_power", wind_power_path)
                    wind_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(wind_module)
                    WindPower = wind_module.WindPower
                else:
                    raise ImportError(f"wind_power.py를 찾을 수 없습니다: {wind_power_path}")
        
        csv_path = PathLib(csv_file_path)
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV 파일을 찾을 수 없습니다: {csv_file_path}")
        
        logger.info(f"풍력 데이터 로드 시작: {csv_path}")
        
        # 기존 데이터 삭제 (재로드를 위해)
        deleted_count = db.query(WindPower).delete()
        db.commit()
        logger.info(f"기존 풍력 데이터 {deleted_count}개 삭제")
        
        # CSV 파일 읽기
        records = []
        with open(csv_path, 'r', encoding='utf-8-sig', newline='') as csvfile:
            reader = csv.DictReader(csvfile)
            
            for row in reader:
                # 빈 행 건너뛰기
                if not row.get('세부지역') or row.get('세부지역').strip() == '':
                    continue
                
                try:
                    capacity = float(row.get('설비용량', 0))
                except (ValueError, TypeError):
                    logger.warning(f"설비용량 변환 실패: {row}")
                    continue
                
                record = WindPower(
                    region=row.get('세부지역', '').strip(),
                    energy_source=row.get('발전원', '').strip(),
                    province=row.get('광역지역', '').strip(),
                    capacity_mw=capacity
                )
                records.append(record)
        
        # 벌크 삽입
        if records:
            db.bulk_save_objects(records)
            db.commit()
            logger.info(f"✅ 풍력 데이터 {len(records)}개 로드 완료")
        else:
            logger.warning("로드할 풍력 데이터가 없습니다")
        
        return len(records)
    
    except Exception as e:
        db.rollback()
        logger.error(f"❌ 풍력 데이터 로드 실패: {str(e)}")
        raise


def load_all_renewable_energy_data() -> Dict[str, int]:
    """
    모든 재생에너지 데이터를 DB에 로드
    
    Returns:
        각 데이터 유형별 로드된 행 수
    """
    from pathlib import Path as PathLib
    
    try:
        # bases import
        try:
            from bases.re100_bases import SessionLocal
        except ImportError:
            try:
                from ..bases.re100_bases import SessionLocal
            except ImportError:
                import sys
                import importlib.util
                
                current_dir = PathLib(__file__).parent.parent
                bases_path = current_dir / "bases" / "re100_bases.py"
                
                if bases_path.exists():
                    spec = importlib.util.spec_from_file_location("re100_bases", bases_path)
                    bases_module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(bases_module)
                    SessionLocal = bases_module.SessionLocal
                else:
                    raise ImportError(f"re100_bases.py를 찾을 수 없습니다: {bases_path}")
        
        # CSV 파일 경로 설정
        current_dir = PathLib(__file__).parent.parent.parent.parent.parent
        data_dir = current_dir / "app" / "data"
        
        solar_csv = data_dir / "HOME_발전설비_발전기별_발전기현황 태양광_extracted_aggregated.csv"
        wind_csv = data_dir / "HOME_발전설비_발전기별_발전기현황 풍력_extracted_aggregated.csv"
        
        results = {}
        
        # 세션 생성
        db = SessionLocal()
        
        try:
            # 태양광 데이터 로드
            if solar_csv.exists():
                solar_count = load_solar_power_data(db, str(solar_csv))
                results['solar_power'] = solar_count
            else:
                logger.warning(f"태양광 CSV 파일을 찾을 수 없습니다: {solar_csv}")
                results['solar_power'] = 0
            
            # 풍력 데이터 로드
            if wind_csv.exists():
                wind_count = load_wind_power_data(db, str(wind_csv))
                results['wind_power'] = wind_count
            else:
                logger.warning(f"풍력 CSV 파일을 찾을 수 없습니다: {wind_csv}")
                results['wind_power'] = 0
            
            logger.info(f"✅ 모든 재생에너지 데이터 로드 완료: {results}")
            return results
        
        finally:
            db.close()
    
    except Exception as e:
        logger.error(f"❌ 재생에너지 데이터 로드 실패: {str(e)}")
        raise


if __name__ == "__main__":
    # 로깅 설정
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 데이터 로드 실행
    try:
        results = load_all_renewable_energy_data()
        print("\n" + "=" * 60)
        print("데이터 로드 완료:")
        print(f"  - 태양광: {results.get('solar_power', 0)}개")
        print(f"  - 풍력: {results.get('wind_power', 0)}개")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ 오류 발생: {str(e)}")
        import traceback
        traceback.print_exc()

