# 1) 파이썬 3.12 가벼운 이미지를 기반으로 사용
FROM python:3.12-slim

# 2) 컨테이너 안 작업 폴더
WORKDIR /app

# 3) 라이브러리 먼저 설치 (캐시 활용)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4) 소스 코드 복사
COPY app.py .

# 5) 5000번 포트 사용
EXPOSE 5000

# 6) gunicorn으로 Flask 앱 실행 (워커 2개)
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
