// src/i18n.js

// 支援的語言
const SUPPORTED_LANGUAGES = ['zh', 'en'];
const DEFAULT_LANG = 'zh';

// 取得當前語言
function getCurrentLanguage() {
    let lang = localStorage.getItem('app_language');
    if (!lang || !SUPPORTED_LANGUAGES.includes(lang)) {
        lang = DEFAULT_LANG;
    }
    return lang;
}

// 設定語言
function setLanguage(lang) {
    if (SUPPORTED_LANGUAGES.includes(lang)) {
        localStorage.setItem('app_language', lang);
        return true;
    }
    return false;
}

// 所有靜態文字的翻譯對照表
const translations = {
    // 通用
    'common.back_home': { zh: '返回主頁', en: 'Back to Home' },
    'common.login': { zh: '🔑 登入', en: '🔑 Login' },
    'common.register': { zh: '✨ 註冊', en: '✨ Sign Up' },
    'common.logout': { zh: '登出', en: 'Logout' },
    'common.delete_account': { zh: '注銷帳號', en: 'Delete Account' },
    'common.favorites': { zh: '我的收藏', en: 'My Favorites' },
    'common.confirm': { zh: '確認', en: 'Confirm' },
    'common.cancel': { zh: '取消', en: 'Cancel' },
    'common.loading': { zh: '載入中...', en: 'Loading...' },
    'common.logged_in': { zh: '已登入', en: 'Logged in' },

    // 首頁 (index.html)
    'index.title': { zh: '🏔️ 香港行山智能伴侶', en: '🏔️ Hong Kong Hiking Companion' },
    'index.subtitle': { zh: '用AI幫你發現最適合的行山路線，探索香港之美', en: 'Discover the best hiking trails in Hong Kong with AI' },
    'index.cta': { zh: '🚀 立即使用 ', en: '🚀 Start Exploring ' },
    'index.feature1_title': { zh: 'AI 智能推薦', en: 'AI Smart Recommendation' },
    'index.feature1_desc': { zh: '基於RAG技術，根據你的需求和能力，智能推薦最適合的行山路線', en: 'Based on RAG technology, intelligently recommend trails according to your needs and ability' },
    'index.feature2_title': { zh: '實時地圖導航', en: 'Real-time Map Navigation' },
    'index.feature2_desc': { zh: '整合地圖服務，提供路線規劃、交通選項和實時導航', en: 'Integrated map services, route planning, transport options, and real-time navigation' },
    'index.feature3_title': { zh: '中英雙語支援', en: 'Bilingual Support' },
    'index.feature3_desc': { zh: '支援繁體中文和英文查詢，為本地和國際用戶提供服務', en: 'Support Traditional Chinese and English queries for local and international users' },
    'index.feature4_title': { zh: '即時回應', en: 'Instant Response' },
    'index.feature4_desc': { zh: '快速的AI回應速度，讓你在數秒內獲得專業的行山建議', en: 'Fast AI response, get professional hiking advice in seconds' },
    'index.feature5_title': { zh: '個人化篩選', en: 'Personalized Filtering' },
    'index.feature5_desc': { zh: '根據難度、地區、風景等多種條件，精準篩選適合你的路線', en: 'Filter by difficulty, district, scenery and more' },
    'index.feature6_title': { zh: '詳細資訊', en: 'Detailed Information' },
    'index.feature6_desc': { zh: '提供路線長度、所需時間、交通方式等完整資訊', en: 'Complete info: length, duration, transport, etc.' },
    'index.stats_title': { zh: '我們的成果', en: 'Our Achievements' },
    'index.stats_trails': { zh: '行山路線', en: 'Hiking Trails' },
    'index.stats_ai': { zh: '智能推薦系統', en: 'AI Recommendation' },
    'index.stats_247': { zh: '全天候服務', en: '24/7 Service' },
    'index.footer_text': { zh: '智能香港行山伴侶<br>A RAG-powered Hong Kong Hiking Companion', en: 'Smart Hong Kong Hiking Companion<br>A RAG-powered Hong Kong Hiking Companion' },

    // 登入頁 (login.html)
    'login.title': { zh: '歡迎回來', en: 'Welcome Back' },
    'login.subtitle': { zh: '登入你的帳號以繼續使用', en: 'Log in to continue' },
    'login.username': { zh: '用戶名', en: 'Username' },
    'login.password': { zh: '密碼', en: 'Password' },
    'login.button': { zh: '🔑 登入', en: '🔑 Login' },
    'login.no_account': { zh: '還沒有帳號？', en: "Don't have an account?" },
    'login.signup_link': { zh: '立即註冊', en: 'Sign up now' },
    'login.error_empty': { zh: '請輸入用戶名和密碼', en: 'Please enter username and password' },
    'login.error_invalid': { zh: '用戶名或密碼錯誤', en: 'Invalid username or password' },
    'login.success': { zh: '登入成功！正在跳轉...', en: 'Login successful! Redirecting...' },
    'login.username_placeholder' : { zh: '請輸入用戶名', en: 'Enter username' },
    'login.password_placeholder': { zh: '請輸入密碼', en: 'Enter password' },
    'login.or': { zh: '或', en: 'or' },

    // 註冊頁 (signup.html)
    'signup.title': { zh: '創建新帳號', en: 'Create New Account' },
    'signup.subtitle': { zh: '加入我們，開始你的行山之旅', en: 'Join us and start your hiking journey' },
    'signup.username': { zh: '用戶名', en: 'Username' },
    'signup.password': { zh: '密碼', en: 'Password' },
    'signup.confirm_password': { zh: '確認密碼', en: 'Confirm Password' },
    'signup.button': { zh: '✨ 註冊', en: '✨ Sign Up' },
    'signup.have_account': { zh: '已有帳號？', en: 'Already have an account?' },
    'signup.login_link': { zh: '立即登入', en: 'Log in now' },
    'signup.username_length': { zh: '至少 3 個字符', en: 'At least 3 characters' },
    'signup.username_format': { zh: '只能包含字母、數字和下劃線', en: 'Only letters, numbers, underscore' },
    'signup.password_length': { zh: '至少 6 個字符', en: 'At least 6 characters' },
    'signup.password_uppercase': { zh: '包含大寫字母', en: 'Contains uppercase letter' },
    'signup.password_lowercase': { zh: '包含小寫字母', en: 'Contains lowercase letter' },
    'signup.password_number': { zh: '包含數字', en: 'Contains number' },
    'signup.password_match': { zh: '密碼一致', en: 'Passwords match' },
    'signup.password_mismatch': { zh: '密碼不一致', en: 'Passwords do not match' },
    'signup.success': { zh: '註冊成功！正在跳轉到登入頁面...', en: 'Registration successful! Redirecting to login...' },
    'signup.error_fields': { zh: '請確保所有欄位都符合要求', en: 'Please ensure all fields meet requirements' },
    'signup.error_username_exists': { zh: '用戶名已存在', en: 'Username already exists' },
    'signup.or': { zh: '或', en: 'or' },
    'signup.username_placeholder': { zh: '請輸入用戶名', en: 'Enter username' },
    'signup.password_placeholder': { zh: '請輸入密碼', en: 'Enter password' },
    'signup.confirm_password_placeholder': { zh: '請再次輸入密碼', en: 'Confirm password' },

    // 聊天室 (chatroom.html)
    'chat.title': { zh: '🏔️ 香港行山智能伴侶', en: '🏔️ Hong Kong Hiking Companion' },
    'chat.subtitle': { zh: '人工智能驅動的行山推薦', en: 'AI-Powered Trail Recommendations' },
    'chat.welcome_title': { zh: '探索香港最美行山路線', en: 'Explore Hong Kong’s Best Hiking Trails' },
    'chat.welcome_subtitle': { zh: '告訴我你的需求，我會為你推薦最適合的路線', en: 'Tell me your needs, and I will recommend the best trails for you' },
    'chat.chip_beginner': { zh: '🌱 初學者路線', en: '🌱 Beginner Trails' },
    'chat.chip_challenge': { zh: '⛰️ 挑戰路線', en: '⛰️ Challenging Trails' },
    'chat.chip_hk_island': { zh: '🏝️ 港島路線', en: '🏝️ Hong Kong Island Trails' },
    'chat.chip_scenic': { zh: '🌅 風景路線', en: '🌅 Scenic Trails' },
    'chat.chip_english': { zh: '🌍 English Query', en: '🌍 English Query' },
    'chat.input_placeholder': { zh: '輸入你的問題... (支援中英文)', en: 'Type your question... (Supports Chinese/English)' },
    'chat.clear_tooltip': { zh: '清空歷史', en: 'Clear History' },
    'chat.recommend_title': { zh: '為你推薦以下行山路線：', en: 'Recommended hiking trails for you:' },
    'chat.tips_title': { zh: '🏞️ 行山小貼士', en: '🏞️ Hiking Tips' },

    // 收藏頁 (favorites.html)
    'favorites.title': { zh: '❤️ 我的收藏', en: '❤️ My Favorites' },
    'favorites.subtitle': { zh: '你收藏的行山路線', en: 'Your saved hiking trails' },
    'favorites.empty_icon': { zh: '💔', en: '💔' },
    'favorites.empty_title': { zh: '還沒有收藏任何路線', en: 'No favorite trails yet' },
    'favorites.empty_message': { zh: '開始探索並收藏你喜歡的行山路線吧！', en: 'Start exploring and save your favorite trails!' },
    'favorites.empty_button': { zh: '開始探索', en: 'Start Exploring' },

    // 卡片通用文字 (card.js)
    'card.difficulty': { zh: '難度', en: 'Difficulty' },
    'card.start_point': { zh: '起點', en: 'Start Point' },
    'card.click_hint': { zh: '點擊查看詳細資料', en: 'Click for details' },
    'card.route': { zh: '路線', en: 'Route' },
    'card.length_duration': { zh: '長度＆時長', en: 'Length & Duration' },
    'card.transport': { zh: '交通', en: 'Transport' },
    'card.features': { zh: '特色', en: 'Features' },
    'card.start_img_label': { zh: '📍 起點參考', en: '📍 Start point reference' },
    'card.end_img_label': { zh: '🏁 終點參考', en: '🏁 End point reference' },
    'card.favorite_add': { zh: '收藏成功！', en: 'Added to favorites!' },
    'card.favorite_remove': { zh: '已取消收藏', en: 'Removed from favorites' },
    'card.favorite_exists': { zh: '已經收藏過此路線', en: 'Already in favorites' },
    'card.favorite_login_first': { zh: '請先登入', en: 'Please log in first' },

    // 彈窗訊息 (auth.js 及通用)
    'modal.login_required_title': { zh: '需要登入', en: 'Login Required' },
    'modal.login_required_msg': { zh: '請先登入或註冊帳號，才能使用智能行山助手功能', en: 'Please log in or sign up to use the AI hiking assistant.' },
    'modal.logout_title': { zh: '確定要登出嗎？', en: 'Confirm Logout' },
    'modal.logout_msg': { zh: '登出後你的聊天記錄會保留，下次登入可以繼續探索香港行山路線 🏔️', en: 'Your chat history will be kept. When you log in again, you can continue exploring HK hiking trails 🏔️.' },
    'modal.delete_title': { zh: '注銷帳號', en: 'Delete Account' },
    'modal.delete_msg': { zh: '注銷後你的帳號、聊天記錄及所有收藏路線將會永久刪除，無法復原。你確定要繼續嗎？', en: 'Your account, chat history, and favorites will be permanently deleted. This action cannot be undone. Continue?' },
    'modal.delete_final_title': { zh: '最後確認', en: 'Final Confirmation' },
    'modal.delete_final_msg': { zh: '這是最後一次確認。你的所有數據將會永久消失，真的要注銷帳號嗎？', en: 'This is your last chance. All your data will be lost forever. Really delete?' },
    'modal.cancel': { zh: '取消', en: 'Cancel' },
    'modal.confirm': { zh: '確認', en: 'Confirm' },
    'modal.confirm_logout': { zh: '登出', en: 'Logout' },
    'modal.confirm_delete': { zh: '繼續', en: 'Continue' },
    'modal.confirm_delete_final': { zh: '確認注銷', en: 'Confirm Delete' },
};

