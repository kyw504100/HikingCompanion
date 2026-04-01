#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import json
import pickle
import numpy as np
import pandas as pd
import faiss
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import sql
from flask import Flask, request, jsonify
from flask_cors import CORS
from sentence_transformers import SentenceTransformer
import requests
import geocode
from datetime import datetime
import uuid

# Remove conflicting SSL env vars
keys_to_remove = ['REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE', 'SSL_CERT_FILE']
for key in keys_to_remove:
    if key in os.environ:
        del os.environ[key]

app = Flask(__name__)
CORS(app)

# ========== CONFIG ==========
DB_CONFIG = {
    'dbname': 'hiking_trails',
    'user': 'postgres',
    'password': '1234',
    'host': 'localhost',
    'port': '5432'
}

TABLE_NAME = 'hiking_trails'
INDEX_PATH = 'faiss_db/index.faiss'
METADATA_PATH = 'faiss_db/metadata.pkl'
API_KEY = 'sk-53eb9b352ef94e70aefaf6cddc66efd8'
GCP_KEY = "AIzaSyCv9zuzN5rYiuXkJJNPaEQzVkz5OX3AW6I"

# ========== EVALUATION LOGGING CONFIG ==========
EVAL_LOG_DIR = 'evaluation_logs'
if not os.path.exists(EVAL_LOG_DIR):
    os.makedirs(EVAL_LOG_DIR)

EVAL_LOG_FILE = os.path.join(EVAL_LOG_DIR, f'queries_{datetime.now().strftime("%Y%m%d")}.jsonl')

