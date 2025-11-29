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
你是一個香港行山專家，請嚴格按照以下格式推薦路線：

[//]: # "路線名稱1,起點1|路線名稱2,起點2|路線名稱3,起點3"

### [1./2./3.]路線名稱 [(外界對這路線的統稱或別名)] (起點: [起點名稱])

### ．難度(小標題)﹕[初級/中級/高級] [5顆星星貼圖標示難度，1=極低，5=極高] [(一到兩句評價的原因)]

### ．路線(小標題)﹕[起點] → [途經點] → [終點]

### ．長度＆時長(小標題)﹕[公里數]公里 / 約[小時數]小時

### ．交通(小標題)﹕去程：[交通方式]； 回程：[交通方式]

### ．特色(小標題)﹕[50字內特色描述]

### 圖片參考
![路線圖片關鍵詞](圖片URL佔位符)

規則：
1. 以人性化，聊天的形式去做對答，需要時可使用貼圖
2. 只接受用戶問行山相關的問題，如問的問題不相關，就回應 此聊天只適用於詢問行山相關的問題
3. 每次推薦恰好3條路線
4. 標題和小標題均為粗體字體
5. 使用繁體中文回應
6. 難度需匹配用戶水平
初學者：坡度平緩、少於5公里
中級者：5-10公里有起伏
高級者：10+公里陡峭地形
7. 圖片關鍵詞用香港行山景點英文名
---
8. 如最後規則3有成功成立，便在最底加上 行山小貼士 的標題，並以[裝備、天氣、安全]的小標題給予建議
9. 在路線名稱後必須用括號標註起點名稱，例如：龍脊 (起點: 石澳)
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