<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');

// 處理預檢請求
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    exit(0);
}

// 只允許 POST
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['error' => 'Method not allowed']);
    exit;
}

// 讀取前端傳來的訊息
$input = json_decode(file_get_contents('php://input'), true);

if (!isset($input['message']) || trim($input['message']) === '') {
    http_response_code(400);
    echo json_encode(['error' => 'Message is required']);
    exit;
}

// 直接把用戶問題轉發給你剛剛啟動的 Python RAG API
$python_api_url = 'http://127.0.0.1:5000/api/recommend';

$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, $python_api_url);
curl_setopt($ch, CURLOPT_POST, true);
curl_setopt($ch, CURLOPT_POSTFIELDS, json_encode(['message' => $input['message']]));
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_HTTPHEADER, ['Content-Type: application/json']);
curl_setopt($ch, CURLOPT_TIMEOUT, 60);           // 避免卡太久
curl_setopt($ch, CURLOPT_CONNECTTIMEOUT, 10);

$response = curl_exec($ch);
$http_code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
curl_close($ch);

// 如果 Python API 出問題，就給個友善提示
if ($http_code !== 200 || $response === false) {
    http_response_code(500);
    echo json_encode([
        'choices' => [[
            'message' => ['content' => 'AI 正在思考中…請確保 python app.py 正在運行！']
        ]]
    ]);
    exit;
}

// 直接把 Python 的回應原封不動傳給前端
echo $response;
?>