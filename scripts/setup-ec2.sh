#!/bin/bash
# EC2 초기 설정 스크립트
# EC2 인스턴스에서 한 번만 실행

set -e

echo "🔧 EC2 초기 설정 시작..."

# 시스템 업데이트
echo "📦 시스템 업데이트..."
sudo apt update && sudo apt upgrade -y

# 필수 패키지 설치
echo "📦 필수 패키지 설치..."
sudo apt install -y python3.12 python3.12-venv python3-pip git postgresql-client

# 프로젝트 클론 (이미 있으면 스킵)
if [ ! -d "~/reseed" ]; then
    echo "📥 프로젝트 클론..."
    cd ~
    git clone <your-repo-url> reseed
    cd reseed
else
    echo "✅ 프로젝트 디렉토리가 이미 존재합니다."
    cd ~/reseed
fi

# 가상환경 생성
echo "🐍 가상환경 생성..."
python3.12 -m venv venv || python3 -m venv venv

# 가상환경 활성화
source venv/bin/activate

# 의존성 설치
echo "📦 의존성 설치..."
pip install --upgrade pip
pip install -r app/requirements.txt

# .env 파일 확인
if [ ! -f ".env" ]; then
    echo "⚠️ .env 파일이 없습니다."
    echo "💡 다음 명령어로 .env 파일을 생성하세요:"
    echo "   nano .env"
    echo ""
    echo "필수 환경 변수:"
    echo "  - NEON_DATABASE_URL"
    echo "  - KEPCO_SERVICE_KEY"
    echo "  - 기타 API 키들"
fi

# 데이터베이스 마이그레이션
echo "🗄️ 데이터베이스 마이그레이션..."
alembic upgrade head || {
    echo "⚠️ 마이그레이션 실패 (환경 변수 확인 필요)"
}

# systemd 서비스 파일 생성
echo "⚙️ systemd 서비스 등록..."
sudo tee /etc/systemd/system/fastapi.service > /dev/null <<EOF
[Unit]
Description=FastAPI Backend Server
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/reseed/app
Environment="PATH=/home/ubuntu/reseed/venv/bin"
ExecStart=/home/ubuntu/reseed/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# 서비스 활성화
echo "🔄 서비스 활성화..."
sudo systemctl daemon-reload
sudo systemctl enable fastapi
sudo systemctl start fastapi

# 서비스 상태 확인
echo "✅ 서비스 상태 확인..."
sleep 3
sudo systemctl status fastapi --no-pager

echo ""
echo "🎉 EC2 초기 설정 완료!"
echo ""
echo "다음 단계:"
echo "1. .env 파일 설정: nano ~/reseed/.env"
echo "2. 서비스 재시작: sudo systemctl restart fastapi"
echo "3. 헬스 체크: curl http://localhost:8000/health"

