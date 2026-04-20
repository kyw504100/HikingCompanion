let enterPress = document.getElementById("userInput");
let conversationHistory = [];

let typingTimeout = null;
let previewDiv = null;

// ── Weather Block Switch ──────────────────────────────────────────
// Set to true to simulate severe weather (uses fake data from warnsum.json)
// Set to false for normal operation
const FORCE_WEATHER_BLOCK = false;

// Fake warning picked from warnsum.json (used when FORCE_WEATHER_BLOCK = true)
const FAKE_WARNING = { name: 'Rainstorm Warning Signal', nameZh: '暴雨警告信號', type: 'Red', code: 'WRAINR' };
// ─────────────────────────────────────────────────────────────────

// 創建思考雲的函數
function createThoughtCloud(text) {
    const thoughtCloud = document.createElement('div');
    thoughtCloud.id = "thoughtCloud";
    thoughtCloud.className = "thought-cloud-container";
    
    thoughtCloud.innerHTML = `
        <div class="thought-cloud">
            <div class="thought-cloud-bubble">
                <div class="thought-cloud-text">${escapeHtml(text)}</div>
            </div>
            <div class="thought-dots">
                <div class="thought-dot"></div>
                <div class="thought-dot"></div>
                <div class="thought-dot"></div>
            </div>
        </div>
    `;
    
    return thoughtCloud;
}

// 更新思考雲的內容
function updateThoughtCloud(text) {
    const existingCloud = document.getElementById("thoughtCloud");
    const chatMessages = document.getElementById("chatMessages");
    
    if (text && text.trim()) {
        if (existingCloud) {
            const textElement = existingCloud.querySelector('.thought-cloud-text');
            if (textElement) {
                textElement.textContent = text;
            }
            const dots = existingCloud.querySelector('.thought-dots');
            if (dots) {
                dots.style.opacity = '1';
            }
        } else {
            const thoughtCloud = createThoughtCloud(text);
            chatMessages.appendChild(thoughtCloud);
            scrollToBottom();
        }
    } else {
        if (existingCloud) {
            existingCloud.remove();
        }
    }
}

// 移除思考雲
function removeThoughtCloud() {
    const thoughtCloud = document.getElementById("thoughtCloud");
    if (thoughtCloud) {
        thoughtCloud.remove();
    }
}

// 從用戶專屬的 localStorage 加載歷史記錄
function loadHistory() {
    try {
        conversationHistory = getUserChatHistory();
        console.log('已加載歷史記錄:', conversationHistory.length, '條消息');
        restoreConversation();
    } catch (e) {
        console.error('加載歷史記錄失敗:', e);
    }
}

// 保存歷史記錄到用戶專屬的 localStorage
function saveHistory() {
    try {
        saveUserChatHistory(conversationHistory);
        console.log('已保存歷史記錄');
    } catch (e) {
        console.error('保存歷史記錄失敗:', e);
    }
}

