import os
import time

import psycopg2
import psycopg2.extras
from flask import Flask, jsonify, request

app = Flask(__name__)

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "board-db"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ.get("DB_NAME", "board"),
    "user": os.environ.get("DB_USER", "board"),
    "password": os.environ.get("DB_PASSWORD", "board1234"),
}


def get_conn():
    return psycopg2.connect(**DB_CONFIG)


def init_db():
    """DB가 뜰 때까지 기다렸다가 posts 테이블을 만든다."""
    for i in range(30):
        try:
            conn = get_conn()
            with conn, conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS posts (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(200) NOT NULL,
                        content TEXT NOT NULL,
                        author VARCHAR(50) NOT NULL DEFAULT '익명',
                        created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMP NOT NULL DEFAULT NOW()
                    )
                    """
                )
            conn.close()
            print("DB 준비 완료")
            return
        except Exception as e:
            print(f"DB 연결 대기 중... ({i + 1}/30) {e}")
            time.sleep(2)
    raise RuntimeError("DB에 연결할 수 없습니다")


def row_to_dict(row):
    d = dict(row)
    for k in ("created_at", "updated_at"):
        if d.get(k):
            d[k] = d[k].strftime("%Y-%m-%d %H:%M")
    return d


@app.get("/api/health")
def health():
    return {"status": "ok"}


# 목록 조회
@app.get("/api/posts")
def list_posts():
    conn = get_conn()
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT * FROM posts ORDER BY id DESC")
        rows = cur.fetchall()
    conn.close()
    return jsonify([row_to_dict(r) for r in rows])


# 하나 조회
@app.get("/api/posts/<int:post_id>")
def get_post(post_id):
    conn = get_conn()
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT * FROM posts WHERE id = %s", (post_id,))
        row = cur.fetchone()
    conn.close()
    if not row:
        return {"error": "글이 없습니다"}, 404
    return jsonify(row_to_dict(row))


# 작성
@app.post("/api/posts")
def create_post():
    data = request.get_json() or {}
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()
    author = (data.get("author") or "익명").strip() or "익명"
    if not title or not content:
        return {"error": "제목과 내용을 입력하세요"}, 400
    conn = get_conn()
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            "INSERT INTO posts (title, content, author) VALUES (%s, %s, %s) RETURNING *",
            (title, content, author),
        )
        row = cur.fetchone()
    conn.close()
    return jsonify(row_to_dict(row)), 201


# 수정
@app.put("/api/posts/<int:post_id>")
def update_post(post_id):
    data = request.get_json() or {}
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()
    if not title or not content:
        return {"error": "제목과 내용을 입력하세요"}, 400
    conn = get_conn()
    with conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            "UPDATE posts SET title = %s, content = %s, updated_at = NOW() "
            "WHERE id = %s RETURNING *",
            (title, content, post_id),
        )
        row = cur.fetchone()
    conn.close()
    if not row:
        return {"error": "글이 없습니다"}, 404
    return jsonify(row_to_dict(row))


# 삭제
@app.delete("/api/posts/<int:post_id>")
def delete_post(post_id):
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute("DELETE FROM posts WHERE id = %s", (post_id,))
        deleted = cur.rowcount
    conn.close()
    if not deleted:
        return {"error": "글이 없습니다"}, 404
    return {"result": "deleted"}


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
