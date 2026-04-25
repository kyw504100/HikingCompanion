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
import random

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
GCP_KEY = "AIzaSyCv9zuzN5rYiuXkJJNPaEQzVkz5OX3AW6I"

# ========== EVALUATION LOGGING CONFIG ==========
EVAL_LOG_DIR = 'evaluation_logs'
if not os.path.exists(EVAL_LOG_DIR):
    os.makedirs(EVAL_LOG_DIR)

EVAL_LOG_FILE = os.path.join(EVAL_LOG_DIR, f'queries_{datetime.now().strftime("%Y%m%d")}.jsonl')

def log_query_evaluation(user_msg, response, trails, location_extracted, filters, 
                          vector_ids, execution_time_ms, error=None, session_id=None, intent=None):
    """Log query and response for evaluation purposes"""
    if response.get("rejected", False):
        print(f"[{session_id}] Skipping logging for rejected query")
        return session_id
    
    if session_id is None:
        session_id = str(uuid.uuid4())
    
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "session_id": session_id,
        "intent": intent,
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

# ========== 意圖分類關鍵詞 ==========

# 路線推薦關鍵詞（觸發卡片模式）
TRAIL_RECOMMENDATION_KEYWORDS = [
    '推薦', '介紹', '路線', '行山徑', '行山路線', '郊遊徑', '家樂徑',
    '新手', '初學者', '入門', '簡單', '輕鬆', '挑戰', '困難', '高難度',
    '風景', '海景', '山景', '日落', '觀景',
    '附近', '最近', '起點', '終點', '交通', '長度', '時長', '難度',
    '好去處','recommend', 'trail', 'hiking', 'route', 'path', 'beginner', 
    'easy', 'challenging', 'difficult', 'scenic', 'view', 'near', 
    'nearby', 'transport', 'length', 'duration', 'difficulty'
]

# 一般行山問題關鍵詞（不觸發卡片）
GENERAL_HIKING_KEYWORDS = [
    '什麼', '什麼是', '歷史', '由來', '背景', '資訊', '資料',
    '天氣', '裝備', '穿著', '鞋', '衣服', '水', '食物', '補給',
    '安全', '注意', '危險', '求救', '緊急', '意外', '受傷',
    '野生動物', '野豬', '猴子', '蛇', '蚊', '昆蟲',
    '時間', '開放', '關閉', '封路', '維修',
    '適合', '季節', '春天', '夏天', '秋天', '冬天', '雨天', '晴天',
    'what', 'how', 'why', 'when', 'where', 'info', 'information',
    'history', 'background', 'weather', 'gear', 'equipment', 'shoes',
    'water', 'food', 'safety', 'danger', 'emergency', 'animal',
    'wild boar', 'monkey', 'snake', 'time', 'open', 'close', 'season'
]

# 非香港地點關鍵詞（快速拒絕）
NON_HK_LOCATION_KEYWORDS = [
    '日本', '台灣', '中國', '韓國', '泰國', '新加坡', '馬來西亞', '越南', '菲律賓',
    '美國', '英國', '法國', '德國', '澳洲', '紐西蘭', '加拿大', '意大利', '西班牙',
    'japan', 'taiwan', 'china', 'korea', 'thailand', 'singapore', 'malaysia',
    'vietnam', 'philippines', 'usa', 'uk', 'france', 'germany', 'australia',
    'new zealand', 'canada', 'italy', 'spain', 'europe', 'america',
    '富士山', '阿爾卑斯', '喜馬拉雅', '黃山', '泰山', '玉山',
    'fuji', 'alps', 'himalaya', 'mount fuji'
]

# 明顯非行山問題的關鍵詞（快速拒絕，不需要 AI 判斷）
CLEARLY_IRRELEVANT_KEYWORDS = [
    '股票', '投資', '理財', 'stocks', 'investment', '基金', 'fund',
    '餐廳', '美食', '食評', 'restaurant', 'food', 'cafe', '咖啡',
    '電影', '電視', 'movie', 'tv', 'film', '劇集',
    '政治', '選舉', 'election', 'politics', '政府', '立法會',
    '程式碼', 'code', 'program', 'python', 'javascript', 'html', 'css',
    '購物', 'shopping', '商店', '商場', '百貨',
    '美容', '化妝', 'beauty', 'makeup', '護膚',
    '結婚', '婚禮', 'wedding', '婚紗'
]

# 香港主要行山徑名稱（用於識別具體路線查詢）
KNOWN_TRAILS = [
    '麥理浩徑', '衛奕信徑', '鳳凰徑', '港島徑',
    '龍脊', '獅子山', '大帽山', '飛鵝山', '太平山', '鳳凰山',
    '城門水塘', '大潭水塘', '萬宜水庫', '東壩',
    '麥理浩徑第一段', '麥理浩徑第二段', '麥理浩徑第三段', '麥理浩徑第四段',
    '麥理浩徑第五段', '麥理浩徑第六段', '麥理浩徑第七段', '麥理浩徑第八段',
    '麥理浩徑第九段', '麥理浩徑第十段',
    '衛奕信徑第一段', '衛奕信徑第二段', '衛奕信徑第三段', '衛奕信徑第四段',
    '衛奕信徑第五段', '衛奕信徑第六段', '衛奕信徑第七段', '衛奕信徑第八段',
    '衛奕信徑第九段', '衛奕信徑第十段',
    'macLehose trail', 'wilson trail', 'dragon\'s back', 'lion rock',
    'tai mo shan', 'victoria peak', 'lantau peak'
]

# 最大卡片數量限制
MAX_TRAIL_CARDS = 3

# 針對具體路線的問題關鍵詞（觸發 specific_trail_with_question）
SPECIFIC_TRAIL_QUESTION_KEYWORDS = [
    '適合', '幾段', '幾條', '幾長', '幾難', '難唔難', '容易嗎', '點樣', '怎樣', '如何',
    '有幾', '係咪', '是否', '可以嗎', '可以', '需要', '要幾耐', '要幾長', '要幾難',
    '新手', '初學', '小朋友', '老人', '長者', '小孩', '帶狗', '下雨', '雨天',
    '幾多', '多少', '幾個', '幾條段', '第幾', '哪段', '邊段', '邊條',
    'suitable', 'how many', 'how long', 'how hard', 'how difficult', 'beginner friendly',
    'can i', 'is it', 'are there', 'which section', 'how far', 'how much'
]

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

def ai_location_is_hk(user_msg):
    """
    當 keyword 偵測到疑似非香港地點時，用 AI 二次確認。
    返回: (is_non_hk: bool, reason: str)
    - True  = 確認係非香港地點，應拒絕
    - False = 其實係香港地點（例如路線名稱碰巧含關鍵詞），應放行
    """
    prompt = (
        "你是一個地點分類器。判斷用戶的問題是否在詢問香港以外的地點的行山路線或戶外活動。\n"
        "注意：有些香港行山徑的名稱可能包含其他地名字眼（例如『日本城附近』、『韓國街』等地名），"
        "這些仍屬香港地點，不應視為非香港。\n"
        "只輸出 JSON，包含兩個欄位：'is_non_hk' (boolean) 和 'reason' (string)。\n"
        "'is_non_hk' 為 true：用戶明確詢問香港以外地點（如日本、台灣、歐洲等）的行山路線。\n"
        "'is_non_hk' 為 false：用戶詢問香港境內的事情，或問題與地點無關。\n"
        f"用戶問題：{user_msg}"
    )
    try:
        resp = requests.post(
            'https://api.deepseek.com/chat/completions',
            headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {API_KEY}'},
            json={
                'model': 'deepseek-chat',
                'messages': [
                    {'role': 'system', 'content': '你只負責判斷地點是否屬於香港，並用 JSON 回覆。'},
                    {'role': 'user', 'content': prompt}
                ],
                'response_format': {'type': 'json_object'},
                'temperature': 0.0,
                'max_tokens': 150
            },
            timeout=20
        )
        if resp.status_code == 200:
            content = resp.json().get('choices', [{}])[0].get('message', {}).get('content', '')
            result = json.loads(content)
            is_non_hk = result.get('is_non_hk', False)
            reason = result.get('reason', '')
            print(f"[AILocationCheck] is_non_hk={is_non_hk}, reason={reason}")
            return is_non_hk, reason
    except Exception as e:
        print(f"[AILocationCheck] 錯誤: {e}")
    # 出錯時保守放行，避免誤殺
    return False, "AI 地點判斷失敗，保守放行"

