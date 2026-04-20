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
    'common.my_posts': { zh: '📝 我的文章', en: '📝 My Posts' },
    'common.forum': { zh: '🗣️ 論壇', en: '🗣️ Forum' },
    'common.safety': { zh: '⛑️ 安全資訊', en: '⛑️ Safety Info' },
    'common.go_explore': { zh: '🚀 前往探索', en: '🚀 Start Exploring' },

    // 我的文章頁 (my-posts.html)
    'myposts.subtitle': { zh: '你在論壇發表過的帖子', en: 'Posts you have published in the forum' },
    'myposts.back_forum': { zh: '返回論壇', en: 'Back to Forum' },
    'myposts.go_forum': { zh: '前往論壇', en: 'Go to Forum' },
    'myposts.empty_title': { zh: '還沒有發表過任何帖子', en: 'No posts yet' },
    'myposts.empty_message': { zh: '去論壇發表你的第一個帖子吧！', en: 'Head to the forum and share your first post!' },
    'myposts.empty_btn': { zh: '前往論壇', en: 'Go to Forum' },

    // 首頁 (index.html)
    'index.my_posts': { zh: '我的文章', en: 'My Posts' },
    'index.title': { zh: '🏔️ 香港行山智能伴侶', en: '🏔️ Hong Kong Hiking Companion' },
    'index.subtitle': { zh: '用AI幫你發現最適合的行山路線，探索香港之美', en: 'Discover the best hiking trails in Hong Kong with AI' },
    'index.cta': { zh: '🚀 前往探索', en: '🚀 Start Exploring' },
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
    'index.forum_nav': { zh: '論壇', en: 'Forum' },
    'index.community_title': { zh: '🗣️ 行山同好社群', en: '🗣️ Hiking Community' },
    'index.community_subtitle': { zh: '與其他行山愛好者交流心得、分享路線、互相解答疑問', en: 'Connect with fellow hikers, share trail experiences, and exchange tips' },
    'index.community_card1_title': { zh: '分享路線心得', en: 'Share Trail Experiences' },
    'index.community_card1_desc': { zh: '發表你的行山遊記，讓其他人了解路線的實際情況', en: 'Post your hiking stories and help others know what to expect on the trail' },
    'index.community_card2_title': { zh: '互相解答問題', en: 'Ask & Answer' },
    'index.community_card2_desc': { zh: '有疑問？在論壇發問，讓有經驗的行山人為你解答', en: 'Got questions? Post in the forum and get answers from experienced hikers' },
    'index.community_card3_title': { zh: '回覆與討論', en: 'Reply & Discuss' },
    'index.community_card3_desc': { zh: '在帖子下留言、回覆特定用戶，與同好深入交流', en: 'Comment on posts, reply to specific users, and dive into deeper discussions' },
    'index.community_cta': { zh: '進入論壇', en: 'Enter Forum' },

    // 首頁 - 安全功能 section
    'index.safety_title': { zh: '⛑️ 即時天氣安全資訊', en: '⛑️ Real-time Weather Safety' },
    'index.safety_subtitle': { zh: '出發前查看最新天氣警告，確保行山安全', en: 'Check latest weather warnings before you go to ensure a safe hike' },
    'index.safety_card1_title': { zh: '即時警告狀態', en: 'Live Warning Status' },
    'index.safety_card1_desc': { zh: '直接連接香港天文台 API，顯示現時所有生效天氣警告', en: 'Direct connection to HKO API showing all active weather warnings in real-time' },
    'index.safety_card2_title': { zh: '行山可行性判斷', en: 'Hiking Suitability Check' },
    'index.safety_card2_desc': { zh: '根據警告類型自動判斷現時是否適合行山，一目了然', en: 'Automatic assessment based on warning types to tell you if it’s safe to hike' },
    'index.safety_card3_title': { zh: '緊急聯絡及貼士', en: 'Emergency Contacts & Tips' },
    'index.safety_card3_desc': { zh: '提供山嶺搜救、天文台等緊急聯絡，以及行山安全須知', en: 'Mountain rescue, HKO hotline, and essential hiking safety tips' },
    'index.safety_cta': { zh: '查看安全資訊', en: 'View Safety Info' },

    // 論壇主頁 (forum.html)
    'forum.title': { zh: '🗣️ 行山論壇', en: '🗣️ Hiking Forum' },
    'forum.banner_title': { zh: '🏔️ 行山同好論壇', en: '🏔️ Hiking Community Forum' },
    'forum.banner_subtitle': { zh: '分享路線心得、交流行山技巧，與同好一起探索香港山野', en: 'Share trail experiences, exchange tips, and explore HK trails together' },
    'forum.new_post_btn': { zh: '✏️ 發表帖子', en: '✏️ New Post' },
    'forum.filter_all': { zh: '全部', en: 'All' },
    'forum.filter_question': { zh: '❓ 問題', en: '❓ Question' },
    'forum.filter_share': { zh: '💬 分享', en: '💬 Share' },
    'forum.filter_recommend': { zh: '⭐ 推薦', en: '⭐ Recommend' },
    'forum.filter_general': { zh: '📌 一般', en: '📌 General' },
    'forum.comments_count': { zh: '則留言', en: 'comments' },
    'forum.empty': { zh: '暫時未有帖子，成為第一個發帖的人吧！', en: 'No posts yet. Be the first to post!' },
    'forum.login_required_title': { zh: '需要登入', en: 'Login Required' },
    'forum.login_required_msg': { zh: '請先登入或註冊帳號，才能進入帖子及參與討論', en: 'Please log in or sign up to view posts and join discussions' },
    'forum.modal_title': { zh: '✏️ 發表新帖子', en: '✏️ New Post' },
    'forum.modal_label_title': { zh: '標題', en: 'Title' },
    'forum.modal_label_tag': { zh: '分類', en: 'Category' },
    'forum.modal_label_content': { zh: '內容', en: 'Content' },
    'forum.modal_title_placeholder': { zh: '輸入帖子標題...', en: 'Enter post title...' },
    'forum.modal_content_placeholder': { zh: '分享你的行山經驗、問題或建議...', en: 'Share your hiking experience, questions or tips...' },
    'forum.tag_general': { zh: '一般', en: 'General' },
    'forum.tag_question': { zh: '問題', en: 'Question' },
    'forum.tag_share': { zh: '分享', en: 'Share' },
    'forum.tag_recommend': { zh: '推薦', en: 'Recommend' },
    'forum.btn_cancel': { zh: '取消', en: 'Cancel' },
    'forum.btn_submit': { zh: '發表帖子', en: 'Post' },
    'forum.alert_fill': { zh: '請填寫標題和內容', en: 'Please fill in title and content' },
    'forum.logged_in': { zh: '已登入', en: 'Logged in' },
    'forum.delete_post_btn': { zh: '🗑️ 刪除', en: '🗑️ Delete' },
    'forum.delete_post_title': { zh: '刪除帖子', en: 'Delete Post' },
    'forum.delete_post_msg': { zh: '確定要刪除這個帖子嗎？此操作無法復原。', en: 'Are you sure you want to delete this post? This cannot be undone.' },
    'forum.delete_post_confirm': { zh: '刪除', en: 'Delete' },
    'forum.favorites': { zh: '❤️ 我的收藏', en: '❤️ My Favorites' },
    'forum.logout': { zh: '🚪 登出', en: '🚪 Logout' },
    'forum.login_btn': { zh: '🔑 登入', en: '🔑 Login' },
    'forum.signup_btn': { zh: '✨ 註冊', en: '✨ Sign Up' },

    // 帖子頁面 (post.html)
    'post.not_found': { zh: '找不到該帖子', en: 'Post not found' },
    'post.comments_label': { zh: '💬 留言', en: '💬 Comments' },
    'post.write_comment': { zh: '發表留言', en: 'Write a Comment' },
    'post.comment_placeholder': { zh: '分享你的想法...', en: 'Share your thoughts...' },
    'post.send_btn': { zh: '發送', en: 'Send' },
    'post.reply_btn': { zh: '↩ 回覆', en: '↩ Reply' },
    'post.reply_placeholder': { zh: '回覆 @', en: 'Replying to @' },
    'post.reply_send': { zh: '回覆', en: 'Reply' },
    'post.reply_cancel': { zh: '取消', en: 'Cancel' },
    'post.show_replies': { zh: '項回覆', en: 'replies' },
    'post.hide_replies': { zh: '隱藏回覆', en: 'Hide replies' },
    'post.no_comments': { zh: '暫時未有留言，成為第一個留言的人！', en: 'No comments yet. Be the first!' },
    'post.delete_post_btn': { zh: '🗑️ 刪除帖子', en: '🗑️ Delete Post' },
    'post.delete_title': { zh: '刪除帖子', en: 'Delete Post' },
    'post.delete_msg': { zh: '確定要刪除這個帖子嗎？此操作無法復原。', en: 'Are you sure you want to delete this post? This cannot be undone.' },
    'post.delete_confirm': { zh: '刪除', en: 'Delete' },
    'post.reply_to': { zh: '↩ 回覆 @', en: '↩ Reply to @' },
    'post.just_now': { zh: '剛剛', en: 'just now' },
    'post.minutes_ago': { zh: '分鐘前', en: 'min ago' },
    'post.hours_ago': { zh: '小時前', en: 'hr ago' },
    'post.days_ago': { zh: '天前', en: 'd ago' },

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
    'chatroom.my_posts': { zh: '我的文章', en: 'My Posts' },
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

    // 安全頁 (safety.html)
    'safety.title': { zh: '⛑️ 行山安全資訊', en: '⛑️ Hiking Safety' },
    'safety.subtitle': { zh: '出發前，先了解天氣警告及安全須知', en: 'Check weather warnings and safety info before you go' },
    'safety.loading': { zh: '正在載入...', en: 'Loading...' },
    'safety.loading_sub': { zh: '請稍候', en: 'Please wait' },
    'safety.refresh': { zh: '🔄 更新', en: '🔄 Refresh' },
    'safety.updated_at': { zh: '更新時間：', en: 'Updated: ' },
    'safety.warnings_title': { zh: '現時生效警告', en: 'Active Warnings' },
    'safety.no_warnings': { zh: '目前沒有任何天氣警告', en: 'No active weather warnings' },
    'safety.issued': { zh: '發出時間', en: 'Issued' },
    'safety.no_hike': { zh: '不宜行山', en: 'Avoid Hiking' },
    'safety.status_safe': { zh: '現時天氣良好，適合行山', en: 'Weather is fine, safe to hike' },
    'safety.status_safe_sub': { zh: '目前沒有任何天氣警告生效，請仍注意個人安全', en: 'No warnings in force. Stay safe and enjoy your hike!' },
    'safety.status_danger': { zh: '現時不建議行山', en: 'Hiking Not Recommended' },
    'safety.status_danger_sub': { zh: '有惡劣天氣警告生效，請留在室內，待警告解除後再出發', en: 'Severe weather warning in force. Stay indoors until warnings are lifted.' },
    'safety.status_caution': { zh: '請留意天氣警告', en: 'Weather Advisory in Effect' },
    'safety.status_caution_sub': { zh: '現有警告生效，行山前請評估風險並保持警覺', en: 'Warnings are active. Assess risks carefully before heading out.' },
    'safety.error': { zh: '無法獲取天氣資訊', en: 'Unable to fetch weather data' },
    'safety.error_sub': { zh: '請檢查網絡連接或稍後再試', en: 'Check your connection or try again later' },
    'safety.emergency_title': { zh: '緊急聯絡', en: 'Emergency Contacts' },
    'safety.contact_police': { zh: '警察/救護/消防', en: 'Police / Ambulance / Fire' },
    'safety.contact_rescue': { zh: '山嶺搜救隊', en: 'Mountain Search & Rescue' },
    'safety.contact_hko': { zh: '香港天文台熱線', en: 'HK Observatory Hotline' },
    'safety.contact_afcd': { zh: '漁護署郊野公園', en: 'AFCD Country Parks' },
    'safety.tips_title': { zh: '行山安全貼士', en: 'Hiking Safety Tips' },
    'safety.tip1': { zh: '出發前告知家人或朋友你的路線及預計回程時間', en: 'Inform family or friends of your route and expected return time' },
    'safety.tip2': { zh: '每人每小時至少飲用 500ml 水，避免脫水', en: 'Drink at least 500ml of water per hour to avoid dehydration' },
    'safety.tip3': { zh: '雷暴警告生效時，立即下山並遠離山頂及孤立樹木', en: 'Descend immediately during thunderstorm warnings; avoid hilltops and isolated trees' },
    'safety.tip4': { zh: '紅色或黑色暴雨警告期間，切勿行山，山泥傾瀉風險極高', en: 'Never hike during Red or Black rainstorm warnings — landslide risk is extremely high' },
    'safety.tip5': { zh: '遇到緊急情況，撥打 999 並告知你的位置（可用 GPS 座標）', en: 'In an emergency, call 999 and provide your location (GPS coordinates if possible)' },
    'safety.tip6': { zh: '穿著合適行山鞋及衣物，攜帶急救包及手電筒', en: 'Wear proper hiking shoes and clothing; bring a first aid kit and torch' },
    'safety.ref_title': { zh: '警告代碼參考', en: 'Warning Code Reference' },
    'safety.ref_sub': { zh: '以下警告生效時，系統建議暫緩行山', en: 'Hiking is not recommended when any of the following warnings are in force' },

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