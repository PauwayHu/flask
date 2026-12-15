from flask import Flask, jsonify, request
from flask_cors import CORS
import uuid

app = Flask(__name__)

# 啟用 CORS，允許前端跨來源存取 API
CORS(app)



# 建立模擬資料庫（至少 5 筆初始產品資料，id 使用 UUID 字串格式）
products = [
    {
        "id": str(uuid.uuid4()),
        "name": "美式咖啡",
        "category": "義式咖啡",
        "price": 75,
        "num": 50,
        "remark": "經典中深焙，冰熱皆宜"
    },
    {
        "id": str(uuid.uuid4()),
        "name": "拿鐵咖啡",
        "category": "義式咖啡",
        "price": 95,
        "num": 40,
        "remark": "搭配鮮奶，口感滑順"
    },
    {
        "id": str(uuid.uuid4()),
        "name": "卡布奇諾",
        "category": "義式咖啡",
        "price": 95,
        "num": 30,
        "remark": "綿密奶泡比例較高"
    },
    {
        "id": str(uuid.uuid4()),
        "name": "手沖耶加雪菲",
        "category": "單品咖啡",
        "price": 140,
        "num": 20,
        "remark": "帶有柑橘與茉莉花香"
    },
    {
        "id": str(uuid.uuid4()),
        "name": "冷萃黑咖啡",
        "category": "冷萃系列",
        "price": 90,
        "num": 25,
        "remark": "低溫萃取 12 小時，順口不苦澀"
    }
]


# ==========================================
# 共用函式：資料搜尋與驗證邏輯
# ==========================================

# 用 ID 尋找產品
def find_product(product_id):
    for product in products:
        if product["id"] == product_id:
            return product
    return None


# 檢查產品名稱是否重複（更新時可排除自己的 ID）
def is_name_duplicate(name, exclude_id=None):
    for product in products:
        if product["name"] == name and product["id"] != exclude_id:
            return True
    return False


# 取得並驗證前端傳入的 JSON 格式
def get_json_data():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return None
    return data


# 驗證產品欄位資料
# is_partial=False：用於 POST / PUT（檢查完整欄位）
# is_partial=True ：用於 PATCH（只檢查前端有傳入的欄位）
def validate_product_data(data, is_partial=False):
    # 1. 檢查是否包含完整欄位（僅針對 POST 與 PUT）
    if not is_partial:
        required_fields = ["name", "category", "price", "num", "remark"]
        for field in required_fields:
            if field not in data:
                return f"缺少必要欄位：{field}", 400

    # 2. 驗證產品名稱 (name)
    if "name" in data:
        name = data["name"]
        if not isinstance(name, str) or name.strip() == "":
            return "產品名稱必須為非空白文字", 400

    # 3. 驗證產品分類 (category)
    if "category" in data:
        category = data["category"]
        if not isinstance(category, str) or category.strip() == "":
            return "產品分類必須為非空白文字", 400

    # 4. 驗證產品價格 (price)：必須為非負數（排除布林值）
    if "price" in data:
        price = data["price"]
        if isinstance(price, bool) or not isinstance(price, (int, float)):
            return "產品價格必須為數字格式", 400
        if price < 0:
            return "產品價格不可為負數", 400

    # 5. 驗證庫存數量 (num)：必須為非負整數（排除布林值）
    if "num" in data:
        num = data["num"]
        if isinstance(num, bool) or not isinstance(num, int):
            return "庫存數量必須為整數格式", 400
        if num < 0:
            return "庫存數量不可為負數", 400

    # 6. 驗證產品備註 (remark)
    if "remark" in data:
        remark = data["remark"]
        if not isinstance(remark, str):
            return "產品備註必須為文字格式", 400

    return None, None


# ==========================================
# API 路由設定（相容 json-server 規格）
# ==========================================

# 伺服器狀態檢查
@app.route('/info', methods=['GET'])
def info():
    return jsonify({"message": "API運作正常"}), 200


# 1. 讀取全部產品：GET /product
@app.route('/product', methods=['GET'])
def product_get_all():
    # 直接回傳 JSON Array
    return jsonify(products), 200