def log_query_evaluation(user_msg, response, trails, location_extracted, filters, 
                          vector_ids, execution_time_ms, error=None, session_id=None):
    """
    Log query and response for evaluation purposes
    Only logs valid queries (not rejected ones)
    """
    # 如果是被拒絕的查詢，不記錄到 evaluation log
    if response.get("rejected", False):
        print(f"[{session_id}] Skipping logging for rejected query")
        return session_id
    
    if session_id is None:
        session_id = str(uuid.uuid4())
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "session_id": session_id,
        "query": {
            "message": user_msg,
            "language": detect_language(user_msg),
            "filters": filters,
            "location_extracted": location_extracted,
            "vector_search_ids": vector_ids
        },
        "response": {
            "ai_content": response.get("ai_content", ""),
            "trails": trails,
            "trails_count": len(trails)
        },
        "metrics": {
            "execution_time_ms": execution_time_ms,
            "trails_returned": len(trails),
            "has_error": error is not None
        }
    }
    
    if error:
        log_entry["error"] = str(error)
    
    # Write to JSONL file (one JSON object per line)
    with open(EVAL_LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
    
    return session_id

print("Loading embedding model...")
encoder = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

# Scenic-related keywords
SCENIC_KEYWORDS = [
    "風景", "景色", "美景", "海景", "山景", "觀景", "觀海", "日落", "天際線",
    "panorama", "view", "scenic", "壯觀", "漂亮", "優美", "靚景", "beautiful"
]

URL_KEYWORD_PATTERNS = ['url', 'link', 'website', 'web', 'href', 'source']

# ========== Landmark Aliases ==========
LANDMARK_ALIASES = {
    '獅子山': ['獅子山', '獅子山路線', '獅子山徑', '獅子山歷史徑', '獅子山郊遊徑', 'Lion Rock', 'Lion Rock Trail', 'Lion Rock Heritage Trail'],
    '龍脊': ['龍脊', '龍脊徑', "Dragon's Back", 'Dragons Back'],
    '大帽山': ['大帽山', '大帽山徑', '大帽山郊遊徑', 'Tai Mo Shan', 'Tai Mo Shan Trail'],
    '鳳凰山': ['鳳凰山', '鳳凰徑', 'Lantau Peak', 'Phoenix Trail'],
    '萬宜水庫': ['萬宜水庫', '萬宜', 'High Island Reservoir'],
    '東壩': ['東壩', '萬宜東壩', 'East Dam'],
    '大嶼山': ['大嶼山', 'Lantau', 'Lantau Island'],
    '西貢': ['西貢', 'Sai Kung'],
    '梅窩': ['梅窩', 'Mui Wo'],
    '石澳': ['石澳', 'Shek O'],
}

# ========== District Keywords ==========
DISTRICT_KEYWORDS = {
    '荃灣': ['荃灣', '荃錦', '川龍', '城門', '大帽山'],
    '沙田': ['沙田', '火炭', '馬鞍山', '大圍', '針山', '草山', '道風山', '獅子山'],
    '大埔': ['大埔', '大埔滘', '鳳園', '船灣', '八仙嶺'],
    '粉嶺': ['粉嶺', '鶴藪', '流水響', '蓮麻坑'],
    '元朗': ['元朗', '錦田', '八鄉', '大棠'],
    '西貢': ['西貢', '北潭涌', '萬宜', '清水灣', '蚺蛇尖'],
    '屯門': ['屯門', '青山', '藍地'],
}

def detect_language(text):
    """Simple language detection"""
    if not text:
        return 'zh'
    clean = re.sub(r'[^\w]', '', text)
    if not clean:
        return 'zh'
    ascii_count = sum(1 for c in clean if ord(c) < 128 and c.isalpha())
    total_chars = len(clean)
    if ascii_count / total_chars > 0.6:
        return 'en'
    return 'zh'

def is_hiking_related(user_msg):
    """
    判斷用戶問題是否與行山、遠足、路線推薦相關
    返回 (is_relevant, reason)
    """
    msg_lower = user_msg.lower()
    
    # 行山相關的關鍵詞（正面關鍵詞）
    hiking_keywords = [
        '行山', '遠足', '爬山', '登山', 'hiking', 'trail', 'trekking',
        '路線', 'route', '郊遊', '行山路線', '遠足徑', '行山徑',
        '難度', 'difficulty', '風景', 'scenic', 'view', '景色',
        '起點', '終點', '交通', 'transport', '長度', 'length',
        '初學', '新手', 'beginner', 'easy', '簡單', '容易',
        '中級', 'moderate', '困難', 'hard', '挑戰', 'challenging',
        '推薦', 'recommend', '介紹', '介紹路線',
        '獅子山', '大帽山', '龍脊', '鳳凰山', '麥理浩', '衛奕信',
        '港島徑', '鳳凰徑', '大嶼山', '西貢', '荃灣', '沙田', '屯門', '元朗',
        '郊野公園', 'country park', '水塘', '水庫', 'reservoir','輪椅徑','wheel chair trails'
    ]
    
    # 明顯不相關的關鍵詞（負面關鍵詞）
    irrelevant_keywords = [
        '股票', '投資', '理財', 'stocks', 'investment', '基金', 'fund',
        '餐廳', '美食', '食評', 'restaurant', 'food', 'cafe', '咖啡',
        '電影', '電視', 'movie', 'tv', 'film', '劇集',
        '天氣', 'weather', '天文台', '下雨', '溫度',
        '政治', '選舉', 'election', 'politics', '政府', '立法會',
        '科技', '手機', '電腦', 'tech', 'phone', 'computer', '程式',
        '旅遊', '旅行', '酒店', 'travel', 'hotel', 'tourism', '機票',
        '購物', 'shopping', '商店', '商場', '百貨',
        '教育', '學校', '大學', 'education', 'school', '課程',
        '醫療', '醫生', '醫院', 'medical', 'doctor', '診所',
        '音樂', '歌曲', 'music', 'song', '演唱會',
        '遊戲', '打機', 'game', 'gaming', '電競',
        '寵物', '動物', 'pet', 'animal', '貓', '狗',
        '運動', '健身', 'sports', 'fitness', 'gym', '籃球', '足球',
        '求職', '工作', 'job', 'career', 'work', '招聘',
        '汽車', '車', 'car', '買車', '賣車',
        '法律', '律師', 'law', 'legal',
        '美容', '化妝', 'beauty', 'makeup', '護膚',
        '結婚', '婚禮', 'wedding', '婚紗'
    ]
    
    # 特殊：如果只提到交通但沒有行山相關
    transport_only = ['巴士', '地鐵', '小巴', '交通路線', '點去', '點樣去']
    has_transport_only = any(kw in msg_lower for kw in transport_only)
    has_hiking = any(kw in msg_lower for kw in hiking_keywords)
    
    # 如果只有交通相關，沒有行山相關，可能不相關
    if has_transport_only and not has_hiking:
        return False, "問題只提到交通，但與行山路線無關"
    
    # 檢查是否包含明顯不相關的關鍵詞
    for kw in irrelevant_keywords:
        if kw in msg_lower:
            # 如果同時也有行山關鍵詞，可能是誤判
            if has_hiking:
                continue
            return False, f"問題與行山無關（涉及 {kw}）"
    
    # 檢查是否包含行山相關關鍵詞
    if has_hiking:
        return True, "與行山相關"
    
    # 如果問題很短（少於3個字），可能需要進一步判斷
    if len(user_msg.strip()) < 3:
        return False, "問題太模糊，無法確定是否與行山相關"
    
    # 默認情況：如果沒有明顯的行山關鍵詞，判斷為不相關
    return False, "問題與行山路線推薦無關"

def generate_rejection_response(lang, reason):
    """
    生成拒絕回答的回應
    """
    if lang == 'en':
        responses = {
            'default': "I'm a hiking trail recommendation assistant. I can only help you find hiking trails in Hong Kong. Please ask me about trail recommendations, difficulty levels, transportation, or scenic views.",
            'transport_only': "I notice you're asking about transportation. While I can provide transportation information for hiking trails, I'm specifically designed to recommend hiking routes. Please ask about hiking trails in Hong Kong, such as 'Recommend easy hiking trails in Sai Kung' or 'What are the best trails with scenic views?'",
            'irrelevant': "I'm sorry, but I'm designed to help with hiking trail recommendations only. I can't answer questions about other topics. Please ask me about Hong Kong hiking trails! For example: 'Recommend beginner-friendly trails in Hong Kong' or 'What are the most scenic hiking routes?'",
            'too_vague': "I'm not sure what you're asking about. I'm a hiking trail assistant - I can recommend hiking trails in Hong Kong, provide difficulty levels, transportation info, and scenic views. How can I help you with hiking today? For example: 'Show me trails in Tai Po' or 'What are easy trails for beginners?'"
        }
    else:
        responses = {
            'default': "我是行山路線推薦助手，只能幫你推薦香港的行山路線。請詢問關於路線推薦、難度、交通、風景等相關問題。例如：'推薦西貢的初學路線' 或 '有什麼風景好的行山路線？'",
            'transport_only': "我注意到你在詢問交通資訊。雖然我可以提供行山路線的交通資料，但我是專門推薦行山路線的助手。請詢問香港的行山路線推薦，例如：'西貢有什麼行山路線？' 或 '推薦大嶼山的行山徑'",
            'irrelevant': "抱歉，我是專門推薦行山路線的助手，無法回答其他領域的問題。請詢問香港的行山路線！例如：'有什麼適合新手的行山路線？' 或 '大帽山行山難度高嗎？'",
            'too_vague': "我不太確定你在問什麼。我是行山路線助手，可以推薦香港的行山路線、提供難度等級、交通資訊和風景特色。今天有什麼行山路線可以幫你推薦嗎？例如：'荃灣附近有什麼行山路線？' 或 '推薦有海景的行山徑'"
        }
    
    # 根據原因選擇合適的回應
    if '交通' in reason or 'transport' in reason:
        return responses['transport_only']
    elif '模糊' in reason or 'vague' in reason:
        return responses['too_vague']
    elif '無關' in reason or 'irrelevant' in reason:
        return responses['irrelevant']
    else:
        return responses['default']

# ========= Rule-based 地點提取（寧缺毋濫） =========
def extract_location_phrases(user_msg):
    """
    輕量級地點片語提取（偏向「寧缺毋濫」）
    例：我現在在香港恒生大學，推薦附近行山路線 -> 香港恒生大學
    """
    import re

    text = (user_msg or "").strip()
    candidates = []

    # 1) 常見句型（不使用 look-behind）
    # 我現在在香港恒生大學附近日...
    m = re.search(r'我(?:而家|現在)?在([^\s，。！？,.]{2,20}?)(?:附近|一帶)?', text)
    if m:
        loc = m.group(1).strip()
        if loc:
            candidates.append(loc)

    # 在荃灣附近行山...
    for m in re.finditer(r'在([^\s，。！？,.]{2,20}?)(?:附近|一帶)', text):
        loc = m.group(1).strip()
        # 嘗試排除「推薦在X附近」「建議在X附近」這類
        prefix_idx = m.start()
        prefix = text[max(0, prefix_idx-2):prefix_idx]
        if prefix in ['推薦', '建議']:
            continue
        if loc and loc not in candidates:
            candidates.append(loc)

    # 由大埔墟出發 / 從沙田站出發
    for m in re.finditer(r'(?:由|從)([^\s，。！？,.]{2,15}?)(?:出發|開始|起步)', text):
        loc = m.group(1).strip()
        if loc and loc not in candidates:
            candidates.append(loc)

    # 去西貢行山
    for m in re.finditer(r'去([^\s，。！？,.]{2,15}?)(?:行山|遠足|hiking)', text):
        loc = m.group(1).strip()
        if loc and loc not in candidates:
            candidates.append(loc)

    # 荃灣附近的行山路線
    for m in re.finditer(r'([^\s，。！？,.]{2,15}?)(?:附近的?行山|附近的?路線|一帶的?路線)', text):
        loc = m.group(1).strip()
        if loc and loc not in candidates:
            candidates.append(loc)

    # 2) 地點後綴
    suffixes = [
        '大學', '學院', '學校', '中學', '小學',
        '公園', '遊樂場', '球場', '泳池',
        '地鐵站', '港鐵站', '巴士站', '總站', '車站', '站',
        '商場', '廣場', '中心', '城', '大廈', '大樓',
        '水庫', '海灘', '泳灘', '碼頭',
        '山頂', '山腳',
        '新村', '邨', '屋邨', '屋苑', '花園',
        '道', '街', '路', '徑',
    ]
    for suf in suffixes:
        pat = rf'[\u4e00-\u9fffA-Za-z0-9]{{1,15}}{re.escape(suf)}'
        for m in re.finditer(pat, text):
            loc = m.group(0).strip()
            if loc and loc not in candidates:
                candidates.append(loc)

    # 3) 英文 near / in ... area / at ... station
    en_patterns = [
        r'(?i)near\s+([A-Za-z0-9\s]{3,40})',
        r'(?i)around\s+([A-Za-z0-9\s]{3,40})',
        r'(?i)in\s+([A-Za-z0-9\s]{3,40})\s+area',
        r'(?i)at\s+([A-Za-z0-9\s]{3,40})\s+station',
    ]
    for p in en_patterns:
        for m in re.finditer(p, text):
            loc = m.group(1).strip()
            if loc and loc not in candidates:
                candidates.append(loc)

    # 4) 清洗
    stop_words = ['推薦', '附近行山路', '附近行山', '附近路線', '行山路線', '行山', '路線', '推薦附近']

    clean_locations = []
    for loc in candidates:
        if len(loc) < 2:
            continue
        if loc in stop_words:
            continue

        # 去掉前綴
        for sw in ['推薦', '想去', '想喺', '想在', '請問', '建議']:
            if loc.startswith(sw) and len(loc) > len(sw) + 1:
                loc = loc[len(sw):].strip()

        if loc.startswith('在') and len(loc) > 2:
            loc = loc[1:].strip()

        # 去掉「我在」「我現在在」等
        loc = loc.replace('我現在在', '').replace('我而家在', '').replace('我在', '').strip()

        if loc and loc not in clean_locations:
            clean_locations.append(loc)

    result = '、'.join(clean_locations)
    print(f"[LocationExtractor] input    : {user_msg}")
    print(f"[LocationExtractor] raw      : {candidates}")
    print(f"[LocationExtractor] extracted: {result if result else '（無）'}")
    return result

# ========= 用 DeepSeek AI 做地點實體抽取 =========
def ai_extract_locations(user_msg):
    """
    用 DeepSeek 做地點實體抽取，輸出 list[str]。
    若 API 或 JSON 有問題則回傳空 list。
    """
    try:
        prompt = (
            "你是一個專門抽取「地點名稱」的工具。\n"
            "只考慮真實世界中的地點，例如：學校、車站、地鐵站、商場、公園、山、郊野公園、村落、城市、地區。\n"
            "忽略動作詞（例如：推薦、行山、路線、附近）、形容詞和普通名詞。\n"
            "使用 JSON 格式回覆，鍵為 locations，值為字串陣列。\n"
            "例如：\n"
            "輸入：我現在在香港恒生大學，推薦附近行山路線\n"
            "輸出：{\"locations\": [\"香港恒生大學\"]}\n\n"
            f"現在的輸入：{user_msg}\n"
            "請只輸出 JSON，不要加任何解釋。"
        )

        resp = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {API_KEY}",
            },
            json={
                "model": "deepseek-chat",
                "messages": [
                    {
                        "role": "system",
                        "content": "你只負責從句子中抽取地點名稱，並用 JSON 回覆。"
                    },
                    {"role": "user", "content": prompt},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.0,
                "max_tokens": 256,
            },
            timeout=20,
        )

        if resp.status_code != 200:
            print(f"[AI Location] HTTP error: {resp.status_code} {resp.text}")
            return []

        data = resp.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        try:
            obj = json.loads(content)
        except Exception as e:
            print(f"[AI Location] JSON parse error: {e}, content={content}")
            return []

        locs = obj.get("locations")
        if isinstance(locs, list):
            cleaned = []
            for x in locs:
                if isinstance(x, str):
                    x = x.strip()
                    if x:
                        cleaned.append(x)
            print(f"[AI Location] extracted: {cleaned}")
            return cleaned

        return []

    except Exception as e:
        print(f"[AI Location] exception: {e}")
        return []

