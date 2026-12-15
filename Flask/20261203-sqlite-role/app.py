from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import uuid

app = Flask(__name__)
CORS(app)  # 允許跨來源請求 (CORS)，讓前端 Live Server 可以呼叫 API


# 自動建立資料庫
def init_db():
    conn = sqlite3.connect('member.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            auth_token TEXT,
            role TEXT NOT NULL DEFAULT 'member',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 檢查預設會員是否存在
    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    row = cursor.fetchone()

    if row is None:
        # 新增 admin/admin role:admin
        username = "admin"
        password = "admin"
        email = "admin@admin.com"
        role = "admin"

        # 密碼加密
        hashed_password = generate_password_hash(password)

        cursor.execute(
            "INSERT INTO users (username, password, email, role) VALUES (?, ?, ?, ?)",
            (username, hashed_password, email, role)
        )
        print("預設管理員建置成功")

    conn.commit()
    conn.close()


# 測試API
@app.route('/info')
def info():
    # 身分驗證
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    return jsonify({
        "message": "API正常",
        "user": login_user
    }), 200


# 註冊新會員 API /member POST
@app.route('/member', methods=['POST'])
def member_add():
    # 從前端接收資料 (JSON)
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error": "請傳送JSON格式的資料"}), 400

    # 取得 username、password、email
    username = data.get("username")
    password = data.get("password")
    email = data.get("email")

    if username is None or not isinstance(username, str):
        return jsonify({"error": "username必須為文字格式"}), 400
    if password is None or not isinstance(password, str):
        return jsonify({"error": "password必須為文字格式"}), 400
    if email is None or not isinstance(email, str):
        return jsonify({"error": "email必須為文字格式"}), 400

    # 連線到資料庫
    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()

    # 檢查帳號是否已經存在
    cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
    existing_username = cursor.fetchone()
    if existing_username:
        conn.close()
        return jsonify({"error": "此帳號已經存在"}), 409

    # 密碼雜湊 (hash)
    hashed_password = generate_password_hash(password)

    # 新增到資料庫（存入雜湊後的 hashed_password）
    cursor.execute(
        "INSERT INTO users (username, password, email) VALUES (?, ?, ?)",
        (username, hashed_password, email)
    )
    conn.commit()
    conn.close()

    return jsonify({
        "message": "會員註冊成功",
        "username": username,
        "role": "member"
    }), 201


# 會員登入 API /member/login POST
@app.route('/member/login', methods=['POST'])
def member_login():
    # 從前端接收資料
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error": "請傳送JSON格式的資料"}), 400

    # 取得 username 與 password
    username = data.get("username")
    password = data.get("password")

    if username is None or not isinstance(username, str):
        return jsonify({"error": "username必須為文字格式"}), 400
    if password is None or not isinstance(password, str):
        return jsonify({"error": "password必須為文字格式"}), 400

    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, password, email, role, created_at FROM users WHERE username = ?",
        (username,)
    )
    row = cursor.fetchone()

    if row is None:
        conn.close()
        return jsonify({"error": "帳號密碼錯誤"}), 400

    # 比對密碼：check_password_hash(資料庫雜湊密碼, 使用者輸入的明碼)
    if not check_password_hash(row[2], password):
        conn.close()
        return jsonify({"error": "帳號密碼錯誤"}), 400

    # 產生 Auth Token
    auth_token = uuid.uuid4().hex

    # 將 Auth Token 更新至資料庫
    cursor.execute("UPDATE users SET auth_token = ? WHERE id = ?", (auth_token, row[0]))
    conn.commit()
    conn.close()

    user = {
        "id": row[0],
        "username": row[1],
        "email": row[3],
        "role": row[4],
        "created_at": row[5],
        "auth_token": auth_token
    }

    return jsonify({
        "message": "登入成功",
        "auth_token": auth_token,
        "user": user
    }), 200


# 會員登出 API /member/logout POST
@app.route("/member/logout", methods=["POST"])
def member_logout():
    # 身分驗證
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()

    # 將目前登入會員的 auth_token 設為 NULL
    cursor.execute("UPDATE users SET auth_token = NULL WHERE id = ?", (login_user["id"],))
    conn.commit()
    conn.close()

    return jsonify({"message": "登出成功"}), 200


# 驗證登入狀態 API /member/checktoken GET
@app.route("/member/checktoken", methods=["GET"])
def member_checktoken():
    # 身分驗證
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "登入狀態失效,請重新登入"}), 401

    return jsonify({
        "message": "登入狀態成功",
        "user": login_user
    }), 200