# 2. 讀取指定產品：GET /product/:id
@app.route('/product/<string:product_id>', methods=['GET'])
def product_get_one(product_id):
    target = find_product(product_id)
    if target is None:
        return jsonify({"error": "查無此產品"}), 404

    # 直接回傳單筆 JSON Object
    return jsonify(target), 200


# 3. 新增產品：POST /product
@app.route('/product', methods=['POST'])
def product_add():
    data = get_json_data()
    if data is None:
        return jsonify({"error": "請傳送正確的 JSON 格式資料"}), 400

    # 驗證完整欄位
    error_msg, status_code = validate_product_data(data, is_partial=False)
    if error_msg:
        return jsonify({"error": error_msg}), status_code

    # 檢查產品名稱是否重複
    clean_name = data["name"].strip()
    if is_name_duplicate(clean_name):
        return jsonify({"error": "產品名稱已存在，不可重複"}), 409

    # 建立新產品資料（由系統自動產生 UUID，忽略前端可能傳入的 id）
    new_product = {
        "id": str(uuid.uuid4()),
        "name": clean_name,
        "category": data["category"].strip(),
        "price": data["price"],
        "num": data["num"],
        "remark": data["remark"]
    }

    products.append(new_product)

    # 直接回傳新增後的 JSON Object
    return jsonify(new_product), 201


# 4. 完整更新產品：PUT /product/:id
@app.route('/product/<string:product_id>', methods=['PUT'])
def product_update_full(product_id):
    target = find_product(product_id)
    if target is None:
        return jsonify({"error": "查無此產品"}), 404

    data = get_json_data()
    if data is None:
        return jsonify({"error": "請傳送正確的 JSON 格式資料"}), 400

    # PUT 必須提供完整的可編輯欄位
    error_msg, status_code = validate_product_data(data, is_partial=False)
    if error_msg:
        return jsonify({"error": error_msg}), status_code

    # 檢查更新後的名稱是否與其他產品重複
    clean_name = data["name"].strip()
    if is_name_duplicate(clean_name, exclude_id=product_id):
        return jsonify({"error": "產品名稱已存在，不可重複"}), 409

    # 執行完整更新（不修改 id）
    target["name"] = clean_name
    target["category"] = data["category"].strip()
    target["price"] = data["price"]
    target["num"] = data["num"]
    target["remark"] = data["remark"]

    return jsonify(target), 200


# 5. 部分更新產品：PATCH /product/:id
@app.route('/product/<string:product_id>', methods=['PATCH'])
def product_update_partial(product_id):
    target = find_product(product_id)
    if target is None:
        return jsonify({"error": "查無此產品"}), 404

    data = get_json_data()
    if data is None:
        return jsonify({"error": "請傳送正確的 JSON 格式資料"}), 400

    # PATCH 僅驗證前端有傳入的欄位
    error_msg, status_code = validate_product_data(data, is_partial=True)
    if error_msg:
        return jsonify({"error": error_msg}), status_code

    # 若有傳入名稱，檢查是否與其他產品重複
    if "name" in data:
        clean_name = data["name"].strip()
        if is_name_duplicate(clean_name, exclude_id=product_id):
            return jsonify({"error": "產品名稱已存在，不可重複"}), 409
        target["name"] = clean_name

    # 僅更新前端有傳入的欄位（忽略 id，不允許修改）
    if "category" in data:
        target["category"] = data["category"].strip()
    if "price" in data:
        target["price"] = data["price"]
    if "num" in data:
        target["num"] = data["num"]
    if "remark" in data:
        target["remark"] = data["remark"]

    return jsonify(target), 200


# 6. 刪除指定產品：DELETE /product/:id
@app.route('/product/<string:product_id>', methods=['DELETE'])
def product_delete(product_id):
    target = find_product(product_id)
    if target is None:
        return jsonify({"error": "查無此產品"}), 404

    products.remove(target)

    # 直接回傳被刪除的 JSON Object
    return jsonify(target), 200


# 啟動伺服器，Host 設定為 0.0.0.0，Port 設定為 8080
if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=8081)