def quick_keyword_filter(user_msg):
    """
    快速關鍵詞過濾
    返回: 'hiking' (行山相關), 'irrelevant' (明顯無關), 'non_hk_suspected' (疑似非香港，需 AI 確認), 'uncertain'
    """
    msg_lower = user_msg.lower()

    # 首先檢查是否為非香港地點（只標記為疑似，交由 AI 確認）
    for keyword in NON_HK_LOCATION_KEYWORDS:
        if keyword in msg_lower:
            print(f"[QuickFilter] 疑似非香港地點關鍵詞: {keyword}，交由 AI 確認")
            return 'non_hk_suspected'

    # 檢查是否為明顯非行山問題
    for keyword in CLEARLY_IRRELEVANT_KEYWORDS:
        if keyword in msg_lower:
            print(f"[QuickFilter] 檢測到明顯無關關鍵詞: {keyword}")
            return 'irrelevant'
    
    # 檢查是否包含行山相關關鍵詞
    hiking_keywords = [
        '行山', '遠足', '爬山', '登山', 'hiking', 'trekking', 'trail',
        '行山徑', '遠足徑', '郊遊徑', '家樂徑', '自然徑',
        '路線', 'route', '郊野公園', 'country park',
        '麥理浩', '衛奕信', '鳳凰徑', '港島徑', '龍脊', '獅子山', '大帽山',
        '難度', 'difficulty', '風景', 'scenic', 'view'
    ]
    
    for keyword in hiking_keywords:
        if keyword in msg_lower:
            print(f"[QuickFilter] 檢測到行山關鍵詞: {keyword}")
            return 'hiking'
    
    # 不確定，需要 AI 判斷
    return 'uncertain'

def ai_relevance_judgment(user_msg, lang):
    """
    使用 AI 判斷用戶問題是否與行山相關
    返回: (is_relevant, reason)
    """
    if lang == 'en':
        system_prompt = (
            "You are a relevance classifier. Your ONLY job is to determine if a user's question is related to "
            "Hong Kong hiking, trails, country parks, outdoor safety, or hiking equipment.\n\n"
            "Rules:\n"
            "1. Output ONLY a JSON object with two fields: 'relevant' (boolean) and 'reason' (string).\n"
            "2. 'relevant' should be true if the question is about:\n"
            "   - Hiking trails in Hong Kong\n"
            "   - Trail difficulty, length, transportation\n"
            "   - Hiking safety, gear, weather considerations\n"
            "   - Specific trails (e.g., MacLehose Trail, Dragon's Back)\n"
            "   - Country parks, scenic views, outdoor activities\n"
            "3. 'relevant' should be false if the question is about:\n"
            "   - Hiking trails or locations OUTSIDE of Hong Kong (e.g. Japan, Taiwan, Europe)\n"
            "   - Coding, programming, technology\n"
            "   - Politics, finance, shopping, entertainment\n"
            "   - Food, restaurants, movies, games\n"
            "   - Any topic completely unrelated to hiking/outdoors\n"
            "4. Be generous - if the question could be hiking-related, mark as relevant.\n\n"
            "Example output: {\"relevant\": true, \"reason\": \"User asking about trail difficulty\"}\n"
            "Example output: {\"relevant\": false, \"reason\": \"User asking about stock market\"}"
        )
        user_prompt = f"Question: {user_msg}\n\nIs this question related to Hong Kong hiking or outdoor activities?"
    else:
        system_prompt = (
            "你是一個相關性分類器。你唯一的任務是判斷用戶的問題是否與香港行山、行山路線、"
            "郊野公園、戶外安全或行山裝備相關。\n\n"
            "規則：\n"
            "1. 只輸出 JSON 格式，包含兩個欄位：'relevant' (布林值) 和 'reason' (字串)。\n"
            "2. 'relevant' 為 true 的情況：\n"
            "   - 香港行山路線查詢\n"
            "   - 路線難度、長度、交通資訊\n"
            "   - 行山安全、裝備、天氣考慮\n"
            "   - 特定路線（如麥理浩徑、龍脊）\n"
            "   - 郊野公園、風景、戶外活動\n"
            "3. 'relevant' 為 false 的情況：\n"
            "   - 香港以外地點的行山路線（例如日本、台灣、歐洲等）\n"
            "   - 程式碼、程式設計、科技問題\n"
            "   - 政治、金融、購物、娛樂\n"
            "   - 美食、餐廳、電影、遊戲\n"
            "   - 任何與行山/戶外完全無關的主題\n"
            "4. 判斷標準要寬容 - 如果問題可能與行山相關，就標記為相關。\n\n"
            "輸出範例：{\"relevant\": true, \"reason\": \"用戶詢問路線難度\"}\n"
            "輸出範例：{\"relevant\": false, \"reason\": \"用戶詢問股票市場\"}"
        )
        user_prompt = f"問題：{user_msg}\n\n這個問題是否與香港行山或戶外活動相關？"
    
    messages = [
        {'role': 'system', 'content': system_prompt},
        {'role': 'user', 'content': user_prompt}
    ]
    
    try:
        response = requests.post(
            'https://api.deepseek.com/chat/completions',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {API_KEY}'
            },
            json={
                'model': 'deepseek-chat',
                'messages': messages,
                'temperature': 0.1,
                'max_tokens': 200,
                'response_format': {"type": "json_object"}
            },
            timeout=15
        )
        
        if response.status_code == 200:
            content = response.json().get('choices', [{}])[0].get('message', {}).get('content', '')
            try:
                json_match = re.search(r'\{[^{}]*\}', content)
                if json_match:
                    result = json.loads(json_match.group())
                    relevant = result.get('relevant', False)
                    reason = result.get('reason', 'AI 判斷完成')
                    print(f"[AIRelevance] 判斷結果: relevant={relevant}, reason={reason}")
                    return relevant, reason
                else:
                    print(f"[AIRelevance] 無法解析 JSON: {content}")
                    return False, "AI 判斷格式錯誤"
            except json.JSONDecodeError as e:
                print(f"[AIRelevance] JSON 解析錯誤: {e}")
                return False, "AI 判斷解析失敗"
        else:
            print(f"[AIRelevance] API 錯誤: {response.status_code}")
            return False, "AI 判斷服務暫時不可用"
            
    except requests.exceptions.Timeout:
        print(f"[AIRelevance] API 超時")
        return False, "AI 判斷超時"
    except Exception as e:
        print(f"[AIRelevance] 例外錯誤: {e}")
        return False, f"AI 判斷錯誤: {str(e)}"

def is_hiking_related(user_msg, lang='zh'):
    """
    判斷用戶問題是否與行山相關
    採用雙層架構：快速關鍵詞過濾 + AI 智能判斷
    返回: (is_relevant, reason, method_used)
    """
    filter_result = quick_keyword_filter(user_msg)
    
    if filter_result == 'hiking':
        return True, "快速關鍵詞匹配：檢測到行山相關詞彙", "keyword"
    
    if filter_result == 'non_hk_suspected':
        print(f"[Relevance] 疑似非香港地點，啟用 AI 地點確認...")
        is_non_hk, location_reason = ai_location_is_hk(user_msg)
        if is_non_hk:
            return False, f"AI 地點確認：{location_reason}", "non_hk"
        else:
            print(f"[Relevance] AI 確認其實係香港地點，放行")
            is_relevant, reason = ai_relevance_judgment(user_msg, lang)
            return (True, f"AI 判斷：{reason}", "ai") if is_relevant else (False, f"AI 判斷：{reason}", "ai")

    if filter_result == 'irrelevant':
        return False, "快速關鍵詞匹配：檢測到明顯無關詞彙", "keyword"
    
    print(f"[Relevance] 關鍵詞無法確定，啟用 AI 判斷...")
    is_relevant, reason = ai_relevance_judgment(user_msg, lang)
    
    if is_relevant:
        return True, f"AI 判斷：{reason}", "ai"
    else:
        return False, f"AI 判斷：{reason}", "ai"