def expand_query_with_aliases(query_text):
    """擴展查詢文字：加入地標別名"""
    expanded = query_text
    query_lower = query_text.lower()

    for landmark, aliases in LANDMARK_ALIASES.items():
        if any(alias.lower() in query_lower for alias in aliases):
            expanded += ' ' + ' '.join(aliases)
            print(f"偵測到地標 '{landmark}'，擴展查詢...")
            break

    return expanded

def wkt_to_geojson(wkt_string):
    if not wkt_string or str(wkt_string).strip() == '':
        return None

    wkt_str = str(wkt_string).strip()

    try:
        if wkt_str.upper().startswith('LINESTRING'):
            wkt_clean = wkt_str.replace('LINESTRING(', '').replace('LINESTRING (', '').replace(')', '').strip()
            points = wkt_clean.split(',')
            coordinates = []

            for point in points:
                coords = point.strip().split()
                if len(coords) >= 2:
                    try:
                        lon = float(coords[0])
                        lat = float(coords[1])
                        if 113.8 <= lon <= 114.5 and 22.1 <= lat <= 22.6:
                            coordinates.append([lon, lat])
                    except ValueError:
                        continue

            if len(coordinates) >= 2:
                return {
                    "type": "LineString",
                    "coordinates": coordinates
                }

    except Exception as e:
        print(f"WKT 轉換錯誤: {e}, 原始字串前50字: {wkt_str[:50]}")

    return None

