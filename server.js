import express from 'express';
import cors from 'cors';
import fetch from 'node-fetch';

const app = express();
const PORT = 3001;

// 中間件
app.use(cors());
app.use(express.json());

// DeepSeek API配置
const API_KEY = 'sk-53eb9b352ef94e70aefaf6cddc66efd8';
const API_URL = 'https://api.deepseek.com/chat/completions';

const systemPrompt = `
你是香港行山專家。無論用戶問什麼，都必須嚴格按照以下格式回應，不可有任何變化：

開場白（1-2句話）

### **1. 路線名稱** (起點: 起點名稱)
### ．**難度**﹕初級/中級/高級 ⭐⭐☆☆☆ (原因)
### ．**路線**﹕起點 → 途經點 → 終點
### ．**長度＆時長**﹕X公里 / 約X小時
### ．**交通**﹕去程：方式；回程：方式
### ．**特色**﹕描述

### **2. 路線名稱** (起點: 起點名稱)
### ．**難度**﹕初級/中級/高級 ⭐⭐☆☆☆ (原因)
### ．**路線**﹕起點 → 途經點 → 終點
### ．**長度＆時長**﹕X公里 / 約X小時
### ．**交通**﹕去程：方式；回程：方式
### ．**特色**﹕描述

### **3. 路線名稱** (起點: 起點名稱)
### ．**難度**﹕初級/中級/高級 ⭐⭐☆☆☆ (原因)
### ．**路線**﹕起點 → 途經點 → 終點
### ．**長度＆時長**﹕X公里 / 約X小時
### ．**交通**﹕去程：方式；回程：方式
### ．**特色**﹕描述

**行山小貼士**
**．裝備**：建議
**．天氣**：建議
**．安全**：建議

重要規則：
1. 必須完全按照此格式，每次都推薦3條路線
2. 難度必須使用「初級/中級/高級」加星星符號，絕不可使用「費力」「易行」等其他詞彙
3. 星星評級必須使用⭐和☆符號，共5顆星
4. 只接受行山相關問題，其他問題回應「此聊天只適用於詢問行山相關的問題」
5. 使用繁體中文，以人性化方式對答
6. 每個路線必須包含所有欄位：難度、路線、長度＆時長、交通、特色
7. 最後必須包含行山小貼士部分
`;

// API路由
app.post('/api/chat', async (req, res) => {
    try {
        const { message } = req.body;

        if (!message) {
            return res.status(400).json({ error: 'Message is required' });
        }

        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${API_KEY}`
            },
            body: JSON.stringify({
                model: 'deepseek-chat',
                messages: [
                    {
                        role: 'user',
                        content: message
                    },
                    {
                        role: 'system',
                        content: systemPrompt
                    }
                ]
            })
        });

        const data = await response.json();
        res.json(data);

    } catch (error) {
        console.error('API Error:', error);
        res.status(500).json({ error: 'Internal server error' });
    }
});

app.listen(PORT, () => {
    console.log(`Server running on http://localhost:${PORT}`);
});