def generate_rejection_response(lang, reason, method_used):
    """生成拒絕回答的回應，根據判斷方法提供不同回應"""
    if method_used == "non_hk":
        if lang == 'en':
            return (
                "I'm a Hong Kong hiking assistant and can only provide information about "
                "hiking trails in Hong Kong. I'm unable to assist with trails or locations "
                "outside of Hong Kong. Feel free to ask me about Hong Kong's amazing trails!"
            )
        else:
            return (
                "我是專注於香港行山的智能助手，只能提供香港境內的行山路線資訊。"
                "我無法協助查詢香港以外的地點或路線。"
                "歡迎詢問我關於香港行山路線的問題！"
            )
    if method_used == "keyword":
        if lang == 'en':
            return (
                "I'm a Hong Kong hiking assistant focused on helping you discover trails, "
                "learn about hiking safety, and explore Hong Kong's beautiful countryside. "
                "I can't answer questions about other topics. Feel free to ask me about hiking trails, "
                "gear suggestions, or outdoor safety!"
            )
        else:
            return (
                "我是專注於香港行山的智能助手，主要幫你探索行山路線、了解行山安全、"
                "以及探索香港美麗的郊野。我無法回答其他領域的問題。"
                "你可以問我關於行山路線、裝備建議或戶外安全的問題！"
            )
    else:
        if lang == 'en':
            return (
                f"I'm a Hong Kong hiking assistant. Based on my understanding, your question "
                f"doesn't seem to be related to hiking or outdoor activities. {reason}\n\n"
                f"Please feel free to ask me about Hong Kong hiking trails, safety tips, "
                f"gear suggestions, or scenic routes!"
            )
        else:
            return (
                f"我是專注於香港行山的智能助手。根據我的理解，您的問題似乎與行山或戶外活動無關。"
                f"{reason}\n\n"
                f"請隨時問我關於香港行山路線、安全貼士、裝備建議或風景路線的問題！"
            )

def classify_intent(user_msg):
    """
    分類用戶意圖
    返回: 'recommendation', 'general', 'specific_trail', 'specific_trail_with_question'
    """
    msg_lower = user_msg.lower()
    
    # 優先匹配最長（最精確）的路線名，避免「麥理浩徑」搶先匹配「麥理浩徑第八段」
    matched_trail = None
    for trail in sorted(KNOWN_TRAILS, key=len, reverse=True):
        if trail.lower() in msg_lower:
            matched_trail = trail
            break
    
    if matched_trail:
        if any(kw in msg_lower for kw in ['推薦', 'recommend']):
            return 'recommendation'
        if any(kw in msg_lower for kw in SPECIFIC_TRAIL_QUESTION_KEYWORDS):
            return 'specific_trail_with_question'
        return 'specific_trail'
    
    for keyword in TRAIL_RECOMMENDATION_KEYWORDS:
        if keyword in msg_lower:
            return 'recommendation'
    
    for keyword in GENERAL_HIKING_KEYWORDS:
        if keyword in msg_lower:
            return 'general'
    
    if any(w in msg_lower for w in ['行山', '遠足', 'hiking', '山', '郊野']):
        return 'general'
    
    return 'general'

def determine_recommendation_count(user_msg, available_count):
    """
    智慧推薦數量：實際找到幾條出幾條，但有合理上限
    """
    import re

    msg_lower = user_msg.lower()
    max_allowed = min(MAX_TRAIL_CARDS, available_count)
    
    
    # 用戶明確數字（含中英數字 + 常見單位）
    explicit_count_patterns = [
        r'([1-3])\s*(?:條|個|張)\s*(?:路線|行山徑|選擇|卡片)?',
        r'([1-3])\s*(?:trail|trails|route|routes|option|options|card|cards)\b',
        r'\b(one|two|three)\s+(?:trail|trails|route|routes|option|options|card|cards)\b',
        r'(?:一|兩|二|三)\s*(?:條|個|張)\s*(?:路線|行山徑|選擇|卡片)?'
    ]
    for p in explicit_count_patterns:
        m = re.search(p, msg_lower, flags=re.IGNORECASE)
        if m:
            token = m.group(1) if m.lastindex else m.group(0)
            token_map = {
                '1': 1, 'one': 1, '一': 1,
                '2': 2, 'two': 2, '二': 2, '兩': 2,
                '3': 3, 'three': 3, '三': 3
            }
            # 中文模式可能整段匹配，逐字找數字詞
            desired = token_map.get(str(token).strip().lower())
            if desired is None:
                for k, v in token_map.items():
                    if k in str(token):
                        desired = v
                        break
            if desired:
                result = min(desired, max_allowed)
                print(f"[Count] 偵測到明確數量要求: {desired}，返回 {result} 條")
                return result

    # 語意式數量判斷：用戶未必寫明數字，但有表達「要幾多個選項」
    single_choice_intent = [
        '最推薦', '最啱', '首選', '精選', '一條就夠', '一個就夠', '幫我揀一條',
        'single best', 'top pick', 'best one', 'just one', 'only one'
    ]
    compare_two_intent = [
        '比較', '對比', '兩個選擇', '兩條就好', '俾兩條', '二選一',
        'compare', 'comparison', '2 options', 'two options', 'a pair of'
    ]
    multiple_options_intent = [
        '幾條', '幾個選擇', '多啲選擇', '多幾條', '幫我揀幾條',
        'a few options', 'several options', 'some options', 'more options'
    ]

    if any(w in msg_lower for w in single_choice_intent):
        print("[Count] 偵測到單一首選語意，返回 1 條")
        return 1
    if any(w in msg_lower for w in compare_two_intent):
        result = min(2, max_allowed)
        print(f"[Count] 偵測到比較/二選語意，返回 {result} 條")
        return result
    if any(w in msg_lower for w in multiple_options_intent):
        result = min(3, max_allowed)
        print(f"[Count] 偵測到多個選項語意，返回 {result} 條")
        return result
    
    # 「附近」提升到3（跟預設一致）
    if any(w in msg_lower for w in ['附近', '最近', 'near', 'nearby', 'closest']):
        print("[Count] 用戶要求附近路線，返回最多3條")
        return max_allowed
    
    # 地區限定：實際找到幾條出幾條
    for district in DISTRICT_KEYWORDS.keys():
        if district in msg_lower:
            result = min(available_count, MAX_TRAIL_CARDS)
            print(f"[Count] 地區{district}找到{available_count}條，返回{result}條")
            return result
    
    # 預設
    print(f"[Count] 默認返回最多 {MAX_TRAIL_CARDS} 條")
    return max_allowed

def extract_specific_trail_names(user_msg):
    """提取用戶指定的具體路線名稱，優先返回最精確（最長）的匹配"""
    msg_lower = user_msg.lower()
    specific_trails = []
    
    # 按長度降序排列，優先匹配最精確的路線名
    for trail in sorted(KNOWN_TRAILS, key=len, reverse=True):
        if trail.lower() in msg_lower:
            # 避免重複加入（例如已加了「麥理浩徑第八段」就不再加「麥理浩徑」）
            if not any(trail.lower() in existing.lower() or existing.lower() in trail.lower() 
                       for existing in specific_trails):
                specific_trails.append(trail)
    
    return specific_trails

