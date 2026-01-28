# EC2 배포 가이드

## 개요

FastAPI 백엔드를 AWS EC2에 배포하고 GitHub Actions를 통해 CI/CD를 구축하는 방법을 설명합니다.

## 아키텍처

```
GitHub Repository
    ↓ (push to main)
GitHub Actions
    ↓ (SSH)
EC2 Instance
    ├── FastAPI Backend (Port 8000)
    └── systemd Service
```

## 사전 준비

### 1. EC2 인스턴스 설정

- **AMI**: Ubuntu Server 24.04 LTS
- **인스턴스 타입**: t3.small (2 vCPU, 2 GiB Memory) 권장
- **스토리지**: 20 GiB gp3
- **보안 그룹**: 
  - SSH (22번 포트)
  - Custom TCP (8000번 포트)

### 2. GitHub Secrets 설정

GitHub 저장소 → Settings → Secrets and variables → Actions에서 다음 Secrets 추가:

| Secret 이름 | 설명 | 예시 |
|------------|------|------|
| `EC2_HOST` | EC2 인스턴스 호스트명 | `ec2-43-201-77-133.ap-northeast-2.compute.amazonaws.com` |
| `EC2_USER` | EC2 사용자명 | `ubuntu` |
| `EC2_SSH_KEY` | SSH 개인키 (PEM 파일 전체 내용) | `-----BEGIN RSA PRIVATE KEY-----...` |

**EC2_SSH_KEY 설정 방법:**
```bash
# 로컬에서 PEM 파일 내용 복사
cat RE_100.pem
# 전체 내용을 복사하여 GitHub Secrets에 붙여넣기
```

## 초기 EC2 설정 (한 번만 실행)

### Step 1: SSH 접속

```bash
ssh -i "RE_100.pem" ubuntu@<EC2_HOST>
```

### Step 2: 시스템 업데이트

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.12 python3.12-venv python3-pip git postgresql-client
```

### Step 3: 프로젝트 클론

```bash
cd ~
git clone <your-repo-url> reseed
cd reseed
```

### Step 4: 가상환경 생성

```bash
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r app/requirements.txt
```

### Step 5: 환경 변수 설정

```bash
nano .env
```

`.env` 파일 내용:
```env
# 데이터베이스
NEON_DATABASE_URL=postgresql://user:password@host.neon.tech/dbname?sslmode=require

# Redis (선택사항)
UPSTASH_REDIS_URL=rediss://default:token@endpoint.upstash.io:port
UPSTASH_REDIS_TOKEN=your_token

# KEPCO API
KEPCO_SERVICE_KEY=your_service_key
KEPCO_API_BASE_URL=https://apis.data.go.kr/...

# 기타 API 키들
```

### Step 6: 데이터베이스 마이그레이션

```bash
alembic upgrade head
```

### Step 7: systemd 서비스 등록

```bash
sudo nano /etc/systemd/system/fastapi.service
```

서비스 파일 내용:
```ini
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
```

서비스 활성화:
```bash
sudo systemctl daemon-reload
sudo systemctl enable fastapi
sudo systemctl start fastapi
sudo systemctl status fastapi
```

## GitHub Actions 워크플로우

### 자동 배포 트리거

다음 파일이 변경되면 자동 배포:
- `app/**` - FastAPI 백엔드 코드
- `alembic/**` - 데이터베이스 마이그레이션
- `alembic.ini` - 마이그레이션 설정
- `app/requirements.txt` - Python 의존성

**제외:**
- `www.seoeunjin.com/**` - Next.js 프론트엔드 (Vercel에서 배포)

### 배포 프로세스

1. **코드 변경 감지**: `app/` 디렉토리 변경 시
2. **SSH 접속**: EC2에 SSH로 접속
3. **코드 업데이트**: `git pull`로 최신 코드 가져오기
4. **의존성 업데이트**: `pip install -r app/requirements.txt`
5. **마이그레이션**: `alembic upgrade head`
6. **서비스 재시작**: `systemctl restart fastapi`
7. **헬스 체크**: `/health` 엔드포인트 확인

## 수동 배포

GitHub Actions에서 수동으로 배포하려면:

1. GitHub 저장소 → Actions 탭
2. "Deploy FastAPI to EC2" 워크플로우 선택
3. "Run workflow" 클릭
4. 브랜치 선택 (main)
5. "Run workflow" 실행

## 배포 확인

### 서비스 상태 확인

```bash
# EC2에서
sudo systemctl status fastapi
sudo journalctl -u fastapi -f  # 로그 실시간 확인
```

### API 헬스 체크

```bash
# 로컬에서
curl http://<EC2_HOST>:8000/health

# 또는 브라우저에서
http://<EC2_HOST>:8000/health
```

### API 문서 확인

```
http://<EC2_HOST>:8000/docs      # Swagger UI
http://<EC2_HOST>:8000/redoc    # ReDoc
```

## 문제 해결

### 배포 실패 시

1. **GitHub Actions 로그 확인**
   - Actions 탭 → 실패한 워크플로우 → 로그 확인

2. **EC2에서 직접 확인**
   ```bash
   ssh -i "RE_100.pem" ubuntu@<EC2_HOST>
   cd ~/reseed
   source venv/bin/activate
   sudo systemctl status fastapi
   ```

3. **서비스 재시작**
   ```bash
   sudo systemctl restart fastapi
   sudo systemctl status fastapi
   ```

### 일반적인 문제

#### 문제 1: "프로젝트 디렉토리를 찾을 수 없습니다"
**해결**: EC2에서 초기 설정 실행
```bash
cd ~
git clone <your-repo-url> reseed
```

#### 문제 2: "FastAPI 서비스가 등록되지 않았습니다"
**해결**: systemd 서비스 등록
```bash
sudo systemctl enable fastapi
sudo systemctl start fastapi
```

#### 문제 3: "헬스 체크 실패"
**해결**: 
- 보안 그룹에서 포트 8000 열려있는지 확인
- 서비스가 실행 중인지 확인: `sudo systemctl status fastapi`
- 로그 확인: `sudo journalctl -u fastapi -n 50`

## 롤백 방법

이전 버전으로 롤백:

```bash
# EC2에서
cd ~/reseed
git log  # 이전 커밋 확인
git reset --hard <previous-commit-hash>
source venv/bin/activate
sudo systemctl restart fastapi
```

## 보안 주의사항

1. **SSH 키 관리**
   - PEM 파일은 GitHub Secrets에만 저장
   - Git에 커밋하지 않기

2. **환경 변수**
   - `.env` 파일은 Git에 커밋하지 않기
   - EC2에서 직접 관리

3. **보안 그룹**
   - 필요한 포트만 열기
   - 가능하면 특정 IP만 허용

## 비용 최적화

- **인스턴스 타입**: t3.small (월 약 $19)
- **스토리지**: 20 GiB (월 약 $2)
- **총 예상**: 월 약 $21-22

## 참고 자료

- [GitHub Actions 문서](https://docs.github.com/en/actions)
- [FastAPI 배포 가이드](https://fastapi.tiangolo.com/deployment/)
- [systemd 서비스 관리](https://www.freedesktop.org/software/systemd/man/systemd.service.html)

