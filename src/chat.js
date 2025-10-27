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
        //以下try入面的內容，是直接採用fetch code provided from API provider (copy typescript)

        const response = await fetch("https://api.deepseek.com/chat/completions", {
            method: "POST",
            headers: {
                //Authorization是輸入你將要用的API Key
                Authorization: "Bearer sk-53eb9b352ef94e70aefaf6cddc66efd8",

                //"HTTP-Referer": "<YOUR_SITE_URL>", // Optional. Site URL for rankings on openrouter.ai.
                //"X-Title": "<YOUR_SITE_NAME>", // Optional. Site title for rankings on openrouter.ai.
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                model: "deepseek-chat",
                messages: [
                    {
                        role: "user",
                        content: input
                    },
                    {
                        role: "system",
                        content: systemPrompt
                    }
                ]
                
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