# 查詢所有會員 API /member GET
@app.route('/member', methods=['GET'])
def member_get_all():
    # 身分驗證 確認auth_token是否合法
    login_user = check_auth_token()
    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    # 權限控管(僅限admin)
    if login_user["role"] != "admin":
        return jsonify({"error": "沒有管理權限"}), 403

    conn = sqlite3.connect('member.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, role, created_at FROM users")
    rows = cursor.fetchall()
    conn.close()

    # 將撈取出來的資料轉成陣列(物件)
    users = []
    for row in rows:
        user = {
            "id": row[0],
            "username": row[1],
            "email": row[2],
            "role": row[3],
            "created_at": row[4]
        }
        users.append(user)

    return jsonify({
        "message": "取得所有會員資料成功",
        "members": users
    }), 200


# 查詢單一會員 API /member/<id> GET
@app.route('/member/<int:id>', methods=['GET'])
def member_get_one(id):
    # 身分驗證 確認auth_token 是否合法
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    # 權限控管(僅限本人或admin)
    if login_user["role"] != "admin" and login_user["id"] != id:
        return jsonify({"error": "沒有操作權限"}), 403

    conn = sqlite3.connect('member.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, role, created_at FROM users WHERE id = ?", (id,))

    row = cursor.fetchone()
    conn.close()

    # 檢查是否有找到該會員
    if row is None:
        return jsonify({"error": "查無此會員"}), 404

    # 將單筆資料轉成物件
    user = {
        "id": row[0],
        "username": row[1],
        "email": row[2],
        "role": row[3],
        "created_at": row[4]
    }

    return jsonify({
        "message": "取得會員資料成功",
        "member": user
    }), 200


# 修改(更新)會員資料 API /member/<id> PATCH (只允許更新 email)
@app.route('/member/<int:id>', methods=['PATCH'])
def member_update(id):
    # 身分驗證 確認auth_token 是否合法
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    # 權限控管(僅限本人或admin)
    if login_user["role"] != "admin" and login_user["id"] != id:
        return jsonify({"error": "沒有操作權限"}), 403

    # 從前端接收資料 (JSON)
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error": "請傳送JSON格式的資料"}), 400

    # 取得 email
    email = data.get("email")

    if email is None or not isinstance(email, str):
        return jsonify({"error": "email必須為文字格式"}), 400

    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET email = ? WHERE id = ?", (email, id))

    # 判斷是否有更新會員資料
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "查無此會員"}), 404

    conn.commit()
    conn.close()

    return jsonify({
        "message": "會員更新成功",
        "id": id,
        "email": email
    }), 200


# 修改(更新)會員密碼 API /member/<id>/password PATCH
@app.route('/member/<int:id>/password', methods=['PATCH'])
def member_update_password(id):
    # 身分驗證 確認auth_token 是否合法
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    # 權限控管(僅限本人或admin)
    if login_user["role"] != "admin" and login_user["id"] != id:
        return jsonify({"error": "沒有操作權限"}), 403

    # 從前端接收資料 (JSON)
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error": "請傳送JSON格式的資料"}), 400

    # 取得新密碼
    password = data.get("password")

    if password is None or not isinstance(password, str):
        return jsonify({"error": "password必須為文字格式"}), 400

    # 將新密碼雜湊 (hash)
    hashed_password = generate_password_hash(password)

    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()
    # 更新密碼
    cursor.execute("UPDATE users SET password = ? WHERE id = ?", (hashed_password, id))

    # 判斷是否有更新會員資料
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "查無此會員"}), 404

    conn.commit()
    conn.close()

    return jsonify({
        "message": "密碼更新成功",
        "id": id
    }), 200


# 刪除會員 API /member/<id> DELETE
@app.route('/member/<int:id>', methods=['DELETE'])
def member_delete(id):
    # 身分驗證 確認auth_token 是否合法
    login_user = check_auth_token()

    if login_user is None:
        return jsonify({"error": "請先登入會員"}), 401

    # 權限控管(僅限本人或admin)
    if login_user["role"] != "admin" and login_user["id"] != id:
        return jsonify({"error": "沒有操作權限"}), 403

    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()

    # 避免 admin 被刪除
    cursor.execute("SELECT username, role FROM users WHERE id = ?", (id,))
    row = cursor.fetchone()

    if row is None:
        conn.close()
        return jsonify({"error": "查無此會員"}), 404

    # 避免 初始admin 被刪除
    if row[0] == "admin":
        conn.close()
        return jsonify({"error": "不可刪除預設管理員"}), 403

    # 避免 role:admin 被刪除
    if row[1] == "admin" and login_user["id"] != id:
        conn.close()
        return jsonify({"error": "不可刪除預設管理員"}), 403

    # 刪除指定會員
    cursor.execute("DELETE FROM users WHERE id = ?", (id,))

    # 判斷是否有更新
    if cursor.rowcount == 0:
        conn.close()
        return jsonify({"error": "查無此會員"}), 404

    conn.commit()
    conn.close()

    return jsonify({
        "message": "會員刪除成功",
        "id": id
    }), 200


# 驗證 Auth_Token
def check_auth_token():
    # 從Header 取得Auth Token
    auth_token = request.headers.get("Auth-Token")

    if not auth_token:
        return None

    # 查詢這筆auth_token 所對應到的會員
    conn = sqlite3.connect("member.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, role FROM users WHERE auth_token = ?", (auth_token,))
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return None

    user = {
        "id": row[0],
        "username": row[1],
        "email": row[2],
        "role": row[3]
    }

    return user


if __name__ == '__main__':
    init_db()
    app.run(host="0.0.0.0", debug=True, port=8080)