class VectorDBClient:
    def __init__(self, index_path=INDEX_PATH, metadata_path=METADATA_PATH):
        self.index = None
        self.metadata = None
        self.loaded = False
        self.url_col = None

        try:
            if os.path.exists(index_path) and os.path.exists(metadata_path):
                print("Loading FAISS index and metadata...")
                self.index = faiss.read_index(index_path)
                with open(metadata_path, 'rb') as f:
                    self.metadata = pickle.load(f)

                if not isinstance(self.metadata, pd.DataFrame):
                    self.metadata = pd.DataFrame(self.metadata)

                def get_col(name):
                    return self.metadata[name].fillna('').astype(str) if name in self.metadata.columns else pd.Series([''] * len(self.metadata))

                combined = (
                    get_col('trail_name_ch') + ' ' +
                    get_col('trail_name_en') + ' ' +
                    get_col('introduction_ch') + ' ' +
                    get_col('introduction_en') + ' ' +
                    get_col('start_transport_ch') + ' ' +
                    get_col('start_transport_en') + ' ' +
                    get_col('region_ch') + ' ' +
                    get_col('region_en') + ' ' +
                    get_col('difficult_ch') + ' '
                ).map(lambda s: re.sub(r'\s+', ' ', s.strip()).lower())

                self.metadata['combined_text'] = combined
                self.metadata = self.metadata.reset_index(drop=True)

                found = None
                for c in self.metadata.columns:
                    lc = c.lower()
                    if any(k in lc for k in URL_KEYWORD_PATTERNS):
                        found = c
                        break
                self.url_col = found

                self.loaded = True
                print(f"Vector DB loaded; metadata rows: {len(self.metadata)}")
            else:
                print("Index/metadata not found.")
        except Exception as e:
            print(f"Failed to load Vector DB: {e}")
            self.loaded = False

    def _normalize(self, v):
        norm = np.linalg.norm(v, axis=1, keepdims=True)
        norm[norm == 0] = 1e-10
        return v / norm

    def _row_has_url(self, row):
        if not self.url_col:
            return False
        val = row.get(self.url_col)
        if val is None:
            return False
        try:
            return bool(str(val).strip())
        except:
            return False

    def search(self, query_text, filters=None, top_k=100, final_k=3,
               keyword_boost=0.15, filter_boost=0.25, scenic_boost=0.4, randomize=False):
        if not self.loaded:
            return []

        if filters is None:
            filters = {}

        expanded_query = expand_query_with_aliases(query_text)

        q_emb = encoder.encode([expanded_query]).astype('float32')
        try:
            D, I = self.index.search(q_emb, top_k)
        except Exception as e:
            print(f"FAISS search error: {e}")
            return []

        if I.size == 0 or I[0].size == 0:
            return []

        valid_idx = [int(i) for i in I[0] if 0 <= i < len(self.metadata)]
        candidate_df = self.metadata.iloc[valid_idx].copy().reset_index(drop=True)
        if candidate_df.shape[0] == 0:
            return []

        q_tokens = [t for t in re.split(r'\W+', expanded_query.lower()) if t]

        if self.url_col:
            keep_mask = []
            for _, row in candidate_df.iterrows():
                if self._row_has_url(row):
                    keep_mask.append(True)
                    continue
                name_ch = str(row.get('trail_name_ch', '')).lower()
                name_en = str(row.get('trail_name_en', '')).lower()
                region_ch = str(row.get('region_ch', '')).lower()
                region_en = str(row.get('region_en', '')).lower()

                name_match = any(tok in name_ch or tok in name_en for tok in q_tokens) if q_tokens else False
                region_match = any(tok in region_ch or tok in region_en for tok in q_tokens) if q_tokens else False

                filter_region_match = False
                if filters.get('region'):
                    r = filters['region'].lower()
                    if r in region_ch or r in region_en:
                        filter_region_match = True

                if name_match or region_match or filter_region_match:
                    keep_mask.append(True)
                else:
                    keep_mask.append(False)
            candidate_df = candidate_df[pd.Series(keep_mask)].reset_index(drop=True)

        if candidate_df.shape[0] == 0:
            return []

        if filters.get('district'):
            district_name = filters['district']
            district_keywords = DISTRICT_KEYWORDS.get(district_name, [district_name])
            print(f"執行地區強過濾：{district_name} (關鍵字: {district_keywords})")

            district_mask = []
            for _, row in candidate_df.iterrows():
                transport = str(row.get('start_transport_ch', '')).lower()
                name = str(row.get('trail_name_ch', '')).lower()
                intro = str(row.get('introduction_ch', '')).lower()

                match = any(kw in transport or kw in name or kw in intro for kw in district_keywords)
                district_mask.append(match)

            candidate_df = candidate_df[pd.Series(district_mask)].reset_index(drop=True)
            print(f"地區過濾後剩餘: {len(candidate_df)} 條路線")

            if candidate_df.shape[0] == 0:
                print("警告：地區過濾後無結果")
                return []

        try:
            cand_texts = candidate_df['combined_text'].fillna('').tolist()
            cand_embs = encoder.encode(cand_texts).astype('float32')
            sims = np.dot(self._normalize(cand_embs), self._normalize(q_emb)[0]).flatten()
        except Exception as e:
            print(f"Failed to recompute embeddings: {e}")
            sims = np.zeros(candidate_df.shape[0], dtype=float)

        text_boosts = np.zeros(candidate_df.shape[0], dtype=float)
        if q_tokens:
            for i, txt in enumerate(candidate_df['combined_text'].fillna('').tolist()):
                hits = sum(1 for tk in q_tokens if tk and tk in txt)
                if hits > 0:
                    text_boosts[i] = keyword_boost * (hits / max(1, len(q_tokens)))

        scenic_flags = np.zeros(candidate_df.shape[0], dtype=float)
        if filters.get('scenic'):
            for i in range(len(candidate_df)):
                intro_ch = str(candidate_df.iloc[i].get('introduction_ch', '')).lower()
                intro_en = str(candidate_df.iloc[i].get('introduction_en', '')).lower()
                hits = sum(1 for sk in SCENIC_KEYWORDS if sk in intro_ch or sk in intro_en)
                if hits > 0:
                    scenic_flags[i] = scenic_boost * min(1.0, hits / 3)

        filter_boosts = np.zeros(candidate_df.shape[0], dtype=float)
        if filters.get('difficulty'):
            diffs = filters['difficulty'] if isinstance(filters['difficulty'], list) else [filters['difficulty']]
            for i, v in enumerate(candidate_df['difficult_ch'].fillna('').tolist()):
                for d in diffs:
                    if d and d in v:
                        filter_boosts[i] += filter_boost
        if filters.get('region'):
            r = filters['region']
            for i in range(len(candidate_df)):
                v_ch = str(candidate_df.iloc[i].get('region_ch', '')).lower()
                v_en = str(candidate_df.iloc[i].get('region_en', '')).lower()
                if r and (r.lower() in v_ch or r.lower() in v_en):
                    filter_boosts[i] += filter_boost

        combined_score = sims + text_boosts + scenic_flags + filter_boosts

        if randomize:
            print("啟用隨機推薦模式...")
            random_noise = np.random.uniform(-0.15, 0.15, size=len(combined_score))
            combined_score = combined_score + random_noise

        candidate_df = candidate_df.assign(_score=combined_score)
        candidate_df = candidate_df.sort_values('_score', ascending=False).drop_duplicates(subset=['trail_id'])

        if randomize and len(candidate_df) >= final_k * 3:
            top_pool = candidate_df.head(min(20, len(candidate_df)))
            final_results = top_pool.sample(n=min(final_k, len(top_pool)))
        else:
            final_results = candidate_df.head(final_k)

        return final_results['trail_id'].astype(str).tolist()

