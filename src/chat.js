let enterPress = document.getElementById("userInput");
let conversationHistory = [];

let typingTimeout = null;
let previewDiv = null;

// ── Weather Status (HKO API, cached per page load) ──
const WEATHER_BLOCK_LIST = ['WRAINR','WRAINB','TC3','TC8NE','TC8SE','TC8SW','TC8NW','TC9','TC10','WL','WTS','WFNTSA','WTCPRE8','WMSGNL'];
const FORCE_YELLOW_WEATHER_WARNING = false; // Set true to force yellow warning banner for UI testing.
let _cachedWeather = null;

async function fetchWeatherStatus() {
    if (_cachedWeather) return _cachedWeather;
    const lang = window.i18n ? window.i18n.getCurrentLanguage() : 'zh';
    const hkoLang = lang === 'zh' ? 'tc' : 'en';
    try {
        const res = await fetch(`https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=warnsum&lang=${hkoLang}`);
        const data = await res.json();
        const warnings = Object.values(data);
        _cachedWeather = {
            blocked: warnings.some(w => WEATHER_BLOCK_LIST.includes(w.code)),
            warnings,
            checkedAt: new Date().toISOString()
        };
    } catch (e) {
        _cachedWeather = { blocked: false, warnings: [], checkedAt: new Date().toISOString() };
    }

    if (FORCE_YELLOW_WEATHER_WARNING) {
        _cachedWeather = {
            blocked: false,
            warnings: [
                {
                    code: 'MANUAL_WARN',
                    name: lang === 'zh' ? '手動測試天氣警告' : 'Manual weather warning test'
                }
            ],
            checkedAt: new Date().toISOString()
        };
    }

    return _cachedWeather;
}