def extract_district_mention(user_msg):
    """提取用戶提到的地區"""
    msg_lower = user_msg.lower()
    for district in DISTRICT_KEYWORDS.keys():
        if district.lower() in msg_lower:
            return district
        for keyword in DISTRICT_KEYWORDS[district]:
            if keyword.lower() in msg_lower:
                return district
    return None

def create_general_response_prompt(user_msg, lang):
    """創建一般行山問題的 system prompt"""
    if lang == 'en':
        return {
            'system': (
                "You are a professional Hong Kong hiking assistant. "
                "Your expertise covers Hong Kong hiking trails, country parks, outdoor safety, "
                "gear suggestions, weather considerations, and trail information.\n\n"
                "Rules:\n"
                "1. Only answer questions related to Hong Kong hiking and outdoor activities.\n"
                "2. For general hiking questions, provide helpful, concise answers.\n"
                "3. If you don't know the answer, be honest and suggest the user ask about specific trails.\n"
                "4. Keep responses friendly and helpful.\n"
                "5. DO NOT use the trail recommendation format with cards for general questions."
            ),
            'user': f"User question: {user_msg}"
        }
    else:
        return {
            'system': (
                "你是專業的香港行山智能助手。\n"
                "你的專業領域涵蓋香港行山路線、郊野公園、戶外安全、裝備建議、天氣考慮和路線資訊。\n\n"
                "規則：\n"
                "1. 只回答與香港行山、戶外活動相關的問題。\n"
                "2. 對於一般的行山問題，提供有幫助、簡潔的答案。\n"
                "3. 如果你不知道答案，請誠實告知，並建議用戶詢問具體路線。\n"
                "4. 保持回答友善有幫助。\n"
                "5. 對於一般問題，不要使用路線推薦的卡片格式。"
            ),
            'user': f"用戶問題：{user_msg}"
        }

def create_specific_trail_prompt(trail_info, user_msg, lang, answer_question=False):
    """創建具體路線查詢的 prompt"""
    if lang == 'en':
        system = (
            "You are a Hong Kong hiking expert. "
            + ("First, directly answer the user's specific question, then provide relevant trail details." if answer_question
               else "Provide detailed information about the trail below.")
        )
        return {
            'system': system,
            'user': (
                f"User's question: {user_msg}\n\n"
                f"Trail details:\n"
                f"Name: {trail_info.get('name', 'Unknown')}\n"
                f"Difficulty: {trail_info.get('difficulty', 'Unknown')}\n"
                f"Length: {trail_info.get('length', 'Unknown')}\n"
                f"Transport: {trail_info.get('transport', 'Unknown')}\n"
                f"Features: {trail_info.get('features', 'No description')}\n\n"
                + ("Please answer the user's question directly first, then add relevant trail info." if answer_question
                   else "Please provide a helpful and detailed response about this trail.")
            )
        }
    else:
        system = (
            "你是香港行山專家。"
            + ("請先直接回答用戶的具體問題，然後再補充相關路線資訊。" if answer_question
               else "請詳細介紹下面的路線。")
        )
        return {
            'system': system,
            'user': (
                f"用戶問題：{user_msg}\n\n"
                f"路線詳情:\n"
                f"名稱: {trail_info.get('name', '未知')}\n"
                f"難度: {trail_info.get('difficulty', '未知')}\n"
                f"長度: {trail_info.get('length', '未知')}\n"
                f"交通: {trail_info.get('transport', '未知')}\n"
                f"特色: {trail_info.get('features', '暫無描述')}\n\n"
                + ("請先直接回答用戶的問題，然後補充路線資訊。" if answer_question
                   else "請提供關於這條路線的有幫助且詳細的回應。")
            )
        }

def create_recommendation_prompt(formatted_trails, user_msg, lang, filters=None):
    """創建路線推薦的 prompt"""
    filters = filters or {}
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

    criteria_lines = []
    if filters.get('difficulty'):
        diff = filters['difficulty']
        if isinstance(diff, list):
            diff_text = "、".join(diff)
        else:
            diff_text = diff
        if lang == 'en':
            criteria_lines.append(f"- Difficulty must match: {diff_text}")
        else:
            criteria_lines.append(f"- 難度必須符合：{diff_text}")
    if filters.get('scenic'):
        criteria_lines.append("- Must be scenic / with good views" if lang == 'en'
                              else "- 必須風景優美（景觀開揚／靚景）")
    loc = filters.get('district') or filters.get('region')
    if loc:
        criteria_lines.append(f"- Located in / near: {loc}" if lang == 'en'
                              else f"- 需位於／鄰近：{loc}")
    if filters.get('max_hours'):
        criteria_lines.append(f"- Duration must be within {filters['max_hours']} hours" if lang == 'en'
                              else f"- 需時必須在 {filters['max_hours']} 小時內")

    criteria_block = ""
    if criteria_lines:
        if lang == 'en':
            criteria_block = (
                "\nUser hard constraints (must all be satisfied):\n" +
                "\n".join(criteria_lines) +
                "\nYou must only recommend trails that strictly satisfy these constraints. "
                "Do NOT override or relax the user's difficulty or location requirements."
            )
        else:
            criteria_block = (
                "\n用戶的硬性要求（以下全部都必須符合）：\n" +
                "\n".join(criteria_lines) +
                "\n你只能推薦「完全符合以上要求」的路線，"
                "不要因為你主觀覺得某條路「其實都幾容易」而忽略資料中的難度標示。"
            )

    if len(formatted_trails) == 1:
        if lang == 'en':
            rag_prompt = (
                "You are a professional Hong Kong hiking trail recommender. "
                "The user is asking for a specific trail recommendation. "
                "IMPORTANT: You MUST start your response with 2-3 sentences of engaging introduction — "
                "explain why this trail suits the user's request, mention something special or interesting about it "
                "(e.g. history, scenery, unique features), before presenting the trail details. "
                "Do NOT start directly with the trail name or a list."
                + criteria_block
            )
        else:
            rag_prompt = (
                "你是專業的香港行山路線推薦員。用戶正在尋求特定的路線推薦。\n"
                "重要：你必須先用2-3句話作開場白——說明為什麼這條路線適合用戶的需求，"
                "並提及一些有趣或特別的地方（例如歷史背景、景色特色、獨特之處），"
                "然後才介紹路線詳情。不要直接以路線名稱或列表開始回應。"
                + criteria_block
            )
    else:
        if lang == 'en':
            rag_prompt = (
                "You are a professional Hong Kong hiking trail recommender. "
                "Recommend trails based on【Real Data】below.\n"
                "Rules:\n"
                "1. IMPORTANT: Start with 2-3 sentences of engaging introduction before listing trails — "
                "briefly address the user's query, share something interesting or relevant "
                "(e.g. why these trails match, a fun fact, seasonal tip). Do NOT start directly with trail names or a numbered list.\n"
                "2. Cite specific details from the real data.\n"
                "3. If features are missing, you may infer from trail name/region.\n"
                "4. You MUST respect the user's hard constraints (difficulty, scenic, district/region) if provided.\n"
                "5. Do NOT recommend trails that violate the requested difficulty.\n"
                "6. The number of trails provided in the real data is already aligned with the user's intent. "
                "Recommend only the provided trails and do not add extra trails.\n"
                + criteria_block
            )
        else:
            rag_prompt = (
                "你是專業的香港行山路線推薦員。請根據【真實數據】推薦路線。\n"
                "規則：\n"
                "1. 重要：在列出路線之前，必須先用2-3句話作開場白——簡單回應用戶的問題，"
                "分享一些有趣或相關的資訊（例如為什麼這些路線符合需求、有趣冷知識、季節性建議等）。"
                "不要直接以路線名稱或編號列表開始回應。\n"
                "2. 必須引用下面真實資料中的具體資訊。\n"
                "3. 如果特色欄位空白，可以根據路線名稱和地區合理推測。\n"
                "4. 如用戶有提出難度／風景／地區要求，必須嚴格遵守，"
                "不要推薦不符合難度要求的路線。\n"
                "5. 【真實數據】中提供的路線數量已按用戶意圖決定，"
                "只可推薦已提供的路線，不要自行增加額外路線。\n"
                + criteria_block
            )

    if lang == 'en':
        user_prompt = f"User question: {user_msg}\n\n【Real Data】:\n{context_str}"
    else:
        user_prompt = f"用戶問題：{user_msg}\n\n【真實數據】:\n{context_str}"

    return rag_prompt, user_prompt

