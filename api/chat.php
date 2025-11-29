<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

// 處理預檢請求
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    exit(0);
}

// 只允許POST請求
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['error' => 'Method not allowed']);
    exit;
}

// 獲取請求數據
$input = json_decode(file_get_contents('php://input'), true);

if (!isset($input['message'])) {
    http_response_code(400);
    echo json_encode(['error' => 'Message is required']);
    exit;
}

// DeepSeek API配置 - 將你的API key放在這裡
$apiKey = 'sk-53eb9b352ef94e70aefaf6cddc66efd8';
$apiUrl = 'https://api.deepseek.com/chat/completions';

$systemPrompt = '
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
';

// 準備API請求數據
$requestData = [
    'model' => 'deepseek-chat',
    'messages' => [
        [
            'role' => 'user',
            'content' => $input['message']
        ],
        [
            'role' => 'system',
            'content' => $systemPrompt
        ]
    ]
];

// 發送請求到DeepSeek API
$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, $apiUrl);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode($requestData));
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, [
    'Content-Type: application/json',
    'Authorization: Bearer ' . $apiKey
]);

$response = curl_exec($ch);
$httpCode = curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);

// 檢查請求是否成功
if ($httpCode !== 200) {
    http_response_code(500);
    echo json_encode(['error' => 'API request failed']);
    exit;
}

// 返回API回應
echo $response;
?>