vector_db = VectorDBClient()

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Postgres connect failed: {e}")
        return None

def extract_query_info(user_msg):
    msg = (user_msg or "").lower()
    filters = {}

    if any(w in msg for w in ['初學','初學者','新手','簡單','容易','入門','beginner','easy','simple']):
        filters['difficulty'] = '易行'
    elif any(w in msg for w in ['中級','中等','一般','moderate','intermediate']):
        filters['difficulty'] = '普通'
    elif any(w in msg for w in ['困難','挑戰','高難','高難度','艱難','hard','difficult','challenging']):
        filters['difficulty'] = ['難行','非常難行','費力']

    for district, keywords in DISTRICT_KEYWORDS.items():
        if any(kw in msg for kw in keywords):
            filters['district'] = district
            print(f"偵測到地區: {district}")
            break

    if not filters.get('district'):
        if any(w in msg for w in ['港島','香港島','hong kong island']):
            filters['region'] = '香港島'
        elif any(w in msg for w in ['九龍','kowloon']):
            filters['region'] = '九龍'
        elif any(w in msg for w in ['新界','new territories']):
            filters['region'] = '新界'
        elif any(w in msg for w in ['大嶼山','離島','lantau','outlying']):
            filters['region'] = '大嶼山'

    if any(w in msg for w in ['風景','景色','美景','海景','山景','觀景','觀海','日落','view','scenic','靚景','優美','壯觀','beautiful']):
        filters['scenic'] = True

    return user_msg, filters

def sql_keyword_search(conn, user_msg, filters=None, limit=5):
    if filters is None:
        filters = {}

    expanded_query = expand_query_with_aliases(user_msg)
    tokens = [t for t in re.split(r'\W+', expanded_query) if t][:10]

    if not tokens and not filters:
        return []

    fields = ['trail_name_ch', 'trail_name_en', 'introduction_ch', 'introduction_en',
              'start_transport_ch', 'start_transport_en', 'region_ch', 'region_en', 'difficult_ch']
    where_clauses = []
    params = []

    for tk in tokens:
        likep = f"%{tk}%"
        params.extend([likep] * len(fields))
        clause = sql.SQL("(") + sql.SQL(" OR ").join(
            sql.SQL("{} ILIKE %s").format(sql.Identifier(fld)) for fld in fields
        ) + sql.SQL(")")
        where_clauses.append(clause)

    if filters.get('difficulty'):
        d = filters['difficulty']
        if isinstance(d, list):
            params.extend([f"%{x}%" for x in d])
            sub = sql.SQL("(") + sql.SQL(" OR ").join(
                sql.SQL("{} ILIKE %s").format(sql.Identifier('difficult_ch')) for _ in d
            ) + sql.SQL(")")
            where_clauses.append(sub)
        else:
            where_clauses.append(sql.SQL("{} ILIKE %s").format(sql.Identifier('difficult_ch')))
            params.append(f"%{d}%")

    if filters.get('region'):
        where_clauses.append(sql.SQL("({} ILIKE %s OR {} ILIKE %s)").format(
            sql.Identifier('region_ch'), sql.Identifier('region_en')))
        params.extend([f"%{filters['region']}%", f"%{filters['region']}%"])

    if filters.get('district'):
        district_name = filters['district']
        district_keywords = DISTRICT_KEYWORDS.get(district_name, [district_name])
        district_or = []
        for dk in district_keywords:
            district_or.append(sql.SQL("({} ILIKE %s OR {} ILIKE %s OR {} ILIKE %s)").format(
                sql.Identifier('start_transport_ch'),
                sql.Identifier('trail_name_ch'),
                sql.Identifier('introduction_ch')))
            params.extend([f"%{dk}%", f"%{dk}%", f"%{dk}%"])
        district_clause = sql.SQL("(") + sql.SQL(" OR ").join(district_or) + sql.SQL(")")
        where_clauses.append(district_clause)

    if filters.get('scenic'):
        scenic_patterns = ['風景', '景色', '美景', '海景', '山景', '觀景', '靚景', '優美', '壯觀',
                           'scenic', 'view', 'panorama', 'beautiful']
        scenic_or = []
        for sp in scenic_patterns:
            scenic_or.append(sql.SQL("({} ILIKE %s OR {} ILIKE %s)").format(
                sql.Identifier('introduction_ch'), sql.Identifier('introduction_en')))
            params.extend([f"%{sp}%", f"%{sp}%"])
        scenic_clause = sql.SQL("(") + sql.SQL(" OR ").join(scenic_or) + sql.SQL(")")
        where_clauses.append(scenic_clause)

    where_sql = sql.SQL(" AND ").join(where_clauses) if where_clauses else sql.SQL("TRUE")
    query = sql.SQL("SELECT * FROM {} WHERE {} LIMIT %s").format(sql.Identifier(TABLE_NAME), where_sql)
    params.append(limit)

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, tuple(params))
            rows = cur.fetchall()
    except Exception as e:
        print(f"SQL fallback error: {e}")
        return []

    return rows