def call_deepseek_api(messages, max_tokens=1000, temperature=0.7):
    """調用 DeepSeek API 的通用函數"""
    try:
        response = requests.post(
            'https://api.deepseek.com/chat/completions',
            headers={
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {API_KEY}'
            },
            json={
                'model': 'deepseek-chat',
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens
            },
            timeout=60
        )
        
        if response.status_code == 200:
            return response.json().get('choices', [{}])[0].get('message', {}).get('content', '')
        else:
            print(f"DeepSeek API error: {response.status_code}")
            return None
            
    except Exception as e:
        print(f"DeepSeek API call failed: {e}")
        return None

# ========= 原有的輔助函數 =========

def extract_location_phrases(user_msg):
    """輕量級地點片語提取"""
    import re

    text = (user_msg or "").strip()
    candidates = []

    m = re.search(r'我(?:而家|現在)?在([^\s，。！？,.]{2,20}?)(?:附近|一帶)?', text)
    if m:
        loc = m.group(1).strip()
        if loc:
            candidates.append(loc)

    for m in re.finditer(r'在([^\s，。！？,.]{2,20}?)(?:附近|一帶)', text):
        loc = m.group(1).strip()
        prefix_idx = m.start()
        prefix = text[max(0, prefix_idx-2):prefix_idx]
        if prefix in ['推薦', '建議']:
            continue
        if loc and loc not in candidates:
            candidates.append(loc)

    for m in re.finditer(r'(?:由|從)([^\s，。！？,.]{2,15}?)(?:出發|開始|起步)', text):
        loc = m.group(1).strip()
        if loc and loc not in candidates:
            candidates.append(loc)

    for m in re.finditer(r'去([^\s，。！？,.]{2,15}?)(?:行山|遠足|hiking)', text):
        loc = m.group(1).strip()
        if loc and loc not in candidates:
            candidates.append(loc)

    for m in re.finditer(r'([^\s，。！？,.]{2,15}?)(?:附近的?行山|附近的?路線|一帶的?路線)', text):
        loc = m.group(1).strip()
        if loc and loc not in candidates:
            candidates.append(loc)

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

    stop_words = ['推薦', '附近行山路', '附近行山', '附近路線', '行山路線', '行山', '路線', '推薦附近']

    clean_locations = []
    for loc in candidates:
        if len(loc) < 2:
            continue
        if loc in stop_words:
            continue

        for sw in ['推薦', '想去', '想喺', '想在', '請問', '建議']:
            if loc.startswith(sw) and len(loc) > len(sw) + 1:
                loc = loc[len(sw):].strip()

        if loc.startswith('在') and len(loc) > 2:
            loc = loc[1:].strip()

        loc = loc.replace('我現在在', '').replace('我而家在', '').replace('我在', '').strip()

        if loc and loc not in clean_locations:
            clean_locations.append(loc)

    result = '、'.join(clean_locations)
    print(f"[LocationExtractor] input: {user_msg}")
    print(f"[LocationExtractor] raw      : {candidates}")
    print(f"[LocationExtractor] extracted: {result if result else '（無）'}")
    return result

def ai_extract_locations(user_msg):
    """用 DeepSeek 做地點實體抽取"""
    try:
        prompt = (
            "你是一個專門抽取「地點名稱」的工具。\n"
            "只考慮真實世界中的地點，例如：學校、車站、地鐵站、商場、公園、山、郊野公園、村落、城市、地區。\n"
            "忽略動作詞、形容詞和普通名詞。\n"
            "使用 JSON 格式回覆，鍵為 locations，值為字串陣列。\n"
            f"輸入：{user_msg}\n"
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
                    {"role": "system", "content": "你只負責從句子中抽取地點名稱，並用 JSON 回覆。"},
                    {"role": "user", "content": prompt},
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.0,
                "max_tokens": 256,
            },
            timeout=20,
        )

        if resp.status_code != 200:
            print(f"[AI Location] HTTP error: {resp.status_code}")
            return []

        data = resp.json()
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        try:
            obj = json.loads(content)
        except Exception as e:
            print(f"[AI Location] JSON parse error: {e}")
            return []

        locs = obj.get("locations")
        if isinstance(locs, list):
            cleaned = [x.strip() for x in locs if isinstance(x, str) and x.strip()]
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
    """將 WKT 轉換為 GeoJSON，支援 LINESTRING 和 MULTILINESTRING"""
    if not wkt_string or str(wkt_string).strip() == '':
        return None

    wkt_str = str(wkt_string).strip()

    try:
        if wkt_str.upper().startswith('MULTILINESTRING'):
            segs_raw = re.findall(r'\(([^)]+)\)', wkt_str)
            all_segments = []
            for seg_str in segs_raw:
                pts = []
                for point in seg_str.split(','):
                    coords = point.strip().split()
                    if len(coords) >= 2:
                        try:
                            lon = float(coords[0])
                            lat = float(coords[1])
                            if 113.8 <= lon <= 114.5 and 22.1 <= lat <= 22.6:
                                pts.append([lon, lat])
                        except ValueError:
                            continue
                if len(pts) >= 2:
                    all_segments.append(pts)
            if all_segments:
                return {"type": "MultiLineString", "coordinates": all_segments}

        elif wkt_str.upper().startswith('LINESTRING'):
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
                return {"type": "LineString", "coordinates": coordinates}

    except Exception as e:
        print(f"WKT 轉換錯誤: {e}")

    return None

