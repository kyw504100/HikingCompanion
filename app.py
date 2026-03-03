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

# Remove conflicting SSL env vars
keys_to_remove = ['REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE', 'SSL_CERT_FILE']
for key in keys_to_remove:
    if key in os.environ:
        del os.environ[key]

app = Flask(__name__)
CORS(app)

# ========== CONFIG ==========
DB_CONFIG = {
    'dbname': 'trails',
    'user': 'postgres',
    'password': '1234',
    'host': 'localhost',
    'port': '5432'
}
TABLE_NAME = 'hiking_trails'
INDEX_PATH = 'faiss_db/index.faiss'
METADATA_PATH = 'faiss_db/metadata.pkl'
API_KEY = 'sk-53eb9b352ef94e70aefaf6cddc66efd8'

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
    '龍脊': ['龍脊', '龍脊徑', 'Dragon\'s Back', 'Dragons Back'],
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
    """
    Convert WKT LINESTRING to GeoJSON format
    Supports multiple formats:
    1. Standard WKT: "LINESTRING(114.177 22.260, 114.178 22.261)"
    2. With prefix: "LINESTRING (114.177 22.260, 114.178 22.261)"
    """
    if not wkt_string or str(wkt_string).strip() == '':
        return None
    
    wkt_str = str(wkt_string).strip()
    
    try:
        # Remove "LINESTRING(" or "LINESTRING (" and trailing ")"
        if wkt_str.upper().startswith('LINESTRING'):
            wkt_clean = wkt_str.replace('LINESTRING(', '').replace('LINESTRING (', '').replace(')', '').strip()
            
            # Split by comma
            points = wkt_clean.split(',')
            coordinates = []
            
            for point in points:
                coords = point.strip().split()
                if len(coords) >= 2:
                    try:
                        lon = float(coords[0])
                        lat = float(coords[1])
                        # Basic validation for Hong Kong coordinates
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
                print(f"Loading FAISS index and metadata...")
                self.index = faiss.read_index(index_path)
                with open(metadata_path, 'rb') as f:
                    self.metadata = pickle.load(f)

                if not isinstance(self.metadata, pd.DataFrame):
                    self.metadata = pd.DataFrame(self.metadata)

                def get_col(name):
                    return self.metadata[name].fillna('').astype(str) if name in self.metadata.columns else pd.Series([''] * len(self.metadata))

                combined = (
                    get_col('Trail_name_Ch') + ' ' +
                    get_col('Trail_name_En') + ' ' +
                    get_col('introduction_Ch') + ' ' +
                    get_col('introduction_En') + ' ' +
                    get_col('start_transport_Ch') + ' ' +
                    get_col('start_transport_En') + ' ' +
                    get_col('Region_Ch') + ' ' +
                    get_col('Region_En') + ' ' +
                    get_col('Difficult_Ch') + ' '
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
                print(f"Index/metadata not found.")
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
        """Enhanced search with district filtering"""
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

        valid_idx = [int(i) for i in I[0] if i >= 0 and i < len(self.metadata)]
        candidate_df = self.metadata.iloc[valid_idx].copy().reset_index(drop=True)
        if candidate_df.shape[0] == 0:
            return []

        q_tokens = [t for t in re.split(r'\W+', expanded_query.lower()) if t]

        # URL filtering
        if self.url_col:
            keep_mask = []
            for _, row in candidate_df.iterrows():
                if self._row_has_url(row):
                    keep_mask.append(True)
                    continue
                name_ch = str(row.get('Trail_name_Ch', '')).lower()
                name_en = str(row.get('Trail_name_En', '')).lower()
                region_ch = str(row.get('Region_Ch', '')).lower()
                region_en = str(row.get('Region_En', '')).lower()
                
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

        # District-based strong filtering
        if filters.get('district'):
            district_name = filters['district']
            district_keywords = DISTRICT_KEYWORDS.get(district_name, [district_name])
            print(f"執行地區強過濾：{district_name} (關鍵字: {district_keywords})")
            
            district_mask = []
            for _, row in candidate_df.iterrows():
                transport = str(row.get('start_transport_Ch', '')).lower()
                name = str(row.get('Trail_name_Ch', '')).lower()
                intro = str(row.get('introduction_Ch', '')).lower()
                
                match = any(kw in transport or kw in name or kw in intro for kw in district_keywords)
                district_mask.append(match)
            
            candidate_df = candidate_df[pd.Series(district_mask)].reset_index(drop=True)
            print(f"地區過濾後剩餘: {len(candidate_df)} 條路線")
            
            if candidate_df.shape[0] == 0:
                print("警告：地區過濾後無結果")
                return []

        # Recompute similarity
        try:
            cand_texts = candidate_df['combined_text'].fillna('').tolist()
            cand_embs = encoder.encode(cand_texts).astype('float32')
            sims = np.dot(self._normalize(cand_embs), self._normalize(q_emb)[0]).flatten()
        except Exception as e:
            print(f"Failed to recompute embeddings: {e}")
            sims = np.zeros(candidate_df.shape[0], dtype=float)

        # Keyword boost
        text_boosts = np.zeros(candidate_df.shape[0], dtype=float)
        if q_tokens:
            for i, txt in enumerate(candidate_df['combined_text'].fillna('').tolist()):
                hits = sum(1 for tk in q_tokens if tk and tk in txt)
                if hits > 0:
                    text_boosts[i] = keyword_boost * (hits / max(1, len(q_tokens)))

        # Scenic boost
        scenic_flags = np.zeros(candidate_df.shape[0], dtype=float)
        if filters.get('scenic'):
            for i in range(len(candidate_df)):
                intro_ch = str(candidate_df.iloc[i].get('introduction_Ch', '')).lower()
                intro_en = str(candidate_df.iloc[i].get('introduction_En', '')).lower()
                hits = sum(1 for sk in SCENIC_KEYWORDS if sk in intro_ch or sk in intro_en)
                if hits > 0:
                    scenic_flags[i] = scenic_boost * min(1.0, hits / 3)

        # Filter boost
        filter_boosts = np.zeros(candidate_df.shape[0], dtype=float)
        if filters.get('difficulty'):
            diffs = filters['difficulty'] if isinstance(filters['difficulty'], list) else [filters['difficulty']]
            for i, v in enumerate(candidate_df['Difficult_Ch'].fillna('').tolist()):
                for d in diffs:
                    if d and d in v:
                        filter_boosts[i] += filter_boost
        if filters.get('region'):
            r = filters['region']
            for i in range(len(candidate_df)):
                v_ch = str(candidate_df.iloc[i].get('Region_Ch', '')).lower()
                v_en = str(candidate_df.iloc[i].get('Region_En', '')).lower()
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
    """Enhanced with district detection"""
    msg = (user_msg or "").lower()
    filters = {}

    # Difficulty
    if any(w in msg for w in ['初學','初學者','新手','簡單','容易','入門','beginner','easy','simple']):
        filters['difficulty'] = '易行'
    elif any(w in msg for w in ['中級','中等','一般','moderate','intermediate']):
        filters['difficulty'] = '普通'
    elif any(w in msg for w in ['困難','挑戰','高難','高難度','艱難','hard','difficult','challenging']):
        filters['difficulty'] = ['難行','非常難行','費力']

    # District detection (優先於大區)
    for district, keywords in DISTRICT_KEYWORDS.items():
        if any(kw in msg for kw in keywords):
            filters['district'] = district
            print(f"偵測到地區: {district}")
            break

    # Region (如果沒有檢測到具體地區，才用大區)
    if not filters.get('district'):
        if any(w in msg for w in ['港島','香港島','hong kong island']):
            filters['region'] = '香港島'
        elif any(w in msg for w in ['九龍','kowloon']):
            filters['region'] = '九龍'
        elif any(w in msg for w in ['新界','new territories']):
            filters['region'] = '新界'
        elif any(w in msg for w in ['大嶼山','離島','lantau','outlying']):
            filters['region'] = '大嶼山'

    # Scenic intent
    if any(w in msg for w in ['風景','景色','美景','海景','山景','觀景','觀海','日落','view','scenic','靚景','優美','壯觀','beautiful']):
        filters['scenic'] = True

    return user_msg, filters

def sql_keyword_search(conn, user_msg, filters=None, limit=5):
    """Enhanced SQL fallback with district filtering"""
    if filters is None:
        filters = {}

    expanded_query = expand_query_with_aliases(user_msg)
    tokens = [t for t in re.split(r'\W+', expanded_query) if t][:10]
    
    if not tokens and not filters:
        return []

    fields = ['Trail_name_Ch', 'Trail_name_En', 'introduction_Ch', 'introduction_En', 
              'start_transport_Ch', 'start_transport_En', 'Region_Ch', 'Region_En', 'Difficult_Ch']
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
                sql.SQL("{} ILIKE %s").format(sql.Identifier('Difficult_Ch')) for _ in d
            ) + sql.SQL(")")
            where_clauses.append(sub)
        else:
            where_clauses.append(sql.SQL("{} ILIKE %s").format(sql.Identifier('Difficult_Ch')))
            params.append(f"%{d}%")

    if filters.get('region'):
        where_clauses.append(sql.SQL("({} ILIKE %s OR {} ILIKE %s)").format(
            sql.Identifier('Region_Ch'), sql.Identifier('Region_En')))
        params.extend([f"%{filters['region']}%", f"%{filters['region']}%"])

    # District filtering in SQL
    if filters.get('district'):
        district_name = filters['district']
        district_keywords = DISTRICT_KEYWORDS.get(district_name, [district_name])
        district_or = []
        for dk in district_keywords:
            district_or.append(sql.SQL("({} ILIKE %s OR {} ILIKE %s OR {} ILIKE %s)").format(
                sql.Identifier('start_transport_Ch'), sql.Identifier('Trail_name_Ch'), sql.Identifier('introduction_Ch')))
            params.extend([f"%{dk}%", f"%{dk}%", f"%{dk}%"])
        district_clause = sql.SQL("(") + sql.SQL(" OR ").join(district_or) + sql.SQL(")")
        where_clauses.append(district_clause)

    if filters.get('scenic'):
        scenic_patterns = ['風景', '景色', '美景', '海景', '山景', '觀景', '靚景', '優美', '壯觀', 
                          'scenic', 'view', 'panorama', 'beautiful']
        scenic_or = []
        for sp in scenic_patterns:
            scenic_or.append(sql.SQL("({} ILIKE %s OR {} ILIKE %s)").format(
                sql.Identifier('introduction_Ch'), sql.Identifier('introduction_En')))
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
    """Format trail with proper coordinate conversion"""
    try:
        length_m = row.get('length_m')
        length_str = f"{round(float(length_m) / 1000, 1)} km" if length_m else "Unknown"
        duration = row.get('duration_hours')
        duration_str = f"{float(duration):.1f} hours" if (duration and str(duration).strip() != '') else "Unknown"
        
        # === 優先使用資料庫已轉換的 GeoJSON ===
        geojson = None
        
        # 方法 1：如果資料庫查詢已經包含 geojson (從 ST_AsGeoJSON)
        if row.get('geojson') and isinstance(row['geojson'], dict):
            geojson = row['geojson']
            print(f"✓ 使用資料庫 GeoJSON: {row.get('Trail_name_Ch')} (座標數: {len(geojson.get('coordinates', []))})")
        
        # 方法 2：如果有 geojson_str (JSON 字串)
        elif row.get('geojson_str'):
            try:
                geojson = json.loads(row['geojson_str'])
                print(f"✓ 解析 geojson_str: {row.get('Trail_name_Ch')}")
            except:
                pass
        
        # 方法 3：嘗試從 geom_wkt_text 解析 (如果有 ST_AsText 的結果)
        elif row.get('geom_wkt_text'):
            geojson = wkt_to_geojson(row['geom_wkt_text'])
            if geojson:
                print(f"✓ 從 WKT Text 轉換: {row.get('Trail_name_Ch')}")
        
        # 方法 4：最後才嘗試從原始 geom_wkt_wgs84 解析
        else:
            wkt = row.get('geom_wkt_wgs84', '')
            geojson = wkt_to_geojson(wkt)
            if geojson:
                print(f"✓ 從原始 WKT 轉換: {row.get('Trail_name_Ch')}")
        
        # 保留原始 WKT (供前端參考)
        wkt = row.get('geom_wkt_text') or row.get('geom_wkt_wgs84', '')
        
        if lang == 'en':
            name = row.get('Trail_name_En') or row.get('Trail_name_Ch', 'Unknown Trail')
            difficulty = row.get('Difficult_En') or row.get('Difficult_Ch', 'Unknown')
            start_transport = row.get('start_transport_En') or row.get('start_transport_Ch', 'Unknown')
            intro = row.get('introduction_En') or row.get('introduction_Ch', '')
            
            start_point = str(start_transport).split(',')[0].split('(')[0].strip() if start_transport else "Unknown"
            
            if intro and str(intro).strip() and str(intro).lower() != 'none':
                features_text = str(intro)[:200] + "..."
            else:
                features_text = "(No detailed description available)"
            
            return {
                "id": row.get('trail_id'),
                "name": name,
                "difficulty": difficulty,
                "startPoint": start_point,
                "route": f"{start_point} → {name}",
                "length": f"{length_str} / ~{duration_str}",
                "transport": f"Outbound: {str(start_transport)[:120]}...",
                "features": features_text,
                "geom_wkt": wkt,
                "geojson": geojson
            }
        else:
            name = row.get('Trail_name_Ch', '未知路線')
            difficulty = row.get('Difficult_Ch', '未知')
            start_transport = row.get('start_transport_Ch', '未知')
            intro = row.get('introduction_Ch', '')
            
            start_point = str(start_transport).split('，')[0].split('(')[0].strip() if start_transport else "未知"
            
            if intro and str(intro).strip() and str(intro).lower() != 'none':
                features_text = str(intro)[:200] + "..."
            else:
                features_text = "（資料庫暫無詳細介紹）"
            
            return {
                "id": row.get('trail_id'),
                "name": name,
                "difficulty": difficulty,
                "startPoint": start_point,
                "route": f"{start_point} → {name}",
                "length": f"{round(float(length_m) / 1000, 1) if length_m else 0} 公里 / 約{duration_str if duration else '未知'}",
                "transport": f"去程：{str(start_transport)[:120]}...",
                "features": features_text,
                "geom_wkt": wkt,
                "geojson": geojson
            }
    except Exception as e:
        print(f"format error: {e}")
        return {}

