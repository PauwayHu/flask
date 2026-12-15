from flask import Flask, jsonify, request
from datetime import datetime  # 修正 1：補上 datetime

app = Flask(__name__)

@app.route('/info')
def info():
    return jsonify({"message": "API運作正常"})

# 建立一個模擬資料庫
products = [
    {"id": 1, "name": "咖啡01", "price": 60, "created_at": "2026-11-26 14:57:19"},
    {"id": 2, "name": "美式咖啡", "price": 75, "created_at": "2026-11-26 15:01:12"},
    {"id": 3, "name": "拿鐵咖啡", "price": 95, "created_at": "2026-11-26 15:03:45"},
    {"id": 4, "name": "卡布奇諾", "price": 95, "created_at": "2026-11-26 15:06:20"},
    {"id": 5, "name": "摩卡咖啡", "price": 110, "created_at": "2026-11-26 15:09:08"},
    {"id": 6, "name": "焦糖瑪奇朵", "price": 115, "created_at": "2026-11-26 15:12:33"},
    {"id": 7, "name": "西西里檸檬咖啡", "price": 105, "created_at": "2026-11-26 15:15:50"},
    {"id": 8, "name": "燕麥奶拿鐵", "price": 120, "created_at": "2026-11-26 15:18:14"},
    {"id": 9, "name": "手沖耶加雪菲", "price": 140, "created_at": "2026-11-26 15:20:41"},
    {"id": 10, "name": "冷萃黑咖啡", "price": 90, "created_at": "2026-11-26 15:22:05"}
]

#用ID尋找產品的function
def find_product(id: int):
    for product in products:
        if product["id"] == id:
            return product
    return  None

# 建立 POST API 路由 /product
@app.route('/product', methods=['POST'])
def product_add():
    # 從前端接收資料 (JSON)
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error": "請傳送JSON格式的資料"}), 400

    # 取得產品名稱與價格
    name = data.get("name")
    price = data.get("price")

    # 修正 3：避免 price 為 0 時被誤判為空值
    if not name or price is None:
        return jsonify({"error": "請提供產品與價格"}), 400

    # 將資料擺入模擬資料庫 products
    product = {
        "id": len(products) + 1,
        "name": name,
        "price": price,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    products.append(product)  # 修正 2：改為 append(product)

    return jsonify({"message": "新增成功", "newdata": product, "products": products}), 201

#建立 GET API路由/product
@app.route('/product', methods=['GET'])
def product_get_all():
    return jsonify({"message" : "產品資料讀取成功", "products" : products})

# 建立 GET API路由 /product/id
@app.route("/product/<int:id>", methods=["GET"])
def product_get(id):
    #尋找指定ID的產品
    for product in products:
        if product["id"] == id:
            return jsonify({
                "message" : "產品讀取成功",
                "product" : product
            }), 200
        
    return jsonify({"error" : "查無此產品"}), 404

@app.route("/product/<int:id>", methods=["DELETE"])
def product_delete(id):
    #尋找指定ID的產品
    for product in products:
            if product["id"] == id:
                #刪除指定產品
                products.remove(product)

                return jsonify({
                    "message" : "產品刪除成功",
                    "product" : product
                }), 200
    return jsonify({"error" : "查無此產品"})

# 建立 DELETE API路由 /product/id
@app.route("/product/<int:id>", methods=["PUT"])
def product_update(id):
    # 從前端接收資料 (JSON)
    try:
        data = request.get_json()
        if data is None:
            raise ValueError
    except Exception:
        return jsonify({"error": "請傳送JSON格式的資料"}), 400

    # 取得產品名稱與價格
    name = data.get("name")
    price = data.get("price")

    # 資料驗證
    if name is not None and not isinstance(name, str):
        return jsonify({"error" : "產品名稱必須為文字格式"}), 400
    if price is not None and not isinstance(price, (int, float)):
        return jsonify({"error" : "產品名稱必須為數字格式"}), 400
    if isinstance(price, (int, float)) and price < 0:
        return jsonify({"error" : "產品價格不可為負"}), 400
    

    #尋找要更新的產品
    target = find_product(id)
    if target is None:
        return jsonify({"error" : "查無此產品"})
    if target is not None:
        for product in products:
            if product["id"] != id and product["name"] == name:
                return jsonify({"error" : "產品名稱已存在,不可重複"}), 409

    #執行更新
    if name is not None:
        target["name"] = name
    if price is not None:
        target["price"] = price

    return jsonify({"message" : "更新成功", "product" : target}), 200

# 啟動伺服器, port 設定為 8080
if __name__ == '__main__':
    app.run(debug=True, host="0.0.0.0", port=8080)