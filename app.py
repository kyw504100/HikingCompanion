# 簡化版RAG後端 - 結合V3成功模式
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import requests

app = Flask(__name__)
CORS(app)

print("正在載入 CSV 資料...")
try:
    df = pd.read_csv('converted_data_fixed - Copy.csv', encoding='utf-8-sig')
    df = df[df['OBJECTID'] > 0].copy()
    print(f"載入成功！共 {len(df)} 條路線")
except Exception as e:
    print(f"載入CSV失敗: {e}")
    df = pd.DataFrame()

@app.route('/api/recommend', methods=['POST'])
def recommend():
    try:
        user_msg = request.json.get('message', '').strip()
        if not user_msg:
            return jsonify({"error": "請輸入問題"}), 400

        # 先調用Node.js後端獲取AI分析（V3模式）
        try:
            ai_response = requests.post('http://localhost:3001/api/chat', 
                                      json={'message': user_msg}, 
                                      timeout=60)
            ai_data = ai_response.json()
            ai_content = ai_data.get('choices', [{}])[0].get('message', {}).get('content', '')
            print("獲取AI回應成功")
            
            # 檢查AI是否拒絕了請求（支援中英文）
            if ("此聊天只適用於詢問行山相關的問題" in ai_content or 
                "This chat is only for hiking-related questions" in ai_content or
                "only for hiking" in ai_content or
                "hiking-related" in ai_content):
                print("AI拒絕了非行山相關問題")
                return jsonify({
                    "choices": [{"message": {"content": ai_content}}]
                })
                
        except Exception as e:
            print(f"Node.js後端不可用，使用簡單回應: {e}")
            # 如果Node.js後端不可用，檢查是否為行山相關問題
            hiking_keywords = ['行山', '登山', '山徑', '路線', '遠足', '健行', '山頂', '風景', '難度', '初學', '推薦',
                             'hiking', 'trail', 'mountain', 'trek', 'hike', 'climb', 'peak', 'route']
            if not any(keyword.lower() in user_msg.lower() for keyword in hiking_keywords):
                return jsonify({
                    "choices": [{"message": {"content": "此聊天只適用於詢問行山相關的問題。"}}]
                })
            
            ai_content = f"""根據你的需求，我為你推薦以下行山路線：

### **1. 龍脊** (起點: 石澳)
### ．**難度**﹕中級 ⭐⭐⭐☆☆ (有一定坡度，適合有經驗者)
### ．**路線**﹕石澳 → 打爛埕頂山 → 大浪灣
### ．**長度＆時長**﹕8.5公里 / 約3-4小時
### ．**交通**﹕去程：巴士9號至石澳；回程：巴士9號
### ．**特色**﹕香港島最美的行山徑，海景壯觀

### **2. 太平山頂環迴步行徑** (起點: 山頂)
### ．**難度**﹕初級 ⭐⭐☆☆☆ (平緩易行，適合初學者)
### ．**路線**﹕山頂廣場 → 盧吉道 → 山頂廣場
### ．**長度＆時長**﹕3.5公里 / 約1.5-2小時
### ．**交通**﹕去程：山頂纜車；回程：山頂纜車
### ．**特色**﹕360度全景觀景，夜景特別美麗

### **3. 獅子山** (起點: 黃大仙)
### ．**難度**﹕高級 ⭐⭐⭐⭐☆ (陡峭岩壁，具挑戰性)
### ．**路線**﹕黃大仙 → 獅子亭 → 獅子山頂
### ．**長度＆時長**﹕6公里 / 約4-5小時
### ．**交通**﹕去程：地鐵至黃大仙；回程：小巴至沙田
### ．**特色**﹕香港精神象徵，俐瞰維港全景

**行山小貼士**
**．裝備**：帶備充足水分、防曬用品、行山杖
**．天氣**：留意天氣變化，避免雨天或大霧行山
**．安全**：結伴同行，告知家人行程，帶備急救用品"""
            print("使用後備AI回應格式")

        if df.empty:
            # 如果沒有CSV數據，直接返回AI回應（V3模式）
            return jsonify({
                "choices": [{"message": {"content": ai_content}}]
            })

        # 基於用戶問題的簡單關鍵字篩選
        filtered_df = df.copy()
        
        # 難度篩選
        if any(word in user_msg for word in ['初學', '新手', '簡單', '容易']):
            filtered_df = filtered_df[filtered_df['Difficult_Ch'].str.contains('初級|容易', na=False)]
        elif any(word in user_msg for word in ['困難', '挑戰', '高級']):
            filtered_df = filtered_df[filtered_df['Difficult_Ch'].str.contains('高級|困難', na=False)]
        
        # 地區篩選
        if '港島' in user_msg or '香港島' in user_msg:
            filtered_df = filtered_df[filtered_df['Region_Ch'].str.contains('港島', na=False)]
        elif '新界' in user_msg:
            filtered_df = filtered_df[filtered_df['Region_Ch'].str.contains('新界', na=False)]
        elif '九龍' in user_msg:
            filtered_df = filtered_df[filtered_df['Region_Ch'].str.contains('九龍', na=False)]
            
        # 特定路線
        if '龍脊' in user_msg:
            filtered_df = filtered_df[filtered_df['Trail_name_Ch'].str.contains('龍脊', na=False)]
        elif '太平山' in user_msg or '山頂' in user_msg:
            filtered_df = filtered_df[filtered_df['Trail_name_Ch'].str.contains('太平山|山頂', na=False)]
        elif '獅子山' in user_msg:
            filtered_df = filtered_df[filtered_df['Trail_name_Ch'].str.contains('獅子山', na=False)]
            
        # 如果篩選後沒有結果，使用全部數據
        if filtered_df.empty:
            filtered_df = df.copy()
            
        # 選擇3條路線
        sample_size = min(3, len(filtered_df))
        sample_df = filtered_df.sample(n=sample_size)
        
        trails = []
        for _, row in sample_df.iterrows():
            try:
                # 安全處理長度
                length_m = row.get('length_m')
                if pd.notna(length_m) and length_m > 0:
                    length_str = f"{round(float(length_m) / 1000, 1)} 公里"
                else:
                    length_str = "約 5 公里"

                # 安全處理時間
                duration = row.get('duration_hours')
                if pd.notna(duration) and duration > 0:
                    duration_str = f"{float(duration):.1f} 小時"
                else:
                    duration_str = "約 2 小時"

                # 安全處理起點
                start_transport = row.get('start_transport_Ch', '')
                if pd.notna(start_transport) and str(start_transport).strip() and str(start_transport) != 'nan':
                    start_point = str(start_transport).split('，')[0].split('(')[0].strip()
                else:
                    start_point = "未知"

                # 使用WGS84坐標系統（經緯度）
                geom_wkt = row.get('geom_wkt_wgs84', '')
                if pd.notna(geom_wkt):
                    geom_wkt = str(geom_wkt)
                else:
                    geom_wkt = ''

                # 安全處理所有字段，避免nan
                name = str(row.get('Trail_name_Ch', '未知路線'))
                if name == 'nan': name = '未知路線'
                
                difficulty = str(row.get('Difficult_Ch', '未知'))
                if difficulty == 'nan': difficulty = '未知'
                
                transport = str(row.get('start_transport_Ch', '未知'))
                if transport == 'nan': transport = '未知'
                
                intro = str(row.get('introduction_Ch', '美麗的行山路線'))
                if intro == 'nan': intro = '美麗的行山路線'
                
                trail_data = {
                    "name": name,
                    "difficulty": difficulty,
                    "startPoint": start_point,
                    "route": f"{start_point} → {name}",
                    "length": f"{length_str} / 約{duration_str}",
                    "transport": f"去程：{transport[:50]}...",
                    "features": intro[:80] + "...",
                    "geom_wkt": geom_wkt
                }
                
                trails.append(trail_data)
                
            except Exception as e:
                print(f"處理單條路線時出錯: {e}")
                continue

        if not trails:
            return jsonify({
                "choices": [{"message": {"content": ai_content}}]
            })

        print(f"返回 {len(trails)} 條路線")
        print(f"AI原始回應內容: {ai_content[:200]}...")  # 在console顯示AI內容
        
        # 關鍵決定：使用AI的完整格式 + 提供真實地圖數據
        if len(ai_content) > 100 and ('初級' in ai_content or '中級' in ai_content or '高級' in ai_content) and '⭐' in ai_content:
            # AI已經提供了完整的格式化回應（含星星），但仍提供真實地圖數據
            print("使用AI的完整智能分析 + 真實地圖數據")
            return jsonify({
                "choices": [{"message": {"content": ai_content}}],
                "trails": trails  # 提供真實geom_wkt給地圖使用
            })
        else:
            # AI回應格式不完整，使用後備格式 + 真實數據
            print("使用後備AI格式 + 真實數據")
            return jsonify({
                "choices": [{"message": {"content": ai_content}}],
                "trails": trails
            })

    except Exception as e:
        print(f"後端錯誤: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"後端出錯: {str(e)}"}), 500

if __name__ == '__main__':
    print("RAG API 已啟動 → http://127.0.0.1:5000")
    app.run(host='127.0.0.1', port=5000, debug=True)