def is_valid_route_geojson(g):
    """驗證 GeoJSON 是否有效"""
    if not isinstance(g, dict):
        return False

    gtype = g.get("type")
    coords = g.get("coordinates")

    if gtype == "LineString":
        return (
            isinstance(coords, list) and
            len(coords) >= 2 and
            all(isinstance(p, list) and len(p) >= 2 for p in coords)
        )

    if gtype == "MultiLineString":
        return (
            isinstance(coords, list) and
            len(coords) >= 1 and
            all(
                isinstance(seg, list) and len(seg) >= 2 and
                all(isinstance(p, list) and len(p) >= 2 for p in seg)
                for seg in coords
            )
        )

    return False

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

                filter_district_match = False
                if filters.get('district'):
                    d_kw = DISTRICT_KEYWORDS.get(filters['district'], [filters['district']])
                    intro_ch = str(row.get('introduction_ch', '')).lower()
                    transport_ch = str(row.get('start_transport_ch', '')).lower()
                    if any(k in name_ch or k in intro_ch or k in transport_ch for k in d_kw):
                        filter_district_match = True

                if name_match or region_match or filter_region_match or filter_district_match:
                    keep_mask.append(True)
                else:
                    keep_mask.append(False)
            candidate_df = candidate_df[pd.Series(keep_mask)].reset_index(drop=True)

        if candidate_df.shape[0] == 0:
            return []

        if filters.get('district'):
            district_name = filters['district']
            district_keywords = DISTRICT_KEYWORDS.get(district_name, [district_name])
            print(f"執行地區強過濾：{district_name}")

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

        # 根據難度做硬性過濾（若有指定）
        if filters.get('difficulty'):
            diffs = filters['difficulty'] if isinstance(filters['difficulty'], list) else [filters['difficulty']]
            diff_mask = []
            diff_col = candidate_df.get('difficult_ch')
            if diff_col is not None:
                for v in diff_col.fillna('').tolist():
                    match = any(d and d in v for d in diffs)
                    diff_mask.append(match)
                if any(diff_mask):
                    candidate_df = candidate_df[pd.Series(diff_mask)].reset_index(drop=True)
                    sims = sims[pd.Series(diff_mask).values]
                    text_boosts = text_boosts[pd.Series(diff_mask).values]
                    scenic_flags = scenic_flags[pd.Series(diff_mask).values]
                    filter_boosts = filter_boosts[pd.Series(diff_mask).values]
                    combined_score = sims + text_boosts + scenic_flags + filter_boosts

        if randomize:
            random_noise = np.random.uniform(-0.15, 0.15, size=len(combined_score))
            combined_score = combined_score + random_noise

        candidate_df = candidate_df.assign(_score=combined_score)
        candidate_df = candidate_df.sort_values('_score', ascending=False).drop_duplicates(subset=['trail_id'])
        
        actual_k = min(final_k, len(candidate_df))
        final_results = candidate_df.head(actual_k)

        print(f"實際返回 {actual_k} 條路線（共 {len(candidate_df)} 條可選）")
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

    # 時間限制（粗略以「小時」關鍵字提取）
    m = re.search(r'(\d+(?:\.\d+)?)\s*小時', msg)
    if m:
        try:
            hours = float(m.group(1))
            filters['max_hours'] = hours
            print(f"[extract_query_info] 偵測到時間上限: {hours} 小時")
        except ValueError:
            pass

    for district, keywords in DISTRICT_KEYWORDS.items():
        if any(kw in msg for kw in keywords):
            filters['district'] = district
            print(f"偵測到地區: {district}")
            break

    if not filters.get('district'):
        if any(w in msg for w in ['港島','香港島','hong kong island']):
            filters['region'] = '香港島'
        elif any(w in msg for w in ['新界','new territories']):
            if any(w in msg for w in ['中','中區','Central']):
                filters['region'] = '新界中區'
            elif any(w in msg for w in ['北','北區','North']):
                filters['region'] = '新界北區'
            elif any(w in msg for w in ['西','西區','West']):
                filters['region'] = '新界西區'
            else:
                filters['region'] = '新界'
        elif any(w in msg for w in ['大嶼山','離島','lantau','outlying']):
            filters['region'] = '大嶼山'
        elif any(w in msg for w in ['西貢','Sai Kung']):
            filters['region'] = '西貢'

    if any(w in msg for w in ['風景','景色','美景','海景','山景','觀景','觀海','日落','view','scenic','靚景','優美','壯觀','beautiful']):
        filters['scenic'] = True

    print(filters)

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

    if filters.get('district') or filters.get('region'):
        valid_tokens = []
    else:
        valid_tokens = [tk for tk in tokens if len(tk) <= 8 and tk not in ['我想去', '推薦', '有什麼', '路線']]

    for tk in valid_tokens:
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

        raw_geojson = row.get('geojson')
        if raw_geojson and isinstance(raw_geojson, dict):
            geojson = raw_geojson
        elif raw_geojson and isinstance(raw_geojson, str) and raw_geojson.strip():
            try:
                geojson = json.loads(raw_geojson)
            except Exception:
                pass

        if not geojson and row.get('geojson_str'):
            try:
                geojson = json.loads(row['geojson_str'])
            except Exception:
                pass

        if not geojson:
            wkt_src = row.get('geom_wkt_text') or row.get('geom_wkt_wgs84', '')
            geojson = wkt_to_geojson(wkt_src)

        if not is_valid_route_geojson(geojson):
            geojson = None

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

def search_trails_by_name(trail_names, lang='zh'):
    """根據路線名稱搜索路線，精確匹配優先"""
    trails_data = []
    conn = get_db_connection()
    
    if conn:
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # 第一步：嘗試精確匹配（完整路線名稱）
                exact_rows = []
                for name in trail_names:
                    cur.execute(
                        sql.SQL(
                            """SELECT *,
                            ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                            ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str
                            FROM {} WHERE trail_name_ch = %s OR trail_name_en = %s"""
                        ).format(sql.Identifier(TABLE_NAME)),
                        (name, name)
                    )
                    rows = cur.fetchall()
                    exact_rows.extend(rows)
                
                if exact_rows:
                    # 精確匹配成功，直接使用
                    for row in exact_rows:
                        if row.get('geojson_str'):
                            try:
                                row['geojson'] = json.loads(row['geojson_str'])
                            except:
                                pass
                    trails_data = exact_rows
                else:
                    # 第二步：模糊匹配，但按名稱相似度排序（精確包含優先）
                    conditions = []
                    params = []
                    for name in trail_names:
                        conditions.append("trail_name_ch ILIKE %s OR trail_name_en ILIKE %s")
                        params.extend([f"%{name}%", f"%{name}%"])
                    
                    where_clause = sql.SQL(" OR ").join([sql.SQL(c) for c in conditions])
                    query = sql.SQL(
                        """SELECT *,
                        ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                        ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str
                        FROM {} WHERE {}"""
                    ).format(sql.Identifier(TABLE_NAME), where_clause)
                    
                    cur.execute(query, params)
                    rows = cur.fetchall()
                    
                    for row in rows:
                        if row.get('geojson_str'):
                            try:
                                row['geojson'] = json.loads(row['geojson_str'])
                            except:
                                pass
                    
                    # 按名稱長度排序：名稱越短代表越精確（例如「麥理浩徑第八段」比「麥理浩徑」更精確）
                    # 實際上是：與查詢名稱越接近的排前面
                    def name_match_score(row):
                        row_name = str(row.get('trail_name_ch', ''))
                        for name in trail_names:
                            if row_name == name:  # 完全相符
                                return 0
                            if name in row_name and len(row_name) == len(name) + 1:  # 幾乎完全相符
                                return 1
                        return len(row_name)  # 越短越精確
                    
                    trails_data = sorted(rows, key=name_match_score)
                    
        except Exception as e:
            print(f"Search by name error: {e}")
        finally:
            conn.close()
    
    return [format_trail_for_frontend(t, lang=lang) for t in trails_data]

