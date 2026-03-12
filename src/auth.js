// 用戶認證系統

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
        return { success: false, message: '用戶名和密碼不能為空' };
    }
    
    if (username.length < 3) {
        return { success: false, message: '用戶名至少需要3個字符' };
    }
    
    if (password.length < 6) {
        return { success: false, message: '密碼至少需要6個字符' };
    }
    
    // 獲取所有用戶
    const users = JSON.parse(localStorage.getItem('hikingUsers') || '{}');
    
    // 檢查用戶名是否已存在
    if (users[username]) {
        return { success: false, message: '用戶名已存在' };
    }
    
    // 創建新用戶
    users[username] = {
        username: username,
        password: password, // 實際應用中應該加密
        createdAt: new Date().toISOString()
    };
    
    localStorage.setItem('hikingUsers', JSON.stringify(users));
    return { success: true, message: '註冊成功！' };
}

// 登入
function login(username, password) {
    if (!username || !password) {
        return { success: false, message: '請輸入用戶名和密碼' };
    }
    
    const users = JSON.parse(localStorage.getItem('hikingUsers') || '{}');
    const user = users[username];
    
    if (!user) {
        return { success: false, message: '用戶名不存在' };
    }
    
    if (user.password !== password) {
        return { success: false, message: '密碼錯誤' };
    }
    
    // 保存當前登入用戶
    localStorage.setItem('currentUser', JSON.stringify({ username: username }));
    return { success: true, message: '登入成功！' };
}

// 登出
function logout() {
    localStorage.removeItem('currentUser');
    return { success: true, message: '已登出' };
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
    localStorage.setItem(key, JSON.stringify(history));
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
        alert('請先登入才能使用智能行山助手');
        window.location.href = redirectTo;
        return false;
    }
    return true;
}
