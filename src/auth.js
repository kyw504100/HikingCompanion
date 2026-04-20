// 用戶認證系統

const ADMIN_USERNAME = 'admin';

function initAdminAccount() {
    const users = JSON.parse(localStorage.getItem('hikingUsers') || '{}');
    if (!users[ADMIN_USERNAME]) {
        users[ADMIN_USERNAME] = { username: ADMIN_USERNAME, password: 'admin123', isAdmin: true, createdAt: new Date().toISOString() };
        localStorage.setItem('hikingUsers', JSON.stringify(users));
    }
}

function isAdmin() {
    const user = getCurrentUser();
    return user && user.username === ADMIN_USERNAME;
}

// 獲取當前登入用戶
function getCurrentUser() {
    const userJson = localStorage.getItem('currentUser');
    return userJson ? JSON.parse(userJson) : null;
}

// 檢查是否已登入
function isLoggedIn() {
    return getCurrentUser() !== null;
}

// 註冊新用戶
function signUp(username, password) {
    if (!username || !password) {
        const errorMsg = window.i18n ? window.i18n.t('login.error_empty') : '請輸入用戶名和密碼';
        return { success: false, message: errorMsg };
    }
    
    if (username.length < 3) {
        const errorMsg = window.i18n ? window.i18n.t('signup.username_length') : '用戶名至少需要3個字符';
        return { success: false, message: errorMsg };
    }
    
    if (password.length < 6) {
        const errorMsg = window.i18n ? window.i18n.t('signup.password_length') : '密碼至少需要6個字符';
        return { success: false, message: errorMsg };
    }
    
    // 獲取所有用戶
    const users = JSON.parse(localStorage.getItem('hikingUsers') || '{}');
    
    // 不允許注冊 admin 用戶名
    if (username.toLowerCase() === ADMIN_USERNAME) {
        return { success: false, message: '此用戶名不可使用' };
    }

    // 檢查用戶名是否已存在
    if (users[username]) {
        const errorMsg = window.i18n ? window.i18n.t('signup.error_username_exists') : '用戶名已存在';
        return { success: false, message: errorMsg };
    }
    
    // 創建新用戶
    users[username] = {
        username: username,
        password: password, // 實際應用中應該加密
        createdAt: new Date().toISOString()
    };
    
    localStorage.setItem('hikingUsers', JSON.stringify(users));
    const successMsg = window.i18n ? window.i18n.t('signup.success') : '註冊成功！';
    return { success: true, message: successMsg };
}

// 登入
function login(username, password) {
    if (!username || !password) {
        const errorMsg = window.i18n ? window.i18n.t('login.error_empty') : '請輸入用戶名和密碼';
        return { success: false, message: errorMsg };
    }
    
    const users = JSON.parse(localStorage.getItem('hikingUsers') || '{}');
    const user = users[username];
    
    if (!user) {
        const errorMsg = window.i18n ? window.i18n.t('login.error_invalid') : '用戶名不存在';
        return { success: false, message: errorMsg };
    }
    
    if (user.password !== password) {
        const errorMsg = window.i18n ? window.i18n.t('login.error_invalid') : '密碼錯誤';
        return { success: false, message: errorMsg };
    }
    
    // 保存當前登入用戶
    localStorage.setItem('currentUser', JSON.stringify({ username: username }));
    const successMsg = window.i18n ? window.i18n.t('login.success') : '登入成功！';
    return { success: true, message: successMsg };
}

// 登出
function logout() {
    localStorage.removeItem('currentUser');
    const successMsg = window.i18n ? window.i18n.t('common.logout') : '已登出';
    return { success: true, message: successMsg };
}

