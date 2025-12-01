# build_vector_db.py（FAISS 版，直接貼進去）
import pandas as pd
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import pickle
import os

print("正在讀取 CSV...")
df = pd.read_csv('converted_data_fixed - Copy.csv', encoding='utf-8-sig')
df = df[df['OBJECTID'] > 0].copy()

df['document'] = (
    "路線名稱: " + df['Trail_name_Ch'].fillna('') + " | " +
    "難度: " + df['Difficult_Ch'].fillna('') + " | " +
    "地區: " + df['Region_Ch'].fillna('') + " | " +
    "介紹: " + df['introduction_Ch'].fillna('') + " | " +
    "交通: " + df['start_transport_Ch'].fillna('') + df['end_transport_Ch'].fillna('')
)

print("正在生成向量（第一次會下載模型，約 5 分鐘）...")
model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
embeddings = model.encode(df['document'].tolist(), show_progress_bar=True)
embeddings = np.array(embeddings).astype('float32')

# 正規化用於 cosine 相似度
faiss.normalize_L2(embeddings)

# 建立索引
index = faiss.IndexFlatIP(embeddings.shape[1])
index.add(embeddings)

# 儲存
os.makedirs('faiss_db', exist_ok=True)
faiss.write_index(index, 'faiss_db/index.faiss')
df.to_pickle('faiss_db/metadata.pkl')

print(f"成功！已將 {len(df)} 條路線存入 FAISS 向量資料庫")