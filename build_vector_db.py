#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import pickle
import os

print("正在讀取 CSV...")
df = pd.read_csv('converted_data_fixed - Copy.csv', encoding='utf-8-sig')
df = df[df['OBJECTID'] > 0].copy()
df = df.reset_index(drop=True)

# 把所有欄位名轉成小寫，統一和 PostgreSQL 對齊
df.columns = [c.lower() for c in df.columns]

print("正在組合每條路線的完整文字內容（document）...")

df['document'] = (
    "路線中文名稱: " + df['trail_name_ch'].fillna('').astype(str) + " | " +
    "路線英文名稱: " + df['trail_name_en'].fillna('').astype(str) + " | " +
    "段數: " + df['section_no'].astype(str) + " | " +
    "類型: " + df['type_ch'].fillna('').astype(str) + " | " +
    "地區: " + df['region_ch'].fillna('').astype(str) + " | " +
    "難度: " + df['difficult_ch'].fillna('').astype(str) + " | " +
    "長度: " + df['length_m'].astype(str) + " 米 | " +
    "需時: " + df['duration_hours'].astype(str) + " 小時 | " +
    "中文介紹: " + df['introduction_ch'].fillna('').astype(str) + " | " +
    "英文介紹: " + df['introduction_en'].fillna('').astype(str) + " | " +
    "起點交通: " + df['start_transport_ch'].fillna('').astype(str) + " | " +
    "起點交通(英文): " + df['start_transport_en'].fillna('').astype(str) + " | " +
    "終點交通: " + df['end_transport_ch'].fillna('').astype(str) + " | " +
    "終點交通(英文): " + df['end_transport_en'].fillna('').astype(str)
)

print(f"共有 {len(df)} 條路線，將開始生成向量...")
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

print("正在生成 embeddings（第一次會自動下載模型，請稍等）...")
embeddings = model.encode(
    df['document'].tolist(),
    batch_size=32,
    show_progress_bar=True,
    normalize_embeddings=True
)

embeddings = np.array(embeddings).astype('float32')

dimension = embeddings.shape[1]
index = faiss.IndexFlatIP(dimension)
index.add(embeddings)

os.makedirs('faiss_db', exist_ok=True)
faiss.write_index(index, 'faiss_db/index.faiss')

metadata_to_save = df[[
    'objectid', 'trail_id', 'section_no',
    'name_ch', 'trail_name_ch', 'name_en', 'trail_name_en',
    'type_ch', 'type_en', 'region_ch', 'region_en',
    'difficult_ch', 'difficult_en',
    'length_m', 'duration_hours',
    'introduction_ch', 'introduction_en',
    'start_transport_ch', 'start_transport_en',
    'end_transport_ch', 'end_transport_en',
    'source_url',
    'starting_image_path', 'ending_image_path', 'alighting_image_path', 'boarding_point'
]].copy()

metadata_to_save['document'] = df['document']
metadata_to_save.to_pickle('faiss_db/metadata.pkl')

print(f"完成！已將 {len(df)} 條路線存入 FAISS 向量資料庫")
print(" - 索引檔案：faiss_db/index.faiss")
print(" - 元資料檔案：faiss_db/metadata.pkl")