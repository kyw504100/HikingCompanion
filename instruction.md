# How to Run? (Make sure you have Python 3.12 installed in you Computer)

1. Open 2 termals, 1 for frontend, 1 for backend

2. Go to the Backend Terminal 
    2.1 --> Make sure your pip is updated(for first time/everytime).  `python -m pip install --upgrade pip`
    2.2 --> Download required packages(for first time/everytime). `pip install -r requirements.txt`
    2.3 --> Create a Virtual Environment(for first time). `python -m venv venv`
    2.4 --> Activate the Virtual Environment. `venv\Scripts\activate`
    2.5 --> Create the database. `python build_vector_db.py`
    2.6 --> Run the backend. `python app.py`

3. Go to the Frontend Terminal    
    3.1 --> Make sure you have Node.js installed.  `npm install`
    3.2 --> Then run with `npm run dev` at the command prompt within the root directory.