// 恢復對話界面
function restoreConversation() {
    const chatMessages = document.getElementById("chatMessages");
    const welcomeScreen = document.getElementById("welcomeScreen");
    
    if (conversationHistory.length === 0) return;
    
    conversationHistory.forEach(msg => {
        if (msg.role === 'user') {
            const userMessage = document.createElement('div');
            userMessage.className = "message message-user";
            userMessage.innerHTML = `<div class="message-bubble">${escapeHtml(msg.content)}</div>`;
            chatMessages.appendChild(userMessage);
        } else if (msg.role === 'assistant') {
            if (msg.trails && msg.trails.length > 0) {
                if (msg.introText) {
                    const aiMessage = document.createElement('div');
                    aiMessage.className = "message message-ai";
                    aiMessage.innerHTML = `
                        <div class="message-bubble">
                            <div style="margin-bottom: 15px;">${marked.parse(msg.introText)}</div>
                            <p style="font-weight: 600; margin-bottom: 10px;">${window.i18n ? window.i18n.t('chat.recommend_title') : '為你推薦以下行山路線：'}</p>
                        </div>
                    `;
                    chatMessages.appendChild(aiMessage);
                }
                
                const cardsContainer = document.createElement('div');
                cardsContainer.className = 'trail-cards-container';
                cardsContainer.style.marginLeft = '20px';
                chatMessages.appendChild(cardsContainer);
                createTrailCards(msg.trails, cardsContainer);
                
                if (msg.tips) {
                    const tipsTitle = window.i18n ? window.i18n.t('chat.tips_title') : '🏞️ 行山小貼士';
                    const tipsDiv = document.createElement('div');
                    tipsDiv.innerHTML = `
                        <div style="margin: 20px 0 20px 20px; padding: 20px; background: #f8f9fa; border-radius: 10px; border-left: 4px solid #d9534f;">
                            <h4 style="color: #d9534f; margin-bottom: 15px;">${tipsTitle}</h4>
                            ${marked.parse(msg.tips)}
                        </div>
                    `;
                    chatMessages.appendChild(tipsDiv);
                }
            } else {
                const aiMessage = document.createElement('div');
                aiMessage.className = "message message-ai";
                aiMessage.innerHTML = `<div class="message-bubble">${marked.parse(msg.content)}</div>`;
                chatMessages.appendChild(aiMessage);
            }
        }
    });
    
    scrollToBottom();
}

function clearHistory() {
    conversationHistory = [];
    clearUserChatHistory();
    const chatMessages = document.getElementById("chatMessages");
    
    const welcomeTitle = window.i18n ? window.i18n.t('chat.welcome_title') : '探索香港最美行山路線';
    const welcomeSubtitle = window.i18n ? window.i18n.t('chat.welcome_subtitle') : '告訴我你的需求，我會為你推薦最適合的路線';
    const chipBeginner = window.i18n ? window.i18n.t('chat.chip_beginner') : '🌱 初學者路線';
    const chipChallenge = window.i18n ? window.i18n.t('chat.chip_challenge') : '⛰️ 挑戰路線';
    const chipHkIsland = window.i18n ? window.i18n.t('chat.chip_hk_island') : '🏝️ 港島路線';
    const chipScenic = window.i18n ? window.i18n.t('chat.chip_scenic') : '🌅 風景路線';
    const chipEnglish = window.i18n ? window.i18n.t('chat.chip_english') : '🌍 English Query';
    
    chatMessages.innerHTML = `
        <div class="welcome-screen" id="welcomeScreen">
            <div class="welcome-icon">🏞️</div>
            <div class="welcome-title">${welcomeTitle}</div>
            <div class="welcome-subtitle">${welcomeSubtitle}</div>
            <div class="suggestion-chips">
                <div class="chip" onclick="askQuestion('${chipBeginner}')">${chipBeginner}</div>
                <div class="chip" onclick="askQuestion('${chipChallenge}')">${chipChallenge}</div>
                <div class="chip" onclick="askQuestion('${chipHkIsland}')">${chipHkIsland}</div>
                <div class="chip" onclick="askQuestion('${chipScenic}')">${chipScenic}</div>
                <div class="chip" onclick="askQuestion('${chipEnglish}')">${chipEnglish}</div>
            </div>
        </div>
    `;
    console.log('已清空歷史記錄');
}

// 頁面加載時恢復歷史
window.addEventListener('DOMContentLoaded', loadHistory);

enterPress.addEventListener("keypress", function(event) {
    if (event.key === "Enter") {
        event.preventDefault();
        document.getElementById("sendButton").click();
    }
});

// 用戶輸入時實時顯示思考雲
enterPress.addEventListener("input", function() {
    const input = this.value.trim();
    
    if (typingTimeout) {
        clearTimeout(typingTimeout);
    }
    
    typingTimeout = setTimeout(() => {
        updateThoughtCloud(input);
    }, 100);
});

