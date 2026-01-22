# 서버 실행 가이드

## 빠른 시작

### 1. 의존성 설치
```bash
pip install -r requirements.txt
```

### 2. 환경 변수 확인
프로젝트 루트의 `.env` 파일에 `NEON_DATABASE_URL` 설정 확인

### 3. 서버 실행
```bash
# 방법 1: Python 직접 실행
python app/main.py

# 방법 2: uvicorn으로 실행 (개발 모드)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 방법 3: uvicorn으로 실행 (프로덕션 모드)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## 서버 확인

### 브라우저에서 확인
```
http://localhost:8000          # 서버 상태
http://localhost:8000/health   # 헬스 체크
http://localhost:8000/docs     # API 문서 (Swagger UI)
http://localhost:8000/redoc    # API 문서 (ReDoc)
```

### curl로 확인
```bash
# 서버 상태
curl http://localhost:8000

# 헬스 체크
curl http://localhost:8000/health

# RE100 데이터 업데이트
curl -X POST http://localhost:8000/api/v1/reports/energy/update \
  -H "Content-Type: application/json" \
  -d '{
    "region_name": "수도권",
    "surplus_power_mw": 150.5,
    "predicted_duration_hours": 6
  }'
```

## 프론트엔드 연동

Next.js 프론트엔드가 이 API를 사용하도록 설정:

```env
# www.seoeunjin.com/.env 또는 .env.local
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 포트 변경

기본 포트 8000을 변경하려면:

```bash
# app/main.py 마지막 줄 수정
uvicorn.run(app, host="0.0.0.0", port=8080)  # 8080으로 변경

# 또는 명령어로 직접 지정
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

## 로그 확인

서버 시작 시 다음과 같은 로그 출력:
```
🚀 통합 API 서버 시작
  ✓ RE100 스케줄러 활성화 (10분 간격)
  ✓ Green H2 스케줄러 활성화 (10분 간격)
  ✓ Biochar 스케줄러 활성화 (10분 간격)
✅ 모든 서비스 준비 완료
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

## 서버 종료

```bash
# Ctrl + C 또는
# Windows: Ctrl + Break
# 리눅스/맥: Ctrl + C
```

종료 시 자동으로 모든 스케줄러 정리:
```
🛑 서버 종료 중...
✅ 모든 스케줄러 종료 완료
```