def format_trail_for_frontend(row, lang='zh'):
    try:
        length_m = row.get('length_m')
        length_str = f"{round(float(length_m) / 1000, 1)} km" if length_m else "Unknown"
        duration = row.get('duration_hours')
        duration_str = f"{float(duration):.1f} hours" if (duration and str(duration).strip() != '') else "Unknown"

        geojson = None

        if row.get('geojson') and isinstance(row['geojson'], dict):
            geojson = row['geojson']
            print(f"✓ 使用資料庫 GeoJSON: {row.get('trail_name_ch')} (座標數: {len(geojson.get('coordinates', []))})")
        elif row.get('geojson_str'):
            try:
                geojson = json.loads(row['geojson_str'])
                print(f"✓ 解析 geojson_str: {row.get('trail_name_ch')}")
            except:
                pass
        elif row.get('geom_wkt_text'):
            geojson = wkt_to_geojson(row['geom_wkt_text'])
            if geojson:
                print(f"✓ 從 WKT Text 轉換: {row.get('trail_name_ch')}")
        else:
            wkt_raw = row.get('geom_wkt_wgs84', '')
            geojson = wkt_to_geojson(wkt_raw)
            if geojson:
                print(f"✓ 從原始 WKT 轉換: {row.get('trail_name_ch')}")

        wkt = row.get('geom_wkt_text') or row.get('geom_wkt_wgs84', '')

        if lang == 'en':
            name = row.get('trail_name_en') or row.get('trail_name_ch', 'Unknown Trail')
            difficulty = row.get('Difficult_En') or row.get('difficult_ch', 'Unknown')
            start_transport = row.get('start_transport_en') or row.get('start_transport_ch', 'Unknown')
            intro = row.get('introduction_en') or row.get('introduction_ch', '')

            start_point = str(start_transport).split(',')[0].split('(')[0].strip() if start_transport else "Unknown"

            if intro and str(intro).strip() and str(intro).lower() != 'none':
                features_text = str(intro)
            else:
                features_text = "(No detailed description available)"

            return {
                "id": row.get('trail_id'),
                "name": name,
                "difficulty": difficulty,
                "startPoint": start_point,
                "route": f"{start_point} → {name}",
                "length": f"{length_str} / ~{duration_str}",
                "transport": f"Outbound: {str(start_transport)}",
                "features": features_text,
                "geom_wkt": wkt,
                "geojson": geojson,
                "starting_image_path": row.get('starting_image_path') or '',
                "ending_image_path": row.get('ending_image_path') or '',
            }

        else:
            name = row.get('trail_name_ch', '未知路線')
            difficulty = row.get('difficult_ch', '未知')
            start_transport = row.get('start_transport_ch', '未知')
            intro = row.get('introduction_ch', '')

            start_point = str(start_transport).split('，')[0].split('(')[0].strip() if start_transport else "未知"

            if intro and str(intro).strip() and str(intro).lower() != 'none':
                features_text = str(intro)
            else:
                features_text = "（資料庫暫無詳細介紹）"

            return {
                "id": row.get('trail_id'),
                "name": name,
                "difficulty": difficulty,
                "startPoint": start_point,
                "route": f"{start_point} → {name}",
                "length": f"{round(float(length_m) / 1000, 1) if length_m else 0} 公里 / 約{duration_str if duration else '未知'}",
                "transport": f"去程：{str(start_transport)}",
                "features": features_text,
                "geom_wkt": wkt,
                "geojson": geojson,
                "starting_image_path": row.get('starting_image_path') or '',
                "ending_image_path": row.get('ending_image_path') or '',
            }

    except Exception as e:
        print(f"format error: {e}")
        return {}