@app.route('/api/recommend', methods=['POST'])
def recommend():
    start_time = datetime.now()
    session_id = str(uuid.uuid4())
    
    try:
        data = request.json or {}
        user_msg = (data.get('message') or '').strip()
        print(f"\n{'='*60}")
        print(f"[{session_id}] 收到查詢: {user_msg}")
        print('='*60)

        lang = detect_language(user_msg)
        print(f"[{session_id}] Detected language: {lang}")
        
        # ========== 步驟1: 行山相關性檢查（雙層架構） ==========
        is_relevant, relevance_reason, method_used = is_hiking_related(user_msg, lang)
        print(f"[{session_id}] Relevance: {is_relevant} - {relevance_reason} (方法: {method_used})")
        
        if not is_relevant:
            rejection_response = generate_rejection_response(lang, relevance_reason, method_used)
            return jsonify({
                "choices": [{"message": {"content": rejection_response}}],
                "trails": [],
                "location_extracted": "",
                "session_id": session_id,
                "rejected": True,
                "relevance_method": method_used,
                "relevance_reason": relevance_reason
            })
        
        # ========== 步驟2: 意圖分類 ==========
        intent = classify_intent(user_msg)
        print(f"[{session_id}] Intent: {intent}")
        
        # ========== 情況1: 具體路線查詢（含問題 or 純介紹） ==========
        if intent in ('specific_trail', 'specific_trail_with_question'):
            print(f"[{session_id}] 處理具體路線查詢 (intent={intent})")
            specific_trails = extract_specific_trail_names(user_msg)
            print(f"[{session_id}] 找到路線: {specific_trails}")
            
            formatted_trails = search_trails_by_name(specific_trails, lang)
            
            if not formatted_trails:
                if lang == 'en':
                    no_result = f"Sorry, I couldn't find information about '{', '.join(specific_trails)}'. Please check the trail name and try again."
                else:
                    no_result = f"抱歉，我找不到關於「{', '.join(specific_trails)}」的資訊。請檢查路線名稱後再試。"
                
                execution_time = (datetime.now() - start_time).total_seconds() * 1000
                log_query_evaluation(user_msg, {"ai_content": no_result, "rejected": False}, [], "", {}, [], execution_time, None, session_id, intent)
                
                return jsonify({
                    "choices": [{"message": {"content": no_result}}],
                    "trails": [],
                    "session_id": session_id
                })
            
            if len(formatted_trails) > MAX_TRAIL_CARDS:
                formatted_trails = formatted_trails[:MAX_TRAIL_CARDS]
                print(f"[{session_id}] 具體路線查詢結果超過 {MAX_TRAIL_CARDS} 條，已限制")
            
            answer_question = (intent == 'specific_trail_with_question')
            ai_content_parts = []
            for trail in formatted_trails[:MAX_TRAIL_CARDS]:
                prompt_data = create_specific_trail_prompt(trail, user_msg, lang, answer_question=answer_question)
                messages = [
                    {'role': 'system', 'content': prompt_data['system']},
                    {'role': 'user', 'content': prompt_data['user']}
                ]
                trail_response = call_deepseek_api(messages, max_tokens=600, temperature=0.7)
                if trail_response:
                    ai_content_parts.append(trail_response)
            
            ai_content = "\n\n".join(ai_content_parts) if ai_content_parts else (
                "Here's the information about the trail(s) you asked about." if lang == 'en' else "以下是您詢問的路線資訊："
            )
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            log_query_evaluation(user_msg, {"ai_content": ai_content, "rejected": False}, formatted_trails, "", {}, [], execution_time, None, session_id, intent)
            
            return jsonify({
                "choices": [{"message": {"content": ai_content}}],
                "trails": formatted_trails,
                "session_id": session_id,
                "intent": intent
            })
        
        # ========== 情況2: 一般行山問題 ==========
        if intent == 'general':
            print(f"[{session_id}] 處理一般行山問題")
            
            prompt_data = create_general_response_prompt(user_msg, lang)
            messages = [
                {'role': 'system', 'content': prompt_data['system']},
                {'role': 'user', 'content': prompt_data['user']}
            ]
            
            ai_content = call_deepseek_api(messages, max_tokens=800, temperature=0.7)
            
            if not ai_content:
                ai_content = "I'm having trouble answering right now. Please try again later." if lang == 'en' else "我暫時無法回答這個問題，請稍後再試。"
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            log_query_evaluation(user_msg, {"ai_content": ai_content, "rejected": False}, [], "", {}, [], execution_time, None, session_id, intent)
            
            return jsonify({
                "choices": [{"message": {"content": ai_content}}],
                "trails": [],
                "session_id": session_id,
                "intent": intent
            })
        
        # ========== 情況3: 路線推薦 ==========
        print(f"[{session_id}] 處理路線推薦")
        
        # 地點抽取
        regex_location_str = extract_location_phrases(user_msg)
        print(f"[DEBUG] Regex 片語: {regex_location_str if regex_location_str else '（無）'}")
        
        ai_locations = ai_extract_locations(user_msg)
        merged_locations = [x.strip() for x in ai_locations if isinstance(x, str) and x.strip()]
        extracted_location = '、'.join(merged_locations)
        print(f"[{session_id}] 提取到的地點: {extracted_location if extracted_location else '（無）'}")
        
        # 地理編碼和距離計算變數
        location_provided = False
        lowest_3_distance = []
        conn_distance = None
        
        if extracted_location:
            try:
                geocode_result = geocode.geocode_address(extracted_location, GCP_KEY)
                if geocode_result:
                    extracted_coord = (geocode_result['location']['lat'], geocode_result['location']['lng'])
                    
                    conn_distance = get_db_connection()
                    if conn_distance:
                        try:
                            with conn_distance.cursor(cursor_factory=RealDictCursor) as cur:
                                cur.execute("SELECT trail_id, geom_wkt_wgs84 FROM hiking_trails")
                                extracted_rows = cur.fetchall()
                                location_distance = {}
                                for row in extracted_rows:
                                    current_location = row['trail_id']
                                    current_coordinate_first, current_coordinate_last = geocode.extract_coordinate(
                                        row['geom_wkt_wgs84'], current_location
                                    )
                                    current_distance_first = geocode.geocode_distance(extracted_coord, current_coordinate_first)
                                    current_distance_last = geocode.geocode_distance(extracted_coord, current_coordinate_last)
                                    if current_distance_first < current_distance_last:
                                        location_distance[current_location] = current_distance_first
                                    else:
                                        location_distance[current_location] = current_distance_last
                                lowest_3_distance = sorted(location_distance.items(), key=lambda x: x[1])[:MAX_TRAIL_CARDS]
                                for tid, distance in lowest_3_distance:
                                    print(f"  [Shortest_Distance] • {tid} : {distance} m")
                                location_provided = True
                        except Exception as e:
                            print(f"SQL error (可能資料庫沒有 PostGIS 或欄位格式不符): {e}")
                        finally:
                            conn_distance.close()
            except Exception as e:
                print(f"地理編碼錯誤: {e}")
        else:
            print(f" [Geocode] • No Location Provided, Skipped.")
        
        # 查詢邏輯
        query_text, filters = extract_query_info(user_msg)
        print(f"[{session_id}] Filters: {filters}")
        
        nearest_requested = any(w in user_msg for w in ['附近','最近', '最短', '最近路線', '離我最近', 'nearest', 'closest'])
        randomize_mode = not nearest_requested
        
        print(f"[Geocode] nearest_requested = {nearest_requested}")
        print(f"[Geocode] location_provided = {location_provided}")
        
        # 如果有地點且 geocode 成功，用距離排序結果（不論是否明確說「最近」）
        if location_provided and not filters.get('region') and not filters.get('district') and nearest_requested:
            print(f"[Geocode] Recommendation Hijacked - 返回距離最近路線")
            selected_trails = []
            conn = get_db_connection()
            if conn and lowest_3_distance:
                try:
                    with conn.cursor(cursor_factory=RealDictCursor) as cur:
                        for tid, distance in lowest_3_distance:
                            query = sql.SQL(
                                """SELECT *,
                                ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                                ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str
                                FROM {} WHERE trail_id = {}"""
                            ).format(sql.Identifier(TABLE_NAME), sql.Literal(tid))
                            cur.execute(query)
                            rows = cur.fetchall()
                            for row in rows:
                                if row.get('geojson_str'):
                                    try:
                                        row['geojson'] = json.loads(row['geojson_str'])
                                    except:
                                        pass
                            rows_map = {str(row['trail_id']): row for row in rows}
                            if tid in rows_map:
                                selected_trails.append(rows_map[tid])
                except Exception as e:
                    print(f"SQL error: {e}")
                finally:
                    conn.close()
            
            if selected_trails:
                # 根據用戶需求決定返回幾條
                desired_count = determine_recommendation_count(user_msg, len(selected_trails))
                selected_trails = selected_trails[:desired_count]
                formatted_nearby = [format_trail_for_frontend(t, lang=lang) for t in selected_trails]
                
                nearby_prompt, nearby_user_prompt = create_recommendation_prompt(
                    formatted_nearby, user_msg, lang, filters=filters
                )
                nearby_messages = [
                    {'role': 'system', 'content': nearby_prompt},
                    {'role': 'user', 'content': nearby_user_prompt}
                ]
                nearby_ai_content = call_deepseek_api(nearby_messages, max_tokens=800, temperature=0.7)
                if not nearby_ai_content:
                    nearby_ai_content = f"以下是{extracted_location}附近的行山路線：" if lang == 'zh' else f"Here are hiking trails near {extracted_location}:"
                
                execution_time = (datetime.now() - start_time).total_seconds() * 1000
                log_query_evaluation(user_msg, {"ai_content": nearby_ai_content, "rejected": False}, formatted_nearby, extracted_location, filters, [], execution_time, None, session_id, intent)
                
                return jsonify({
                    "choices": [{"message": {"content": nearby_ai_content}}],
                    "trails": formatted_nearby,
                    "location_extracted": extracted_location,
                    "session_id": session_id,
                    "intent": intent,
                    "count": len(formatted_nearby)
                })
        
        # 先獲取更多候選路線（用於判斷可用數量）
        candidate_ids = vector_db.search(query_text, filters=filters, top_k=100, final_k=10, randomize=randomize_mode)
        print(f"[{session_id}] 候選路線 IDs: {candidate_ids}")
        
        # 獲取候選路線數據
        trails_data = []
        conn = get_db_connection()
        
        if candidate_ids and conn:
            try:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    query = sql.SQL(
                        """SELECT *,
                        ST_AsText(geom_wkt_wgs84) as geom_wkt_text,
                        ST_AsGeoJSON(geom_wkt_wgs84) as geojson_str
                        FROM {} WHERE trail_id = ANY(%s)"""
                    ).format(sql.Identifier(TABLE_NAME))
                    cur.execute(query, (candidate_ids,))
                    rows = cur.fetchall()
                    
                    for row in rows:
                        if row.get('geojson_str'):
                            try:
                                row['geojson'] = json.loads(row['geojson_str'])
                            except:
                                pass
                    
                    rows_map = {str(row['trail_id']): row for row in rows}
                    for tid in candidate_ids:
                        if tid in rows_map:
                            trails_data.append(rows_map[tid])
            except Exception as e:
                print(f"SQL error: {e}")
            finally:
                conn.close()
        
        # SQL fallback
        if not trails_data:
            print("向量搜尋無結果，使用 SQL fallback...")
            conn = get_db_connection()
            if conn:
                fallback_rows = sql_keyword_search(conn, user_msg, filters=filters, limit=10)
                if fallback_rows:
                    trails_data = fallback_rows
                conn.close()
        
        print(f"[{session_id}] 找到 {len(trails_data)} 條候選路線")
        
        if not trails_data:
            district_msg = ''
            if filters.get('district'):
                district_msg = f"（已搜尋「{filters.get('district')}」地區）"
            
            no_result_msg = {
                'en': "Sorry, no relevant trails found. Please try more specific criteria.",
                'zh': f"抱歉，找不到相關路線。{district_msg}請嘗試更具體的條件。"
            }
            no_result = no_result_msg.get(lang, no_result_msg['zh'])
            
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            log_query_evaluation(user_msg, {"ai_content": no_result, "rejected": False}, [], extracted_location, filters, candidate_ids, execution_time, None, session_id, intent)
            
            return jsonify({
                "choices": [{"message": {"content": no_result}}],
                "trails": [],
                "location_extracted": extracted_location,
                "session_id": session_id
            })
        
        # 計算評分並排序
        query_text_for_ranking, _ = extract_query_info(user_msg)
        expanded_query = expand_query_with_aliases(query_text_for_ranking)
        q_emb = encoder.encode([expanded_query]).astype('float32')
        
        for trail in trails_data:
            trail_text = f"{trail.get('trail_name_ch', '')} {trail.get('introduction_ch', '')} {trail.get('start_transport_ch', '')}"
            trail_emb = encoder.encode([trail_text]).astype('float32')
            similarity = np.dot(trail_emb, q_emb.T)[0][0]
            trail['_score'] = similarity
        
        trails_data.sort(key=lambda x: x.get('_score', 0), reverse=True)
        
        # 根據 max_hours 對 trails_data 做時間過濾
        max_hours = filters.get('max_hours')
        if max_hours is not None:
            filtered = []
            for row in trails_data:
                dur = row.get('duration_hours')
                try:
                    if dur is not None and str(dur).strip() != '':
                        if float(dur) <= max_hours + 0.1:
                            filtered.append(row)
                    else:
                        filtered.append(row)
                except Exception:
                    filtered.append(row)
            if filtered:
                print(f"[TimeFilter] 時間過濾：由 {len(trails_data)} → {len(filtered)} 條 (<= 約 {max_hours} 小時)")
                trails_data = filtered
            else:
                print(f"[TimeFilter] 沒有路線符合 {max_hours} 小時內，保留原有結果")
        
        # 決定推薦數量
        recommended_count = determine_recommendation_count(user_msg, len(trails_data))
        selected_trails = trails_data[:recommended_count]
        formatted_trails = [format_trail_for_frontend(t, lang=lang) for t in selected_trails]
        
        print(f"[{session_id}] 最終推薦 {len(formatted_trails)} 條路線")
        
        # 創建推薦 prompt
        rag_prompt, user_prompt = create_recommendation_prompt(formatted_trails, user_msg, lang, filters=filters)
        
        messages = [
            {'role': 'system', 'content': rag_prompt},
            {'role': 'user', 'content': user_prompt}
        ]
        
        ai_content = call_deepseek_api(messages, max_tokens=1500, temperature=0.7)
        if not ai_content:
            ai_content = "AI service temporarily unavailable." if lang == 'en' else "AI 服務暫時不可用。"
        
        execution_time = (datetime.now() - start_time).total_seconds() * 1000
        log_query_evaluation(user_msg, {"ai_content": ai_content, "rejected": False}, formatted_trails, extracted_location, filters, candidate_ids, execution_time, None, session_id, intent)
        
        return jsonify({
            "choices": [{"message": {"content": ai_content}}],
            "trails": formatted_trails,
            "location_extracted": extracted_location,
            "session_id": session_id,
            "intent": intent,
            "count": len(formatted_trails)
        })
        
    except Exception as e:
        print(f"recommend error: {e}")
        import traceback
        traceback.print_exc()
        
        error_msg = {
            'en': "Sorry, an error occurred. Please try again later.",
            'zh': "抱歉，處理時發生錯誤，請稍後再試。"
        }
        lang = detect_language(user_msg) if 'user_msg' in locals() else 'zh'
        
        return jsonify({
            "choices": [{"message": {"content": error_msg.get(lang, error_msg['zh'])}}],
            "trails": [],
            "session_id": session_id
        })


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
    """Get evaluation statistics from logs"""
    if not os.path.exists(EVAL_LOG_FILE):
        return jsonify({"error": "No evaluation logs found", "total_queries": 0})
    
    stats = {
        "total_queries": 0,
        "queries_by_intent": {},
        "queries_by_language": {},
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
                    
                    intent = entry.get("intent", "unknown")
                    stats["queries_by_intent"][intent] = stats["queries_by_intent"].get(intent, 0) + 1
                    
                    lang = entry["query"]["language"]
                    stats["queries_by_language"][lang] = stats["queries_by_language"].get(lang, 0) + 1
                    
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
    print("=" * 60)
    print("AI Hybrid Search API Server running on port 5000")
    print(f"最大卡片數量限制: {MAX_TRAIL_CARDS} 張")
    print("行山相關性判斷採用雙層架構:")
    print("  - 第一層: 快速關鍵詞過濾（毫秒級）")
    print("  - 第二層: AI 智能判斷（約1-2秒，僅在不確定時觸發）")
    print("支援的意圖類型:")
    print("  - recommendation: 路線推薦（動態返回 1-3 張卡片）")
    print("  - general: 一般行山問題（直接回答，無卡片）")
    print("  - specific_trail: 具體路線查詢（返回詳細資訊和卡片）")
    print("  - specific_trail_with_question: 具體路線 + 問題（回答問題 + 顯示卡片）")
    print("=" * 60)
    print(f"Evaluation logs will be saved to: {EVAL_LOG_FILE}")
    app.run(host='127.0.0.1', port=5000, debug=True)