function buildWeatherBanner(weatherStatus, lang) {
    const isZh = lang === 'zh';
    const checkedAt = weatherStatus.checkedAt ? new Date(weatherStatus.checkedAt) : new Date();
    const checkedAtText = isZh
        ? `檢查時間：${checkedAt.toLocaleString('zh-HK')}`
        : `Checked at: ${checkedAt.toLocaleString('en-HK')}`;
    const checkedAtHtml = `<div style="margin-top:6px;font-size:0.75em;color:#6c757d;">${checkedAtText}</div>`;
    if (weatherStatus.warnings.length === 0) {
        const msg = isZh ? '✅ 目前沒有天氣警告，天氣良好，適合行山。' : '✅ No active weather warnings. Conditions are good for hiking.';
        return `<div style="margin-bottom:12px;padding:10px 14px;background:#d4edda;border-left:4px solid #28a745;border-radius:8px;font-size:0.9em;color:#155724;">${msg}${checkedAtHtml}</div>`;
    }
    const warningNames = weatherStatus.warnings.map(w => w.name + (w.type ? ` (${w.type})` : '')).join('、');
    if (weatherStatus.blocked) {
        const msg = isZh
            ? `🚨 <strong>現時天氣警告：${warningNames}</strong>。惡劣天氣生效，不建議行山，請保重安全。`
            : `🚨 <strong>Active warnings: ${warningNames}</strong>. Severe weather in effect — hiking is not recommended. Please stay safe.`;
        return `<div style="margin-bottom:12px;padding:10px 14px;background:#f8d7da;border-left:4px solid #dc3545;border-radius:8px;font-size:0.9em;color:#721c24;">${msg}${checkedAtHtml}</div>`;
    }
    const msg = isZh
        ? `⚠️ <strong>現時天氣警告：${warningNames}</strong>。請評估風險再出發。`
        : `⚠️ <strong>Active warnings: ${warningNames}</strong>. Please assess conditions before heading out.`;
    return `<div style="margin-bottom:12px;padding:10px 14px;background:#fff3cd;border-left:4px solid #ffc107;border-radius:8px;font-size:0.9em;color:#856404;">${msg}${checkedAtHtml}</div>`;
}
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
            const weatherBanner = msg.weatherBanner || '';
            if (msg.trails && msg.trails.length > 0) {
                if (msg.introText) {
                    const aiMessage = document.createElement('div');
                    aiMessage.className = "message message-ai";
                    aiMessage.innerHTML = `
                        <div class="message-bubble">
                            ${weatherBanner}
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
                aiMessage.innerHTML = `<div class="message-bubble">${weatherBanner}${marked.parse(msg.content)}</div>`;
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

function extractIntroText(markdownText) {
    if (!markdownText || typeof markdownText !== 'string') return '';
    const text = markdownText.trim();
    if (!text) return '';

    // 1) 優先用「推薦標題」做分割，最貼近實際 UI 呈現需求
    const titleSplitPatterns = [
        /\n?\s*為你推薦以下行山路線[:：]?\s*/i,
        /\n?\s*以下(?:是)?(?:一些|幾條)?(?:適合你)?(?:的)?行山路線[:：]?\s*/i,
        /\n?\s*Here are(?: some)?(?: recommended)? hiking trails[:：]?\s*/i,
        /\n?\s*Recommended (?:hiking )?trails[:：]?\s*/i
    ];
    for (const pattern of titleSplitPatterns) {
        const parts = text.split(pattern);
        if (parts.length > 1) {
            const candidate = parts[0].trim();
            if (candidate) return candidate;
        }
    }

    // 2) 舊有結構化分隔（markdown 小標/列表）保留作 fallback
    const structuralMatch = text.match(/^([\s\S]*?)(?=\n\s*---\s*\n|\n\s*###|\n\s*\*\*\d+\.|\n\s*\d+\.)/);
    if (structuralMatch && structuralMatch[1] && structuralMatch[1].trim()) {
        return structuralMatch[1].trim();
    }

    // 3) 最後兜底：取第一段非列表文字
    const paragraphs = text.split(/\n\s*\n/).map(p => p.trim()).filter(Boolean);
    for (const p of paragraphs) {
        const startsLikeList = /^(\d+[\.\)]|[-*•]|#{1,6}\s)/.test(p);
        if (!startsLikeList) return p;
    }
    return '';
}

async function sendMessage() {
    const input = document.getElementById("userInput").value.trim();
    const chatMessages = document.getElementById("chatMessages");
    const sendButton = document.getElementById("sendButton");
    const userInput = document.getElementById("userInput");
    const clearButton = document.getElementById("clearButton");

    if (!input) return;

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

        // ── Fetch weather status and prepend banner ──
        const weatherStatus = await fetchWeatherStatus();
        const lang = window.i18n ? window.i18n.getCurrentLanguage() : 'zh';
        const weatherBanner = buildWeatherBanner(weatherStatus, lang);

        const markdownText = data.choices?.[0]?.message?.content || "No response received.";
        console.log("AI 原始生成文本:", markdownText);
        
        let check_related = markdownText.includes("此聊天只適用於詢問行山相關的問題") || 
                            markdownText.includes("This chat is only for hiking-related questions") || 
                            markdownText.includes("only for hiking") || 
                            markdownText.includes("hiking-related");
        
        const aiMessage = document.createElement('div');
        aiMessage.className = "message message-ai";
        
        if(check_related){
            aiMessage.innerHTML = `<div class="message-bubble">${weatherBanner}${markdownText}</div>`;
            chatMessages.appendChild(aiMessage);
            conversationHistory.push({ role: 'assistant', content: markdownText, weatherBanner });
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
                const introText = extractIntroText(markdownText);
                const recommendTitle = window.i18n ? window.i18n.t('chat.recommend_title') : '為你推薦以下行山路線：';
                
                aiMessage.innerHTML = `
                    <div class="message-bubble">
                        ${weatherBanner}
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
                
                // Keep geom_wkt so restored history cards can redraw the exact RAG route.
                const trailsForStorage = trails.map(({ geojson, ...rest }) => rest);
                conversationHistory.push({ 
                    role: 'assistant', 
                    content: markdownText,
                    weatherBanner,
                    trails: trailsForStorage,
                    introText: introText,
                    tips: tipsText
                });
                saveHistory();
            } else {
                aiMessage.innerHTML = `<div class="message-bubble">${weatherBanner}${marked.parse(markdownText)}</div>`;
                chatMessages.appendChild(aiMessage);
                conversationHistory.push({ role: 'assistant', content: markdownText, weatherBanner });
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