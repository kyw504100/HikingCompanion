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
        const response = await fetch("http://localhost:3001/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: input })
        });

        const data = await response.json();
        console.log("API 回應:", data);

        // 關鍵修正：優先使用後端傳回的真實 trails（含 geom_wkt）
        let trails = [];
        if (data.trails && Array.isArray(data.trails) && data.trails.length > 0) {
            trails = data.trails;
            console.log("使用後端傳回的真實資料（含 geom_wkt）", trails);
        } else {
            // 後備：解析 AI 文字回覆
            const markdownText = data.choices?.[0]?.message?.content || "";
            trails = parseTrailData(markdownText);
        }

        console.log("最終傳給卡片的 trails:", trails);

        // 顯示開場白
        const content = data.choices?.[0]?.message?.content || "";
        const introMatch = content.match(/^([\s\S]*?)(?=\n### |\n\*\*\d|\n\d|\n---|$)/);
        const introText = introMatch ? introMatch[1].trim() : '';
        responseDiv.innerHTML = introText 
            ? `<p style="margin-bottom: 20px;">${introText}</p><h3>為你推薦以下行山路線：</h3>`
            : '<h3>為你推薦以下行山路線：</h3>';

        // 一定要傳 trails 進去！
        createTrailCards(trails);

        // 小貼士
        const tipsMatch = content.match(/行山小貼士[\s\S]*?$/);
        if (tipsMatch) {
            const tipsDiv = document.createElement('div');
            tipsDiv.innerHTML = `<div style="margin-top: 30px; padding: 20px; background: #f0f8ff; border-radius: 10px; border-left: 4px solid #1890ff;">
                <h4 style="color: #1890ff; margin-bottom: 15px;">行山小貼士</h4>
                ${marked.parse(tipsMatch[0])}
            </div>`;
            cardsContainer.appendChild(tipsDiv);
        }

    } catch (error) {
        responseDiv.innerHTML = "Error: " + error.message;
        console.error(error);
    }
}