// 取得某個 key 的翻譯
function t(key, lang = null) {
    const currentLang = lang || getCurrentLanguage();
    const entry = translations[key];
    if (!entry) {
        console.warn(`Missing translation key: ${key}`);
        return key;
    }
    return entry[currentLang] || entry['zh'] || key;
}

// 更新頁面上所有帶 data-i18n 屬性的元素
function updatePageText() {
    const lang = getCurrentLanguage();
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        const translation = t(key, lang);
        if (el.tagName === 'INPUT' && el.hasAttribute('placeholder')) {
            el.placeholder = translation;
        } else if (el.tagName === 'BUTTON' && el.hasAttribute('value')) {
            el.value = translation;
        } else {
            el.innerHTML = translation;
        }
    });
}

// 監聽語言切換事件
function bindLanguageSwitcher() {
    const switcher = document.getElementById('languageSwitcher');
    if (switcher) {
        switcher.addEventListener('click', (e) => {
            const target = e.target.closest('[data-lang]');
            if (target) {
                const newLang = target.getAttribute('data-lang');
                if (setLanguage(newLang)) {
                    updatePageText();
                    // 觸發自訂事件，讓其他模組可以監聽語言變化
                    window.dispatchEvent(new CustomEvent('languageChanged', { detail: { lang: newLang } }));
                }
            }
        });
    }
}

// 初始化 i18n
function initI18n() {
    updatePageText();
    bindLanguageSwitcher();
}

// 導出供其他檔案使用
window.i18n = {
    t,
    getCurrentLanguage,
    setLanguage,
    initI18n,
    updatePageText
};