// 注銷帳號
function deleteAccount() {
    const user = getCurrentUser();
    if (!user) return { success: false, message: '未登入' };
    if (user.username === ADMIN_USERNAME) return { success: false, message: 'Admin 帳號不可注銷' };

    const users = JSON.parse(localStorage.getItem('hikingUsers') || '{}');
    delete users[user.username];
    localStorage.setItem('hikingUsers', JSON.stringify(users));

    // 清除該用戶所有數據
    localStorage.removeItem(`hikingChatHistory_${user.username}`);
    localStorage.removeItem(`hikingFavorites_${user.username}`);
    localStorage.removeItem('currentUser');

    return { success: true };
}

// 獲取用戶的聊天歷史
function getUserChatHistory() {
    const user = getCurrentUser();
    if (!user) return [];
    
    const key = `hikingChatHistory_${user.username}`;
    const history = localStorage.getItem(key);
    return history ? JSON.parse(history) : [];
}

// 保存用戶的聊天歷史
function saveUserChatHistory(history) {
    const user = getCurrentUser();
    if (!user) return;
    
    const key = `hikingChatHistory_${user.username}`;
    try {
        localStorage.setItem(key, JSON.stringify(history));
    } catch (e) {
        // localStorage 已滿，移除最舊的幾條記錄後重試
        console.warn('localStorage 已滿，嘗試清理舊記錄...', e);
        const trimmed = history.slice(-20); // 只保留最近 20 條
        try {
            localStorage.setItem(key, JSON.stringify(trimmed));
        } catch (e2) {
            console.error('儲存聊天歷史失敗:', e2);
        }
    }
}

// 清空用戶的聊天歷史
function clearUserChatHistory() {
    const user = getCurrentUser();
    if (!user) return;
    
    const key = `hikingChatHistory_${user.username}`;
    localStorage.removeItem(key);
}

// 檢查登入狀態並重定向
function requireLogin(redirectTo = '../index.html') {
    if (!isLoggedIn()) {
        const alertMsg = window.i18n ? window.i18n.t('modal.login_required_msg') : '請先登入才能使用智能行山助手';
        alert(alertMsg);
        window.location.href = redirectTo;
        return false;
    }
    return true;
}

// 收藏路線
function saveTrailToFavorites(trail) {
    const user = getCurrentUser();
    if (!user) {
        const errorMsg = window.i18n ? window.i18n.t('card.favorite_login_first') : '請先登入';
        return { success: false, message: errorMsg };
    }
    
    const key = `hikingFavorites_${user.username}`;
    let favorites = JSON.parse(localStorage.getItem(key) || '[]');
    
    // 檢查是否已收藏（根據路線名稱）
    const exists = favorites.some(fav => fav.name === trail.name);
    if (exists) {
        const errorMsg = window.i18n ? window.i18n.t('card.favorite_exists') : '已經收藏過此路線';
        return { success: false, message: errorMsg };
    }
    
    // 添加時間戳
    trail.savedAt = new Date().toISOString();
    favorites.unshift(trail); // 添加到開頭
    
    localStorage.setItem(key, JSON.stringify(favorites));
    const successMsg = window.i18n ? window.i18n.t('card.favorite_add') : '收藏成功！';
    return { success: true, message: successMsg };
}

// 取消收藏路線
function removeTrailFromFavorites(trailName) {
    const user = getCurrentUser();
    if (!user) return { success: false, message: '請先登入' };
    
    const key = `hikingFavorites_${user.username}`;
    let favorites = JSON.parse(localStorage.getItem(key) || '[]');
    
    favorites = favorites.filter(fav => fav.name !== trailName);
    
    localStorage.setItem(key, JSON.stringify(favorites));
    const successMsg = window.i18n ? window.i18n.t('card.favorite_remove') : '已取消收藏';
    return { success: true, message: successMsg };
}

// 獲取用戶的收藏列表
function getUserFavorites() {
    const user = getCurrentUser();
    if (!user) return [];
    
    const key = `hikingFavorites_${user.username}`;
    return JSON.parse(localStorage.getItem(key) || '[]');
}

// 檢查路線是否已收藏
function isTrailFavorited(trailName) {
    const favorites = getUserFavorites();
    return favorites.some(fav => fav.name === trailName);
}