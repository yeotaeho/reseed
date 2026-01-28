#!/bin/bash
# FastAPI 백엔드 배포 스크립트
# EC2에서 직접 실행하거나 GitHub Actions에서 호출 가능

set -e

echo "🚀 FastAPI 백엔드 배포 시작..."

# 프로젝트 디렉토리로 이동
cd ~/reseed || {
    echo "❌ 프로젝트 디렉토리를 찾을 수 없습니다."
    echo "💡 다음 명령어로 프로젝트를 클론하세요:"
    echo "   cd ~ && git clone <your-repo-url> reseed"
    exit 1
}

# Git pull
echo "📥 최신 코드 가져오기..."
git fetch origin
git reset --hard origin/main

# 가상환경 확인 및 생성
if [ ! -d "venv" ]; then
    echo "🐍 가상환경 생성..."
    python3.12 -m venv venv || python3 -m venv venv
fi

# 가상환경 활성화
echo "🐍 가상환경 활성화..."
source venv/bin/activate

# 의존성 업데이트
echo "📦 의존성 업데이트..."
pip install --upgrade pip
pip install -r app/requirements.txt

# 데이터베이스 마이그레이션
echo "🗄️ 데이터베이스 마이그레이션 실행..."
alembic upgrade head || {
    echo "⚠️ 마이그레이션 경고 (계속 진행)"
}

# 서비스 재시작
echo "🔄 FastAPI 서비스 재시작..."
if systemctl is-active --quiet fastapi; then
    sudo systemctl restart fastapi
    echo "✅ 서비스 재시작 완료"
else
    echo "⚠️ FastAPI 서비스가 등록되지 않았습니다."
    echo "💡 다음 명령어로 서비스를 등록하세요:"
    echo "   sudo systemctl enable fastapi"
    echo "   sudo systemctl start fastapi"
fi

# 서비스 상태 확인
echo "✅ 서비스 상태 확인..."
sleep 5
sudo systemctl status fastapi --no-pager || true

echo "🎉 FastAPI 배포 완료!"

