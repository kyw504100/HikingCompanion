let enterPress = document.getElementById("userInput");
enterPress.addEventListener("keypress", function(event) {
    if (event.key === "Enter") {
        event.preventDefault();
        document.getElementById("sendButton").click();
    }
});

async function sendMessage() {
    const input = document.getElementById("userInput").value;
    const responseDiv = document.getElementById("response");

    if (!input) {
        responseDiv.innerHTML = "Please enter a message.";
        return;
    }

    responseDiv.innerHTML = '<div role="status" class="max-w-sm animate-pulse"><div class="h-2.5 bg-gray-200 rounded-full dark:bg-gray-700 w-48 mb-4"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[360px] mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[330px] mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[300px] mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[360px]"></div><span class="sr-only">Loading...</span></div>';

    const cardsContainer = document.getElementById('trail-cards');
    if (cardsContainer) cardsContainer.innerHTML = '';

    // 清空舊地圖
    document.querySelectorAll('.card-map').forEach(el => el.innerHTML = '');

    try {
        // 優先嘗試RAG後端（增強版）
        let data;
        try {
            const ragResponse = await fetch("http://127.0.0.1:5000/api/recommend", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: input })
            });
            data = await ragResponse.json();
            console.log("RAG API 回應:", data);
        } catch (ragError) {
            console.log("RAG後端不可用，使用Node.js後端");
            // 後備：使用Node.js後端（V3模式）
            const nodeResponse = await fetch("http://localhost:3001/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: input })
            });
            data = await nodeResponse.json();
            console.log("Node.js API 回應:", data);
        }

        const markdownText = data.choices?.[0]?.message?.content || "No response received.";
        console.log("AI 原始生成文本:", markdownText);
        let check_related = markdownText.includes("此聊天只適用於詢問行山相關的問題") || 
                            markdownText.includes("This chat is only for hiking-related questions") || 
                            markdownText.includes("only for hiking") || 
                            markdownText.includes("hiking-related");
        
        if(check_related){
            responseDiv.innerHTML = markdownText;
        }
        else{

            // 解析路線資料並創建卡片（V3模式）
            let trails = [];
            if (data.trails && Array.isArray(data.trails) && data.trails.length > 0) {
                // RAG模式：使用真實數據
                trails = data.trails;
                console.log("使用RAG真實數據:", trails);
            } else {
                // V3模式：解析AI回應
                trails = parseTrailData(markdownText);
                console.log("使用V3解析模式:", trails);
            }
            
            if (trails.length > 0) {
                createTrailCards(trails);
                
                // 提取AI的開場回應（V3模式）
                const introMatch = markdownText.match(/^([\s\S]*?)(?=\n\s*---\s*\n|\n\s*###|\n\s*\*\*\d+\.|\n\s*\d+\.)/);
                const introText = introMatch ? introMatch[1].trim() : '';
                
                responseDiv.innerHTML = `
                    ${introText ? `<p style="margin-bottom: 20px;">${introText}</p>` : ''}
                    <h3>為你推薦以下行山路線：</h3>
                `;
                
                // 提取和顯示行山小貼士（V3模式）
                let tipsMatch = markdownText.match(/### \*\*.*?行山小貼士\*\*([\s\S]*?)(?=\n\n|有問題|希望|需要|$)/);
                if (!tipsMatch) {
                    tipsMatch = markdownText.match(/### 行山小貼士([\s\S]*?)(?=\n\n|有問題|希望|需要|$)/);
                }
                if (!tipsMatch) {
                    tipsMatch = markdownText.match(/行山小貼士([\s\S]*?)(?=\n\n|有問題|希望|需要|慢慢行|$)/);
                }
                if (!tipsMatch) {
                    tipsMatch = markdownText.match(/\*\*行山小貼士\*\*([\s\S]*?)(?=\n\n|有問題|希望|需要|慢慢行|$)/);
                }
                if (tipsMatch) {
                    const tipsDiv = document.createElement('div');
                    tipsDiv.innerHTML = `
                        <div style="margin-top: 30px; padding: 20px; background: #f8f9fa; border-radius: 10px; border-left: 4px solid #d9534f;">
                            <h4 style="color: #d9534f; margin-bottom: 15px;">🏞️ 行山小貼士</h4>
                            ${marked.parse(tipsMatch[1].trim())}
                        </div>
                    `;
                    cardsContainer.appendChild(tipsDiv);
                }
            } else {
                // 如果解析失敗，顯示原始內容但隱藏地圖
                responseDiv.innerHTML = marked.parse(markdownText);
                document.querySelectorAll('.map').forEach(map => {
                    map.style.display = 'none';
                });
            }
        }
        

    } catch (error) {
        responseDiv.innerHTML = "Error: " + error.message;
        console.error(error);
    }
}