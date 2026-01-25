"""
Green H2 도메인 패키지
수소 시장 지표 관련 기능 제공
"""
import logging

logger = logging.getLogger(__name__)

def init_database():
    """
    Green H2 도메인 데이터베이스 초기화
    테이블 자동 생성 및 초기 설정 데이터 생성
    """
    import sys
    from pathlib import Path
    
    # sys.path에 현재 디렉토리 추가 (import를 위해)
    current_dir = Path(__file__).parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    
    SessionLocal = None
    
    # 1단계: 테이블 생성
    try:
        # 상대 import 시도
        from .bases.greenh2_bases import create_tables, SessionLocal
        create_tables()
        logger.info("✅ Green H2 테이블 생성 완료")
    except ImportError:
        # 절대 import 시도 (sys.path에 경로가 추가된 경우)
        try:
            from bases.greenh2_bases import create_tables, SessionLocal
            create_tables()
            logger.info("✅ Green H2 테이블 생성 완료 (절대 import)")
        except ImportError as e:
            # 직접 경로로 import
            import sys
            from pathlib import Path
            import importlib.util
            
            # 현재 파일의 디렉토리 경로
            current_dir = Path(__file__).parent
            bases_path = current_dir / "bases" / "greenh2_bases.py"
            
            if bases_path.exists():
                spec = importlib.util.spec_from_file_location("greenh2_bases", bases_path)
                greenh2_bases = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(greenh2_bases)
                greenh2_bases.create_tables()
                SessionLocal = greenh2_bases.SessionLocal
                logger.info("✅ Green H2 테이블 생성 완료 (직접 경로)")
            else:
                logger.error(f"❌ greenh2_bases.py를 찾을 수 없습니다: {bases_path}")
                raise ImportError(f"greenh2_bases.py를 찾을 수 없습니다: {bases_path}") from e
    
    # 2단계: 초기 데이터 생성 (없으면 생성)
    if SessionLocal is None:
        logger.error("❌ SessionLocal을 가져올 수 없어 초기 데이터 생성을 건너뜁니다.")
        return False
    
    try:
        # Repository import 시도
        H2Repository = None
        try:
            from .repository.h2_repository import H2Repository
        except ImportError:
            try:
                from repository.h2_repository import H2Repository
            except ImportError:
                # 직접 경로로 import
                import importlib.util
                
                repo_path = current_dir / "repository" / "h2_repository.py"
                
                if repo_path.exists():
                    # 모듈 로드 전에 필요한 모델들을 먼저 import하고 sys.modules에 등록
                    models_path = current_dir / "models"
                    if models_path.exists():
                        # models 패키지를 sys.modules에 등록
                        import types
                        models_package = types.ModuleType("models")
                        models_package.__path__ = [str(models_path)]
                        sys.modules["models"] = models_package
                        
                        # 각 모델 파일을 로드하고 sys.modules에 등록
                        for model_file in ["h2_market_indicator", "h2_system_config"]:
                            model_path = models_path / f"{model_file}.py"
                            if model_path.exists():
                                model_module_name = f"models.{model_file}"
                                if model_module_name not in sys.modules:
                                    spec = importlib.util.spec_from_file_location(model_module_name, model_path)
                                    model_module = importlib.util.module_from_spec(spec)
                                    spec.loader.exec_module(model_module)
                                    sys.modules[model_module_name] = model_module
                                    logger.debug(f"모델 모듈 등록 완료: {model_module_name}")
                    
                    # 모듈 이름을 정규화하여 로드
                    spec = importlib.util.spec_from_file_location("repository.h2_repository", repo_path)
                    h2_repo_module = importlib.util.module_from_spec(spec)
                    
                    # 모듈의 __file__ 속성 설정 (import 경로 해결을 위해)
                    h2_repo_module.__file__ = str(repo_path)
                    
                    spec.loader.exec_module(h2_repo_module)
                    H2Repository = h2_repo_module.H2Repository
                else:
                    raise ImportError(f"h2_repository.py를 찾을 수 없습니다: {repo_path}")
        
        if H2Repository is None:
            logger.error("❌ H2Repository를 가져올 수 없어 초기 데이터 생성을 건너뜁니다.")
            return False
        
        logger.info("🔄 초기 데이터 생성 시작...")
        db = SessionLocal()
        try:
            repo = H2Repository(db)
            
            # 6개 지역 기본 설정 생성
            region_configs = [
                {
                    "config_name": "seoul_default_plant",
                    "region_code": "KR-SU",
                    "region_name": "수도권",
                    "system_limit_mw": 3.3,
                    "is_active": False,
                },
                {
                    "config_name": "gangwon_default_plant",
                    "region_code": "KR-GW",
                    "region_name": "강원",
                    "system_limit_mw": 3.3,
                    "is_active": False,
                },
                {
                    "config_name": "chungcheong_default_plant",
                    "region_code": "KR-CC",
                    "region_name": "충청",
                    "system_limit_mw": 3.3,
                    "is_active": False,
                },
                {
                    "config_name": "honam_default_plant",
                    "region_code": "KR-HN",
                    "region_name": "호남",
                    "system_limit_mw": 3.3,
                    "is_active": False,
                },
                {
                    "config_name": "gyeongnam_default_plant",
                    "region_code": "KR-GN",
                    "region_name": "경남",
                    "system_limit_mw": 3.3,
                    "is_active": False,
                },
                {
                    "config_name": "jeju_demo_plant",
                    "region_code": "KR-JJ",
                    "region_name": "제주",
                    "system_limit_mw": 3.3,
                    "is_active": True,  # 제주만 활성화
                },
            ]
            
            created_count = 0
            for region_info in region_configs:
                existing_config = repo.get_config_by_name(region_info["config_name"])
                
                if not existing_config:
                    config = repo.create_system_config(
                        config_name=region_info["config_name"],
                        region_code=region_info["region_code"],
                        system_limit_mw=region_info["system_limit_mw"],
                        kg_per_mwh=18.5,
                        efficiency_pct=95.0,
                        water_cost_per_kg=100.0,
                        maintenance_cost_per_hour=0.0,
                        startup_cost=50000.0,
                        storage_limit_kg=10000.0,
                        description=f"{region_info['region_name']} 기본 수전해 플랜트 ({region_info['system_limit_mw']}MW)",
                    )
                    config.is_active = region_info["is_active"]
                    db.commit()
                    created_count += 1
                    logger.info(f"✅ {region_info['region_name']} 설정 생성 완료: {region_info['config_name']} (ID: {config.id}, 활성: {region_info['is_active']})")
                else:
                    logger.debug(f"기본 설정 이미 존재: {region_info['config_name']} (ID: {existing_config.id})")
            
            if created_count > 0:
                logger.info(f"✅ 총 {created_count}개 지역 설정 생성 완료")
            
            # 활성 설정 확인 (없으면 제주 활성화)
            active_config = repo.get_active_config()
            if not active_config:
                jeju_config = repo.get_config_by_name("jeju_demo_plant")
                if jeju_config:
                    jeju_config.is_active = True
                    db.commit()
                    logger.info("✅ jeju_demo_plant 활성화 완료")
                    
        except Exception as e:
            logger.error(f"❌ 초기 데이터 생성 중 오류 발생: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
        finally:
            if db:
                db.close()
            
    except ImportError as e:
        logger.error(f"❌ Repository import 실패, 초기 데이터 생성 건너뜀: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    except Exception as e:
        logger.error(f"❌ 초기 데이터 생성 중 예상치 못한 오류: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
    
    return True
