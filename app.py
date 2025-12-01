# app.py - 最終終極版（保證傳 trails + 正確長度時間 + 紅色路線）
from flask import Flask, request, jsonify
from flask_cors import CORS
import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer
import pandas as pd

app = Flask(__name__)
CORS(app)

print("正在載入 FAISS 資料庫...")
index = faiss.read_index('faiss_db/index.faiss')
df = pd.read_pickle('faiss_db/metadata.pkl')
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
print(f"載入成功！共 {len(df)} 條路線")

@app.route('/api/recommend', methods=['POST'])
def recommend():
    try:
        user_msg = request.json.get('message', '').strip()
        if not user_msg:
            return jsonify({"error": "請輸入問題"}), 400

        # 向量檢索
        q_emb = model.encode([user_msg]).astype('float32')
        faiss.normalize_L2(q_emb)
        _, indices = index.search(q_emb, 3)

        trails = []
        for idx in indices[0]:
            if idx >= len(df): continue
            row = df.iloc[idx]

            # 正確處理長度（公尺 → 公里，保留1位小數）
            length_m = row.get('length_m')
            length_str = f"約 {round(length_m / 1000, 1)} 公里" if pd.notna(length_m) and length_m > 0 else "約 5 公里"

            # 正確處理時間
            duration = row.get('duration_hours')
            duration_str = f"約 {duration:.1f} 小時" if pd.notna(duration) and duration > 0 else "約 2 小時"

            trails.append({
                "route_id": str(row.get('trail_id', '')),
                "name": str(row.get('Trail_name_Ch', '未知路線')),
                "difficulty": str(row.get('Difficult_Ch', '未知')),
                "start_point": (row.get('start_transport_Ch', '') or '').split('，')[0].split('(')[0].strip() if row.get('start_transport_Ch') else "未知",
                "length": length_str,
                "duration": duration_str,
                "geom_wkt": str(row.get('geom_wkt', ''))  # 關鍵！傳路線給前端畫紅線
            })

        # 簡單回應（可保留你原本的 DeepSeek 邏輯）
        ai_reply = f"已為你找到 {len(trails)} 條路線！例如：{trails[0]['name']}\n長度：{trails[0]['length']} | 時間：{trails[0]['duration']}"

        # 關鍵！一定要回傳 trails！
        return jsonify({
            "choices": [{"message": {"content": ai_reply}}],
            "trails": trails  # 這行決定卡片出現與否！
        })

    except Exception as e:
        print("後端錯誤：", e)
        return jsonify({"error": "後端出錯"}), 500

if __name__ == '__main__':
    print("RAG API 已啟動 → http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, debug=True)