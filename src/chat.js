let enterPress = document.getElementById("userInput");
let conversationHistory = [];

let typingTimeout = null;
let previewDiv = null;
// 創建思考雲的函數
function createThoughtCloud(text) {
    const thoughtCloud = document.createElement('div');
    thoughtCloud.id = "thoughtCloud";
    thoughtCloud.className = "thought-cloud-container";
    
    // 創建思考雲的 HTML 結構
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
            // 更新現有的思考雲
            const textElement = existingCloud.querySelector('.thought-cloud-text');
            if (textElement) {
                textElement.textContent = text;
            }
            // 添加思考動畫
            const dots = existingCloud.querySelector('.thought-dots');
            if (dots) {
                dots.style.opacity = '1';
            }
        } else {
            // 創建新的思考雲
            const thoughtCloud = createThoughtCloud(text);
            chatMessages.appendChild(thoughtCloud);
            scrollToBottom();
        }
    } else {
        // 如果沒有文字，移除思考雲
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
            // 檢查是否有結構化數據（路線卡片）
            if (msg.trails && msg.trails.length > 0) {
                // 顯示開場白
                if (msg.introText) {
                    const aiMessage = document.createElement('div');
                    aiMessage.className = "message message-ai";
                    aiMessage.innerHTML = `
                        <div class="message-bubble">
                            <p style="margin-bottom: 15px;">${msg.introText}</p>
                            <p style="font-weight: 600; margin-bottom: 10px;">為你推薦以下行山路線：</p>
                        </div>
                    `;
                    chatMessages.appendChild(aiMessage);
                }
                
                // 重新創建路線卡片
                const cardsContainer = document.createElement('div');
                cardsContainer.className = 'trail-cards-container';
                cardsContainer.style.marginLeft = '20px';
                chatMessages.appendChild(cardsContainer);
                createTrailCards(msg.trails, cardsContainer);
                
                // 顯示行山小貼士
                if (msg.tips) {
                    const tipsDiv = document.createElement('div');
                    tipsDiv.innerHTML = `
                        <div style="margin: 20px 0 20px 20px; padding: 20px; background: #f8f9fa; border-radius: 10px; border-left: 4px solid #d9534f;">
                            <h4 style="color: #d9534f; margin-bottom: 15px;">🏞️ 行山小貼士</h4>
                            ${marked.parse(msg.tips)}
                        </div>
                    `;
                    chatMessages.appendChild(tipsDiv);
                }
            } else {
                // 簡單文字回應
                const aiMessage = document.createElement('div');
                aiMessage.className = "message message-ai";
                aiMessage.innerHTML = `<div class="message-bubble">${msg.content}</div>`;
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
    chatMessages.innerHTML = `
        <div class="welcome-screen" id="welcomeScreen">
            <div class="welcome-icon">🏞️</div>
            <div class="welcome-title">探索香港最美行山路線</div>
            <div class="welcome-subtitle">告訴我你的需求，我會為你推薦最適合的路線</div>
            <div class="suggestion-chips">
                <div class="chip" onclick="askQuestion('推薦適合初學者的行山路線')">🌱 初學者路線</div>
                <div class="chip" onclick="askQuestion('有挑戰性的高級路線')">⛰️ 挑戰路線</div>
                <div class="chip" onclick="askQuestion('港島區的行山路線')">🏝️ 港島路線</div>
                <div class="chip" onclick="askQuestion('風景優美的路線')">🌅 風景路線</div>
                <div class="chip" onclick="askQuestion('Beginner-friendly hiking trails')">🌍 English Query</div>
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

// 用戶輸入時實時顯示
enterPress.addEventListener("input", function() {
    const input = this.value.trim();
    
    // 清除之前的定時器
    if (typingTimeout) {
        clearTimeout(typingTimeout);
    }
    
    // 延遲更新思考雲，避免頻繁更新
    typingTimeout = setTimeout(() => {
        updateThoughtCloud(input);
    }, 100);
});

// 當輸入框失去焦點時，可以考慮移除思考雲（可選）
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

    // 移除思考雲（因為用戶已經決定發送）
    removeThoughtCloud();
    
    // 清除輸入框的定時器
    if (typingTimeout) {
        clearTimeout(typingTimeout);
    }
    
    const userMessage = document.createElement('div');
    userMessage.className = "message message-user";
    userMessage.innerHTML = `<div class="message-bubble">${escapeHtml(input)}</div>`;
    chatMessages.appendChild(userMessage);
    
    conversationHistory.push({ role: 'user', content: input });
    saveHistory();
    
    // 清空輸入框
    userInput.value = '';
    userInput.disabled = true;
    sendButton.disabled = true;
    clearButton.disabled = true;
    document.querySelectorAll('.chip').forEach(c => c.style.pointerEvents = 'none');
    
    // 顯示打字動畫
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
                
                aiMessage.innerHTML = `
                    <div class="message-bubble">
                        ${introText ? `<p style="margin-bottom: 15px;">${introText}</p>` : ''}
                        <p style="font-weight: 600; margin-bottom: 10px;">為你推薦以下行山路線：</p>
                    </div>
                `;
                chatMessages.appendChild(aiMessage);
                
                // 創建路線卡片容器
                const cardsContainer = document.createElement('div');
                cardsContainer.className = 'trail-cards-container';
                cardsContainer.style.marginLeft = '20px';
                chatMessages.appendChild(cardsContainer);
                
                console.log('傳入卡片的trails:', trails.map(t => ({ name: t.name, img: t.starting_image_path })));
                createTrailCards(trails, cardsContainer);
                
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
                
                let tipsText = '';
                if (tipsMatch) {
                    tipsText = tipsMatch[1].trim();
                    const tipsDiv = document.createElement('div');
                    tipsDiv.innerHTML = `
                        <div style="margin: 20px 0 20px 20px; padding: 20px; background: #f8f9fa; border-radius: 10px; border-left: 4px solid #d9534f;">
                            <h4 style="color: #d9534f; margin-bottom: 15px;">🏞️ 行山小貼士</h4>
                            ${marked.parse(tipsText)}
                        </div>
                    `;
                    chatMessages.appendChild(tipsDiv);
                }
                
                // 保存結構化數據
                conversationHistory.push({ 
                    role: 'assistant', 
                    content: markdownText,
                    trails: trails,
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