enterPress.addEventListener("blur", function() {
    if (!this.value.trim()) {
        removeThoughtCloud();
    }
});

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function scrollToBottom() {
    const chatMessages = document.getElementById("chatMessages");
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTypingIndicator() {
    const typingDiv = document.createElement('div');
    typingDiv.id = "typingIndicator";
    typingDiv.className = "message message-ai";
    typingDiv.innerHTML = `
        <div class="message-bubble">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    document.getElementById("chatMessages").appendChild(typingDiv);
    scrollToBottom();
}

function removeTypingIndicator() {
    const typingDiv = document.getElementById("typingIndicator");
    if (typingDiv) typingDiv.remove();
}

async function sendMessage() {
    const input = document.getElementById("userInput").value.trim();
    const chatMessages = document.getElementById("chatMessages");
    const sendButton = document.getElementById("sendButton");
    const userInput = document.getElementById("userInput");
    const clearButton = document.getElementById("clearButton");

    if (!input) return;

    // ── Weather block check ──
    if (FORCE_WEATHER_BLOCK) {
        removeThoughtCloud();
        if (typingTimeout) clearTimeout(typingTimeout);
        userInput.value = '';

        const userMessage = document.createElement('div');
        userMessage.className = "message message-user";
        userMessage.innerHTML = `<div class="message-bubble">${escapeHtml(input)}</div>`;
        chatMessages.appendChild(userMessage);

        const lang = window.i18n ? window.i18n.getCurrentLanguage() : 'zh';
        const warningLabel = lang === 'zh'
            ? `${FAKE_WARNING.nameZh}${FAKE_WARNING.type ? `（${FAKE_WARNING.type}）` : ''}`
            : `${FAKE_WARNING.name}${FAKE_WARNING.type ? ` (${FAKE_WARNING.type})` : ''}`;
        const blockMsg = lang === 'zh'
            ? `🚨 <strong>現時生效天氣警告：${warningLabel}</strong><br>為了你的安全，我們暫時停止行山建議服務。請待天氣警告解除後再來詢問！保重安全 ⛑️`
            : `🚨 <strong>Active weather warning: ${warningLabel}</strong><br>For your safety, hiking recommendations are temporarily suspended. Please check back after the warning is lifted. Stay safe! ⛑️`;

        const aiMessage = document.createElement('div');
        aiMessage.className = "message message-ai";
        aiMessage.innerHTML = `<div class="message-bubble" style="border-left:4px solid #dc3545; background:#fff5f5;">${blockMsg}</div>`;
        chatMessages.appendChild(aiMessage);
        scrollToBottom();
        return;
    }
    // ── End weather block check ──

    removeThoughtCloud();
    
    if (typingTimeout) {
        clearTimeout(typingTimeout);
    }
    
    const userMessage = document.createElement('div');
    userMessage.className = "message message-user";
    userMessage.innerHTML = `<div class="message-bubble">${escapeHtml(input)}</div>`;
    chatMessages.appendChild(userMessage);
    
    conversationHistory.push({ role: 'user', content: input });
    saveHistory();
    
    userInput.value = '';
    userInput.disabled = true;
    sendButton.disabled = true;
    clearButton.disabled = true;
    document.querySelectorAll('.chip').forEach(c => c.style.pointerEvents = 'none');
    
    showTypingIndicator();
    scrollToBottom();

    try {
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
            const nodeResponse = await fetch("http://localhost:3001/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: input })
            });
            data = await nodeResponse.json();
            console.log("Node.js API 回應:", data);
        }

        removeTypingIndicator();

        const markdownText = data.choices?.[0]?.message?.content || "No response received.";
        console.log("AI 原始生成文本:", markdownText);
        
        let check_related = markdownText.includes("此聊天只適用於詢問行山相關的問題") || 
                            markdownText.includes("This chat is only for hiking-related questions") || 
                            markdownText.includes("only for hiking") || 
                            markdownText.includes("hiking-related");
        
        const aiMessage = document.createElement('div');
        aiMessage.className = "message message-ai";
        
        if(check_related){
            aiMessage.innerHTML = `<div class="message-bubble">${markdownText}</div>`;
            chatMessages.appendChild(aiMessage);
            conversationHistory.push({ role: 'assistant', content: markdownText });
            saveHistory();
            sendButton.disabled = false;
            userInput.disabled = false;
            clearButton.disabled = false;
            document.querySelectorAll('.chip').forEach(c => c.style.pointerEvents = '');
        } else {
            let trails = [];
            if (data.trails && Array.isArray(data.trails) && data.trails.length > 0) {
                trails = data.trails;
                console.log("使用RAG真實數據:", trails);
            } else {
                trails = parseTrailData(markdownText);
                console.log("使用V3解析模式:", trails);
            }
            
            if (trails.length > 0) {
                const introMatch = markdownText.match(/^([\s\S]*?)(?=\n\s*---\s*\n|\n\s*###|\n\s*\*\*\d+\.|\n\s*\d+\.)/);
                const introText = introMatch ? introMatch[1].trim() : '';
                const recommendTitle = window.i18n ? window.i18n.t('chat.recommend_title') : '為你推薦以下行山路線：';
                
                aiMessage.innerHTML = `
                    <div class="message-bubble">
                        ${introText ? `<div style="margin-bottom: 15px;">${marked.parse(introText)}</div>` : ''}
                        <p style="font-weight: 600; margin-bottom: 10px;">${recommendTitle}</p>
                    </div>
                `;
                chatMessages.appendChild(aiMessage);
                
                const cardsContainer = document.createElement('div');
                cardsContainer.className = 'trail-cards-container';
                cardsContainer.style.marginLeft = '20px';

                console.log('傳入卡片的trails:', trails.map(t => ({ name: t.name, img: t.starting_image_path })));
                chatMessages.appendChild(cardsContainer);
                
                createTrailCards(trails, cardsContainer);
                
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
                
                let tipsText = '';
                if (tipsMatch) {
                    tipsText = tipsMatch[1].trim();
                    const tipsTitle = window.i18n ? window.i18n.t('chat.tips_title') : '🏞️ 行山小貼士';
                    const tipsDiv = document.createElement('div');
                    tipsDiv.innerHTML = `
                        <div style="margin: 20px 0 20px 20px; padding: 20px; background: #f8f9fa; border-radius: 10px; border-left: 4px solid #d9534f;">
                            <h4 style="color: #d9534f; margin-bottom: 15px;">${tipsTitle}</h4>
                            ${marked.parse(tipsText)}
                        </div>
                    `;
                    chatMessages.appendChild(tipsDiv);
                }
                
                const trailsForStorage = trails.map(({ geojson, geom_wkt, ...rest }) => rest);
                conversationHistory.push({ 
                    role: 'assistant', 
                    content: markdownText,
                    trails: trailsForStorage,
                    introText: introText,
                    tips: tipsText
                });
                saveHistory();
            } else {
                aiMessage.innerHTML = `<div class="message-bubble">${marked.parse(markdownText)}</div>`;
                chatMessages.appendChild(aiMessage);
                conversationHistory.push({ role: 'assistant', content: markdownText });
                saveHistory();
            }
        }
        
        scrollToBottom();

    } catch (error) {
        removeTypingIndicator();
        const errorMessage = document.createElement('div');
        errorMessage.className = "message message-ai";
        errorMessage.innerHTML = `<div class="message-bubble">Error: ${error.message}</div>`;
        chatMessages.appendChild(errorMessage);
        console.error(error);
        scrollToBottom();
    } finally {
        sendButton.disabled = false;
        userInput.disabled = false;
        clearButton.disabled = false;
        document.querySelectorAll('.chip').forEach(c => c.style.pointerEvents = '');
    }
}

// 監聽語言切換事件，重新載入頁面以更新動態內容
window.addEventListener('languageChanged', () => {
    location.reload();
});