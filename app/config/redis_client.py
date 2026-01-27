"""
Upstash Redis 클라이언트 설정
서버리스 환경에 최적화된 Redis 캐싱
"""
import os
import logging
from typing import Optional, Any
import json
from pathlib import Path
from dotenv import load_dotenv
import redis
from redis.exceptions import RedisError, ConnectionError, TimeoutError

logger = logging.getLogger(__name__)

# .env 파일 로드
root_dir = Path(__file__).parent.parent.parent
env_path = root_dir / '.env'
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()

# Upstash Redis 설정
UPSTASH_REDIS_URL = os.getenv("UPSTASH_REDIS_URL", "")
UPSTASH_REDIS_TOKEN = os.getenv("UPSTASH_REDIS_TOKEN", "")

# Redis 클라이언트 인스턴스 (전역)
_redis_client: Optional[redis.Redis] = None


def get_redis_client() -> Optional[redis.Redis]:
    """
    Redis 클라이언트 인스턴스 가져오기 (싱글톤 패턴)
    
    Returns:
        Redis 클라이언트 또는 None (연결 실패 시)
    """
    global _redis_client
    
    if _redis_client is not None:
        try:
            # 연결 확인 (ping)
            _redis_client.ping()
            return _redis_client
        except (RedisError, ConnectionError, TimeoutError):
            logger.warning("Redis 연결이 끊어졌습니다. 재연결 시도...")
            _redis_client = None
    
    # Upstash Redis URL이 없으면 Redis 사용 안 함
    if not UPSTASH_REDIS_URL or UPSTASH_REDIS_URL == "":
        logger.info("UPSTASH_REDIS_URL이 설정되지 않았습니다. Redis 캐싱을 사용하지 않습니다.")
        return None
    
    try:
        # Upstash Redis 연결 (REST API 방식)
        if "upstash.io" in UPSTASH_REDIS_URL:
            # Upstash는 TLS/SSL 필수
            _redis_client = redis.from_url(
                UPSTASH_REDIS_URL,
                decode_responses=True,  # 문자열로 자동 디코딩
                ssl_cert_reqs=None,  # SSL 인증서 검증 비활성화 (Upstash는 자체 인증)
                socket_timeout=5,  # 5초 타임아웃
                socket_connect_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30  # 30초마다 연결 상태 확인
            )
        else:
            # 일반 Redis 연결
            _redis_client = redis.from_url(
                UPSTASH_REDIS_URL,
                decode_responses=True,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
        
        # 연결 테스트
        _redis_client.ping()
        logger.info("✅ Redis 연결 성공!")
        
        return _redis_client
        
    except (RedisError, ConnectionError, TimeoutError) as e:
        logger.error(f"❌ Redis 연결 실패: {str(e)}")
        logger.warning("Redis 없이 계속 진행합니다 (로컬 캐시만 사용).")
        _redis_client = None
        return None
    except Exception as e:
        logger.error(f"❌ Redis 초기화 중 예상치 못한 오류: {str(e)}")
        _redis_client = None
        return None


def set_cache(key: str, value: Any, expire_seconds: int = 300) -> bool:
    """
    Redis에 데이터 저장 (JSON 직렬화)
    
    Args:
        key: 캐시 키
        value: 저장할 값 (딕셔너리, 리스트, 문자열 등)
        expire_seconds: 만료 시간 (초, 기본값: 300초 = 5분)
    
    Returns:
        성공 여부
    """
    client = get_redis_client()
    if client is None:
        return False
    
    try:
        # JSON 직렬화
        if isinstance(value, (dict, list)):
            value_str = json.dumps(value, ensure_ascii=False)
        else:
            value_str = str(value)
        
        # Redis에 저장 (만료 시간 포함)
        client.setex(key, expire_seconds, value_str)
        logger.debug(f"Redis 캐시 저장: {key} (만료: {expire_seconds}초)")
        return True
        
    except (RedisError, ConnectionError, TimeoutError) as e:
        logger.warning(f"Redis 저장 실패: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Redis 저장 중 오류: {str(e)}")
        return False


def get_cache(key: str) -> Optional[Any]:
    """
    Redis에서 데이터 조회 (JSON 역직렬화)
    
    Args:
        key: 캐시 키
    
    Returns:
        저장된 값 또는 None
    """
    client = get_redis_client()
    if client is None:
        return None
    
    try:
        value = client.get(key)
        
        if value is None:
            return None
        
        # JSON 역직렬화 시도
        try:
            return json.loads(value)
        except (json.JSONDecodeError, ValueError):
            # JSON이 아니면 문자열 그대로 반환
            return value
        
    except (RedisError, ConnectionError, TimeoutError) as e:
        logger.warning(f"Redis 조회 실패: {str(e)}")
        return None
    except Exception as e:
        logger.error(f"Redis 조회 중 오류: {str(e)}")
        return None


def delete_cache(key: str) -> bool:
    """
    Redis에서 캐시 삭제
    
    Args:
        key: 캐시 키
    
    Returns:
        성공 여부
    """
    client = get_redis_client()
    if client is None:
        return False
    
    try:
        client.delete(key)
        logger.debug(f"Redis 캐시 삭제: {key}")
        return True
        
    except (RedisError, ConnectionError, TimeoutError) as e:
        logger.warning(f"Redis 삭제 실패: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Redis 삭제 중 오류: {str(e)}")
        return False


def clear_pattern(pattern: str) -> int:
    """
    패턴에 맞는 모든 캐시 삭제
    
    Args:
        pattern: 키 패턴 (예: "weather:*", "kepco:*")
    
    Returns:
        삭제된 키 개수
    """
    client = get_redis_client()
    if client is None:
        return 0
    
    try:
        keys = client.keys(pattern)
        if keys:
            deleted_count = client.delete(*keys)
            logger.info(f"Redis 캐시 패턴 삭제: {pattern} ({deleted_count}개)")
            return deleted_count
        return 0
        
    except (RedisError, ConnectionError, TimeoutError) as e:
        logger.warning(f"Redis 패턴 삭제 실패: {str(e)}")
        return 0
    except Exception as e:
        logger.error(f"Redis 패턴 삭제 중 오류: {str(e)}")
        return 0


def close_redis_connection():
    """Redis 연결 종료"""
    global _redis_client
    
    if _redis_client is not None:
        try:
            _redis_client.close()
            logger.info("Redis 연결 종료")
        except Exception as e:
            logger.error(f"Redis 연결 종료 중 오류: {str(e)}")
        finally:
            _redis_client = None