@app.route('/api/recommend', methods=['POST'])
def recommend():
    try:
        data = request.json or {}
        user_msg = (data.get('message') or '').strip()
        print(f"收到查詢: {user_msg}")

        lang = detect_language(user_msg)
        print(f"Detected language: {lang}")

        query_text, filters = extract_query_info(user_msg)
        print(f"Detected filters: {filters}")

        has_specific_filters = filters.get('difficulty') or filters.get('region') or filters.get('district')
        randomize_mode = filters.get('scenic') and not has_specific_filters
        
        if randomize_mode:
            print("使用者只詢問風景但沒有指定地點/難度 -> 啟用隨機推薦")

        trail_ids = vector_db.search(query_text, filters=filters, top_k=100, final_k=3, randomize=randomize_mode)
        print(f"Vector DB 回傳 IDs: {trail_ids}")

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

        # === 關鍵修改：使用 PostGIS ST_AsGeoJSON ===
        if conn and trail_ids and not trails_data:
            try:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # 嘗試使用 PostGIS 函數轉換坐標
                    query = sql.SQL(
                        """SELECT *, 
                           ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                           ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str 
                           FROM {} WHERE trail_id = ANY(%s)"""
                    ).format(sql.Identifier(TABLE_NAME))
                    cur.execute(query, (trail_ids,))
                    rows = cur.fetchall()
                    
                    # 將 geojson_str (JSON string) 轉換成 Python dict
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
                # 回退到普通查詢
                try:
                    query = sql.SQL("SELECT * FROM {} WHERE trail_id = ANY(%s)").format(sql.Identifier(TABLE_NAME))
                    cur.execute(query, (trail_ids,))
                    rows = cur.fetchall()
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

        print(f"Fetched DB rows: {len(trails_data)}")
        formatted_trails = [format_trail_for_frontend(t, lang=lang) for t in trails_data]

        if not formatted_trails:
            district_msg = ''
            if filters.get('district'):
                district_msg = f"（已搜尋「{filters.get('district')}」地區）"
            
            no_result_msg = {
                'en': "Sorry, no relevant trails found. Please try more specific criteria.",
                'zh': f"抱歉，找不到相關路線。{district_msg}請嘗試更具體的條件。"
            }
            return jsonify({
                "choices": [{"message": {"content": no_result_msg.get(lang, no_result_msg['zh'])}}],
                "trails": []
            })

        context_str = ""
        for i, t in enumerate(formatted_trails, 1):
            if lang == 'en':
                context_str += f"Trail {i}: {t['name']}\n- Difficulty: {t['difficulty']}\n- Length: {t['length']}\n- Transport: {t['transport']}\n- Features: {t['features']}\n----------------\n"
            else:
                context_str += f"路線{i}: {t['name']}\n- 難度: {t['difficulty']}\n- 長度: {t['length']}\n- 交通: {t['transport']}\n- 特色: {t['features']}\n----------------\n"

        if lang == 'en':
            rag_prompt = "You are a professional Hong Kong hiking trail recommender. Recommend trails based on【Real Data】below. Rules: Cite specific details. If features missing, infer from trail name/region. Use friendly English."
            user_prompt = f"User question: {user_msg}\n\n【Real Data】:\n{context_str}"
        else:
            rag_prompt = "你是專業的香港行山路線推薦員。請根據【真實數據】推薦路線。規則：必須引用具體資訊。如特色欄位空白，請根據路線名稱和地區推測。用親切繁體中文回答。"
            user_prompt = f"用戶問題：{user_msg}\n\n【真實數據】:\n{context_str}"

        ai_content = ""
        try:
            ai_response = requests.post(
                'https://api.deepseek.com/chat/completions',
                headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
                json={'model': 'deepseek-chat', 'messages': [{'role': 'system', 'content': rag_prompt}, {'role': 'user', 'content': user_prompt}], 'temperature': 0.7},
                timeout=60
            )
            if ai_response.status_code == 200:
                ai_content = ai_response.json().get('choices', [{}])[0].get('message', {}).get('content', '')
        except Exception as e:
            ai_content = "AI service temporarily unavailable." if lang == 'en' else "AI 服務暫時不可用。"

        return jsonify({"choices":[{"message":{"content": ai_content}}], "trails": formatted_trails})

    except Exception as e:
        print(f"recommend error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/route/<routeId>', methods=['GET'])
def get_route_details(routeId):
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    lang = request.args.get('lang', 'zh')
    
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # 嘗試使用 PostGIS 函數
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
                # 回退到普通查詢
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

if __name__ == '__main__':
    print("AI Hybrid Search API Server running on port 5000")
    app.run(host='127.0.0.1', port=5000, debug=True)
