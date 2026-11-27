# 1) nginx 가벼운 이미지를 기반으로 사용
FROM nginx:1.27-alpine

# 2) 기본 설정을 우리 설정(/api → 백엔드 전달)으로 교체
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 3) 게시판 화면 파일 복사
COPY index.html /usr/share/nginx/html/index.html

# 4) 80번 포트 사용
EXPOSE 80
