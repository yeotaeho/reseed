import { config } from 'dotenv';
import path from 'path';
import { fileURLToPath } from 'url';

// 현재 파일의 디렉토리 경로 가져오기
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// 프로젝트 루트 디렉토리 경로 (상위 디렉토리)
const rootDir = path.resolve(__dirname, '..');

// 루트 디렉토리의 .env 파일 로드
const envResult = config({ path: path.join(rootDir, '.env') });

// 로드된 환경 변수 확인
const env = envResult.parsed || {};

/** @type {import('next').NextConfig} */
const nextConfig = {
  // NEXT_PUBLIC_ 접두사가 있는 환경 변수를 클라이언트에 노출
  env: {
    NEXT_PUBLIC_KMA_SERVICE_KEY: process.env.NEXT_PUBLIC_KMA_SERVICE_KEY || env.NEXT_PUBLIC_KMA_SERVICE_KEY,
    NEXT_PUBLIC_KMA_BASE_URL: process.env.NEXT_PUBLIC_KMA_BASE_URL || env.NEXT_PUBLIC_KMA_BASE_URL,
    NEXT_PUBLIC_KMA_NX: process.env.NEXT_PUBLIC_KMA_NX || env.NEXT_PUBLIC_KMA_NX,
    NEXT_PUBLIC_KMA_NY: process.env.NEXT_PUBLIC_KMA_NY || env.NEXT_PUBLIC_KMA_NY,
    NEXT_PUBLIC_KAKAO_MAP_API_KEY: process.env.NEXT_PUBLIC_KAKAO_MAP_API_KEY || env.NEXT_PUBLIC_KAKAO_MAP_API_KEY,
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || env.NEXT_PUBLIC_API_URL,
    NEXT_PUBLIC_MCP_SERVER: process.env.NEXT_PUBLIC_MCP_SERVER || env.NEXT_PUBLIC_MCP_SERVER,
  },
};

export default nextConfig;
