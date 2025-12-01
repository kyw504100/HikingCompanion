# How to Run?

Make sure you have Node.js installed.  `npm install`

Then run with `npm run dev` at the command prompt within the root directory.

# 運行server
python app.py

# 創建新 venv（用 Python 3.12）
python -m venv venv

# 激活
venv\Scripts\activate  # Windows

# 升級 pip
python -m pip install --upgrade pip

# requirements.txt（Python 3.12 + Windows 100% 成功）
pandas==2.2.3
numpy==1.26.4
faiss-cpu==1.8.0
sentence-transformers==3.1.1
flask==3.0.3
flask-cors==5.0.0
requests==2.32.3
pandas
pickle-mixin
tqdm



建立數據庫（有就不用建立）
python build_vector_db.py