@app.route('/api/recommend', methods=['POST'])
def recommend():
    start_time = datetime.now()
    session_id = str(uuid.uuid4())
    
    try:
        data = request.json or {}
        user_msg = (data.get('message') or '').strip()
        print(f"[{session_id}] 收到查詢: {user_msg}")

        lang = detect_language(user_msg)
        print(f"[{session_id}] Detected language: {lang}")
        
        # ========== 意圖識別，判斷是否與行山相關 ==========
        is_relevant, relevance_reason = is_hiking_related(user_msg)
        print(f"[{session_id}] Relevance check: {is_relevant} - {relevance_reason}")
        
        if not is_relevant:
            # 生成拒絕回應
            rejection_response = generate_rejection_response(lang, relevance_reason)
            
            response = {
                "ai_content": rejection_response,
                "trails": [],
                "location_extracted": "",
                "rejected": True,
                "reason": relevance_reason
            }
            
            # 不記錄被拒絕的查詢到 evaluation log
            print(f"[{session_id}] 查詢被拒絕，不記錄到 evaluation log")
            
            return jsonify({
                "choices": [{"message": {"content": rejection_response}}],
                "trails": [],
                "location_extracted": "",
                "session_id": session_id,
                "rejected": True
            })
        
        # ==== 地點抽取：AI-only（regex 只做 debug） ====
        # 1) 先看 rule-based 的結果，方便你在 console 裡比較
        regex_location_str = extract_location_phrases(user_msg)
        print(f"[DEBUG] Regex 片語: {regex_location_str if regex_location_str else '（無）'}")

        # 2) 真正使用 DeepSeek 的抽取結果
        ai_locations = ai_extract_locations(user_msg)
        merged_locations = [
            x.strip() for x in ai_locations
            if isinstance(x, str) and x.strip()
        ]
        extracted_location = '、'.join(merged_locations)
        print(f"[{session_id}] 提取到的地點片語 (AI-only): {extracted_location if extracted_location else '（無）'}")

        if (extracted_location):
            geocode_result= geocode.geocode_address(extracted_location,GCP_KEY)
            extracted_coord=(geocode_result['location']['lat'],geocode_result['location']['lng'])
            
            try:
                conn=get_db_connection()
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("SELECT trail_id, geom_wkt_wgs84 FROM hiking_trails")
                    extracted_rows = cur.fetchall()
                    location_distance={}
                    for row in extracted_rows:
                        current_location=row['trail_id']
                        current_coordinate_first,current_coordinate_last=geocode.extract_coordinate(row['geom_wkt_wgs84'],current_location)
                        current_distance_first=geocode.geocode_distance(extracted_coord,current_coordinate_first)
                        current_distance_last=geocode.geocode_distance(extracted_coord,current_coordinate_last)
                        if (current_distance_first<current_distance_last):
                            location_distance[current_location]=current_distance_first
                        else:
                            location_distance[current_location]=current_distance_last 
                    lowest_3_distance = sorted(location_distance.items(), key=lambda x: x[1])[:3]
                    for id, distance in lowest_3_distance:
                        print(f"  [Shortest_Distance] • {id} : {distance} m")
            except Exception as e:
                    print(f"SQL error (可能資料庫沒有 PostGIS 或欄位格式不符): {e}")
        else:
            print(f" [Geocode] • No Location Provided, Skipped.")


        # ==== 以下維持原本你的查詢邏輯 ====
        query_text, filters = extract_query_info(user_msg)
        print(f"[{session_id}] Detected filters: {filters}")

        # 只有 user 明確要求「最近」才不隨機
        nearest_requested = any(w in user_msg for w in ['最近', '最短', '最近路線', '離我最近', 'nearest', 'closest'])
        randomize_mode = not nearest_requested

        trail_ids = vector_db.search(query_text, filters=filters, top_k=100, final_k=3, randomize=randomize_mode)
        print(f"[{session_id}] Vector DB 回傳 IDs: {trail_ids}")

        trails_data = []
        conn = get_db_connection()

        if (not trail_ids) and conn:
            print("向量搜尋無結果，使用 SQL fallback...")
            fallback_rows = sql_keyword_search(conn, user_msg, filters=filters, limit=10)
            print(f"SQL fallback found: {len(fallback_rows)} rows")
            if fallback_rows:
                if randomize_mode and len(fallback_rows) > 3:
                    import random
                    fallback_rows = random.sample(fallback_rows, 3)
                trail_ids = [str(r['trail_id']) for r in fallback_rows][:3]
                trails_data = fallback_rows[:3]

        if conn and trail_ids and not trails_data:
            try:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    query = sql.SQL(
                        """SELECT *,
                        ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                        ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str
                        FROM {} WHERE trail_id = ANY(%s)"""
                    ).format(sql.Identifier(TABLE_NAME))
                    cur.execute(query, (trail_ids,))
                    rows = cur.fetchall()

                    for row in rows:
                        if row.get('geojson_str'):
                            try:
                                row['geojson'] = json.loads(row['geojson_str'])
                            except:
                                row['geojson'] = None

                    rows_map = {str(row['trail_id']): row for row in rows}
                    for tid in trail_ids:
                        if tid in rows_map:
                            trails_data.append(rows_map[tid])

            except Exception as e:
                print(f"SQL error (可能資料庫沒有 PostGIS 或欄位格式不符): {e}")
                try:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur2:
                        query = sql.SQL("SELECT * FROM {} WHERE trail_id = ANY(%s)").format(sql.Identifier(TABLE_NAME))
                        cur2.execute(query, (trail_ids,))
                        rows = cur2.fetchall()
                        rows_map = {str(row['trail_id']): row for row in rows}
                        for tid in trail_ids:
                            if tid in rows_map:
                                trails_data.append(rows_map[tid])
                except Exception as e2:
                    print(f"回退查詢也失敗: {e2}")
            finally:
                conn.close()
        elif conn:
            conn.close()

        print(f"[{session_id}] Fetched DB rows: {len(trails_data)}")
        formatted_trails = [format_trail_for_frontend(t, lang=lang) for t in trails_data]

        if not formatted_trails:
            district_msg = ''
            if filters.get('district'):
                district_msg = f"（已搜尋「{filters.get('district')}」地區）"

            no_result_msg = {
                'en': "Sorry, no relevant trails found. Please try more specific criteria.",
                'zh': f"抱歉，找不到相關路線。{district_msg}請嘗試更具體的條件。"
            }

            response = {
                "ai_content": no_result_msg.get(lang, no_result_msg['zh']),
                "trails": [],
                "location_extracted": extracted_location
            }
            
            # Log the query for evaluation (only if it's a valid query with no results)
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            log_query_evaluation(
                user_msg=user_msg,
                response=response,
                trails=[],
                location_extracted=extracted_location,
                filters=filters,
                vector_ids=trail_ids,
                execution_time_ms=execution_time,
                error=None,
                session_id=session_id
            )
            
            return jsonify({
                "choices": [{"message": {"content": no_result_msg.get(lang, no_result_msg['zh'])}}],
                "trails": [],
                "location_extracted": extracted_location,
                "session_id": session_id
            })

        # ===== 原本的 RAG prompt & DeepSeek 回覆 =====
        context_str = ""
        for i, t in enumerate(formatted_trails, 1):
            if lang == 'en':
                context_str += (
                    f"Trail {i}: {t['name']}\n"
                    f"- Difficulty: {t['difficulty']}\n"
                    f"- Length: {t['length']}\n"
                    f"- Transport: {t['transport']}\n"
                    f"- Features: {t['features']}\n"
                    "----------------\n"
                )
            else:
                context_str += (
                    f"路線{i}: {t['name']}\n"
                    f"- 難度: {t['difficulty']}\n"
                    f"- 長度: {t['length']}\n"
                    f"- 交通: {t['transport']}\n"
                    f"- 特色: {t['features']}\n"
                    "----------------\n"
                )

        if lang == 'en':
            rag_prompt = (
                "You are a professional Hong Kong hiking trail recommender. "
                "Recommend trails based on【Real Data】below. Rules: Cite specific details. "
                "If features missing, infer from trail name/region. Use friendly English."
            )
            user_prompt = f"User question: {user_msg}\n\n【Real Data】:\n{context_str}"
        else:
            rag_prompt = (
                "你是專業的香港行山路線推薦員。請根據【真實數據】推薦路線。"
                "規則：必須引用具體資訊。如特色欄位空白，請根據路線名稱和地區推測。用親切繁體中文回答。"
            )
            user_prompt = f"用戶問題：{user_msg}\n\n【真實數據】:\n{context_str}"

        ai_content = ""
        try:
            ai_resp = requests.post(
                'https://api.deepseek.com/chat/completions',
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {API_KEY}'
                },
                json={
                    'model': 'deepseek-chat',
                    'messages': [
                        {'role': 'system', 'content': rag_prompt},
                        {'role': 'user', 'content': user_prompt}
                    ],
                    'temperature': 0.7
                },
                timeout=60
            )
            if ai_resp.status_code == 200:
                ai_content = ai_resp.json().get('choices', [{}])[0].get('message', {}).get('content', '')
        except Exception as e:
            print(f"DeepSeek (RAG) error: {e}")
            ai_content = "AI service temporarily unavailable." if lang == 'en' else "AI 服務暫時不可用。"

        response = {
            "ai_content": ai_content,
            "trails": formatted_trails,
            "location_extracted": extracted_location
        }
        
        # Log the query for evaluation (only valid queries)
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        log_query_evaluation(
            user_msg=user_msg,
            response=response,
            trails=formatted_trails,
            location_extracted=extracted_location,
            filters=filters,
            vector_ids=trail_ids,
            execution_time_ms=execution_time,
            error=None,
            session_id=session_id
        )
        
        return jsonify({
            "choices": [{"message": {"content": ai_content}}],
            "trails": formatted_trails,
            "location_extracted": extracted_location,
            "session_id": session_id
        })

    except Exception as e:
        print(f"recommend error: {e}")
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Only log errors for valid queries (not rejected ones)
        # Check if this was a rejected query by looking at the response
        if 'is_relevant' in locals() and not is_relevant:
            print(f"[{session_id}] 錯誤發生在被拒絕的查詢，不記錄")
        else:
            log_query_evaluation(
                user_msg=data.get('message', '') if 'data' in locals() else '',
                response={"ai_content": str(e)},
                trails=[],
                location_extracted="",
                filters={},
                vector_ids=[],
                execution_time_ms=execution_time,
                error=e,
                session_id=session_id
            )
        
        return jsonify({"error": str(e), "session_id": session_id}), 500


