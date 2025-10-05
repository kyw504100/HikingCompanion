async function sendMessage() {
    const input = document.getElementById("userInput").value;
    const responseDiv = document.getElementById("response");

    //如果input是空白，就show "Please enter a message"，otherwise show "Loading..."
    //********** .innerHTML就是以JavaScript的形式，去print東西上去
    if(!input){
        responseDiv.innerHTML = "Please enter a message.";
        return;
    }
    responseDiv.innerHTML = "Loading...";
    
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

        const response = await fetch("https://openrouter.ai/api/v1/chat/completions", {
            method: "POST",
            headers: {
                //Authorization是輸入你將要用的API Key
                Authorization: "Bearer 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",

                //"HTTP-Referer": "<YOUR_SITE_URL>", // Optional. Site URL for rankings on openrouter.ai.
                //"X-Title": "<YOUR_SITE_NAME>", // Optional. Site title for rankings on openrouter.ai.
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                model: "deepseek/deepseek-chat-v3.1:free",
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
            responseDiv.innerHTML = "<h3>為你推薦以下行山路線：</h3>";
            
            // 提取和顯示行山小貼士
            let tipsMatch = markdownText.match(/### \*\*.*?行山小貼士\*\*([\s\S]*?)(?=\n\n|有問題|希望|$)/);
            if (!tipsMatch) {
                tipsMatch = markdownText.match(/### 行山小貼士([\s\S]*?)(?=\n\n|有問題|希望|$)/);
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

function parseTrailData(markdownText) {
    const trails = [];
    console.log('原始文本:', markdownText);
    
    // 嘗試多種格式分割
    let sections = markdownText.split(/### \*\*\d+\. /);
    
    // 如果第一種格式沒有結果，嘗試第二種格式
    if (sections.length <= 1) {
        sections = markdownText.split(/### \d+\. /);
    }
    
    // 如果還是沒有結果，嘗試第三種格式（純數字格式）
    if (sections.length <= 1) {
        sections = markdownText.split(/\n(?=\d+\. )/);
    }
    
    for (let i = 1; i < sections.length && i <= 3; i++) {
        const section = sections[i];
        const trail = {};
        console.log(`處理第${i}段:`, section);
        
        // 提取路線名稱和起點
        const titleMatch = section.match(/^([^(]+)\s*\(起點:\s*([^)]+)\)/);
        if (titleMatch) {
            trail.name = titleMatch[1].trim();
            trail.startPoint = titleMatch[2].trim();
        }
        
        // 按行分割並提取資訊
        const lines = section.split('\n');
        lines.forEach(line => {
            if (line.includes('難度') && line.includes('﹕')) {
                const parts = line.split('﹕');
                if (parts.length > 1) {
                    trail.difficulty = parts[1].trim();
                }
            } else if (line.includes('路線') && line.includes('﹕') && line.includes('→')) {
                const parts = line.split('﹕');
                if (parts.length > 1) {
                    trail.route = parts[1].trim();
                }
            } else if (line.includes('長度') && line.includes('﹕')) {
                const parts = line.split('﹕');
                if (parts.length > 1) {
                    trail.length = parts[1].trim();
                }
            } else if (line.includes('交通') && line.includes('﹕')) {
                const parts = line.split('﹕');
                if (parts.length > 1) {
                    trail.transport = parts[1].trim();
                }
            } else if (line.includes('特色') && line.includes('﹕')) {
                const parts = line.split('﹕');
                if (parts.length > 1) {
                    trail.features = parts[1].trim();
                }
            }
        });
        
        console.log('解析結果:', trail);
        
        if (trail.name) {
            trails.push(trail);
        }
    }
    
    console.log('最終trails:', trails);
    return trails;
}

function createTrailCards(trails) {
    const cardsContainer = document.getElementById('trail-cards');
    cardsContainer.innerHTML = '';
    
    trails.forEach((trail, index) => {
        const card = document.createElement('div');
        card.className = 'trail-card';
        card.innerHTML = `
            <div class="card-title">${trail.name}</div>
            <div class="card-basic-info">
                <span><strong>難度:</strong> ${trail.difficulty || '未知'}</span>
                <span><strong>起點:</strong> ${trail.startPoint || '未知'}</span>
            </div>
            <div class="click-hint">點擊查看詳細資料</div>
            <div class="card-details">
                ${trail.route ? `<p><strong>路線:</strong> ${trail.route}</p>` : ''}
                ${trail.length ? `<p><strong>長度＆時長:</strong> ${trail.length}</p>` : ''}
                ${trail.transport ? `<p><strong>交通:</strong> ${trail.transport}</p>` : ''}
                ${trail.features ? `<p><strong>特色:</strong> ${trail.features}</p>` : ''}
                <div class="card-map" id="cardMap${index + 1}" onclick="event.stopPropagation();"></div>
            </div>
        `;
        
        card.addEventListener('click', (event) => {
            if (!event.target.closest('.card-map')) {
                toggleCard(card, trail.startPoint);
            }
        });
        
        cardsContainer.appendChild(card);
    });
}

function toggleCard(card, startPoint) {
    const isExpanded = card.classList.contains('expanded');
    
    document.querySelectorAll('.trail-card').forEach(c => {
        c.classList.remove('expanded');
    });
    
    if (!isExpanded) {
        card.classList.add('expanded');
        const mapElement = card.querySelector('.card-map');
        setTimeout(() => {
            initCardMap(mapElement, startPoint);
        }, 300);
    }
}

async function initCardMap(mapElement, startPoint) {
    if (!mapElement || !startPoint) return;
    
    const { Map } = await google.maps.importLibrary("maps");
    const { Geocoder } = await google.maps.importLibrary("geocoding");
    const geocoder = new Geocoder();
    
    const hkCenter = { lat: 22.3193, lng: 114.1694 };
    
    const map = new Map(mapElement, {
        center: hkCenter,
        zoom: 12,
    });
    
    // 處理模糊起點
    let searchAddress = startPoint;
    if (startPoint.includes('附近') || startPoint.includes('乘車') || startPoint.includes('步行')) {
        // 如果起點太模糊，只顯示香港中心
        map.setCenter(hkCenter);
        return;
    }
    
    geocoder.geocode({ address: searchAddress + ", 香港" }, (results, status) => {
        if (status === "OK" && results[0]) {
            const position = results[0].geometry.location;
            map.setCenter(position);
            
            new google.maps.Marker({
                map: map,
                position: position,
                title: startPoint
            });
        } else {
            // 如果地址解析失敗，顯示香港中心
            map.setCenter(hkCenter);
        }
    });
}