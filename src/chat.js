async function sendMessage() {
    const input = document.getElementById("userInput").value;
    const responseDiv = document.getElementById("response");

    //如果input是空白，就show "Please enter a message"，otherwise show "Loading..."
    //********** .innerHTML就是以JavaScript的形式，去print東西上去
    if(!input){
        responseDiv.innerHTML = "Please enter a message.";
        return;
    }
    responseDiv.innerHTML = '<div role="status" class="max-w-sm animate-pulse"><div class="h-2.5 bg-gray-200 rounded-full dark:bg-gray-700 w-48 mb-4"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[360px] mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[330px] mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[300px] mb-2.5"></div><div class="h-2 bg-gray-200 rounded-full dark:bg-gray-700 max-w-[360px]"></div><span class="sr-only">Loading...</span></div>';
    
    const cardsContainer = document.getElementById('trail-cards');
    if (cardsContainer) {
        cardsContainer.innerHTML = '';
    }

    if(typeof clearMaps === 'function'){
        clearMaps();
    }else{
        document.querySelectorAll('.map').forEach(mapEl=>{
            mapEl.innerHTML="";
        });
    }

    try{

        // systemPrompt 已移到 PHP 後端
        //以下try入面的內容，是直接採用fetch code provided from API provider (copy typescript)

        const response = await fetch("http://localhost:3001/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                message: input
            }),
        });
        //data是用來展示data是怎樣get的，以json的形式去看入面的格式是怎樣
        const data = await response.json();
        console.log(data);

        //**********創建一個叫"markdownText"的variable用來store AI gen出來的答覆，而想要這個答覆
        // ? 是為了讓你可以safely access to data without error, 如有error，就跳去catch的部分
        // 首先就要將上面fetch的東西，用"response"去store住
        // 之後將"response" json format化，store入"data"
        // 而現在data已是一個json，而AI gen出來的回覆，就在data json入面的"choices"這個只有1 length的Array入面，所以--->data.choices?.[0]?
        //而這個[0]入面的"message"有"content"，回覆就在"content"入面，所以---> markdownText = data.choices?.[0]?.message?.content || "No response received"

        const markdownText = data.choices?.[0]?.message?.content || "No response received.";
        
        // 解析路線資料並創建卡片
        const trails = parseTrailData(markdownText);
        if (trails.length > 0) {
            createTrailCards(trails);
            
            // 提取AI的開場回應
            const introMatch = markdownText.match(/^([\s\S]*?)(?=\n\s*---\s*\n|\n\s*###|\n\s*\*\*\d+\.|\n\s*\d+\.)/);
            const introText = introMatch ? introMatch[1].trim() : '';
            
            responseDiv.innerHTML = `
                ${introText ? `<p style="margin-bottom: 20px;">${introText}</p>` : ''}
                <h3>為你推薦以下行山路線：</h3>
            `;
            
            // 提取和顯示行山小貼士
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
                const cardsContainer = document.getElementById('trail-cards');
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

        initMap();



    }catch(error){
        responseDiv.innerHTML = "Error: " + error.message;
    }
}