@app.route('/api/route/<routeId>', methods=['GET'])
def get_route_details(routeId):
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500

    lang = request.args.get('lang', 'zh')

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            try:
                query = sql.SQL(
                    """SELECT *,
                    ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                    ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str
                    FROM {} WHERE trail_id = %s"""
                ).format(sql.Identifier(TABLE_NAME))
                cur.execute(query, (routeId,))
                row = cur.fetchone()

                if row and row.get('geojson_str'):
                    try:
                        row['geojson'] = json.loads(row['geojson_str'])
                    except:
                        pass

            except:
                query = sql.SQL("SELECT * FROM {} WHERE trail_id = %s").format(sql.Identifier(TABLE_NAME))
                cur.execute(query, (routeId,))
                row = cur.fetchone()

            if row:
                return jsonify(format_trail_for_frontend(row, lang=lang))
            return jsonify({"error": "Route not found"}), 404

    except Exception as e:
        print(f"get_route_details error: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

@app.route('/api/evaluation/stats', methods=['GET'])
def get_evaluation_stats_endpoint():
    """Get evaluation statistics from logs (only valid queries)"""
    if not os.path.exists(EVAL_LOG_FILE):
        return jsonify({"error": "No evaluation logs found", "total_queries": 0})
    
    stats = {
        "total_queries": 0,
        "queries_by_language": {},
        "queries_by_filter": {},
        "avg_trails_returned": 0,
        "avg_execution_time": 0,
        "error_rate": 0
    }
    
    total_trails = 0
    total_time = 0
    errors = 0
    
    try:
        with open(EVAL_LOG_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    entry = json.loads(line)
                    stats["total_queries"] += 1
                    
                    # Language stats
                    lang = entry["query"]["language"]
                    stats["queries_by_language"][lang] = stats["queries_by_language"].get(lang, 0) + 1
                    
                    # Filter stats
                    filters = entry["query"]["filters"]
                    filter_key = str(filters) if filters else "no_filters"
                    stats["queries_by_filter"][filter_key] = stats["queries_by_filter"].get(filter_key, 0) + 1
                    
                    # Metrics
                    total_trails += entry["metrics"]["trails_returned"]
                    total_time += entry["metrics"]["execution_time_ms"]
                    if entry["metrics"]["has_error"]:
                        errors += 1
        
        if stats["total_queries"] > 0:
            stats["avg_trails_returned"] = total_trails / stats["total_queries"]
            stats["avg_execution_time"] = total_time / stats["total_queries"]
            stats["error_rate"] = errors / stats["total_queries"]
    
    except Exception as e:
        print(f"Error reading evaluation stats: {e}")
        stats["error"] = str(e)
    
    return jsonify(stats)

if __name__ == '__main__':
    print("AI Hybrid Search API Server running on port 5000")
    print(f"Evaluation logs will be saved to: {EVAL_LOG_FILE}")
    print("Note: Only valid hiking-related queries will be logged. Rejected queries are not recorded.")
    app.run(host='127.0.0.1', port=5000, debug=True)