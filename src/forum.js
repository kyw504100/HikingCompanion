// Forum data management using localStorage

const FORUM_KEY = 'hikingForum_posts';

function getAllPosts() {
    return JSON.parse(localStorage.getItem(FORUM_KEY) || '[]');
}

function savePosts(posts) {
    localStorage.setItem(FORUM_KEY, JSON.stringify(posts));
}

function createPost(title, content, tag) {
    const user = getCurrentUser();
    if (!user) return null;
    const posts = getAllPosts();
    const post = {
        id: Date.now().toString(),
        title,
        content,
        tag: tag || '一般',
        author: user.username,
        createdAt: new Date().toISOString(),
        comments: []
    };
    posts.unshift(post);
    savePosts(posts);
    return post;
}

function getPost(id) {
    return getAllPosts().find(p => p.id === id) || null;
}

function addComment(postId, content, replyTo = null) {
    const user = getCurrentUser();
    if (!user) return null;
    const posts = getAllPosts();
    const post = posts.find(p => p.id === postId);
    if (!post) return null;
    const comment = {
        id: Date.now().toString(),
        author: user.username,
        content,
        replyTo,   // { commentId, author } or null
        createdAt: new Date().toISOString()
    };
    post.comments.push(comment);
    savePosts(posts);
    return comment;
}

function deletePost(postId) {
    const user = getCurrentUser();
    if (!user) return false;
    let posts = getAllPosts();
    const post = posts.find(p => p.id === postId);
    if (!post) return false;
    if (post.author !== user.username && !isAdmin()) return false;
    posts = posts.filter(p => p.id !== postId);
    savePosts(posts);
    return true;
}

function seedDemoData() {
    if (getAllPosts().length > 0) return;
    const demo = [
        {
            id: '1',
            title: '🏔️ 第一次行麥理浩徑第一段，有咩要注意？',
            content: '聽講麥理浩徑第一段係初學者首選，但我完全冇行山經驗，想問下大家有咩建議？需要帶咩裝備？大概要幾耐？',
            tag: '問題',
            author: 'HikingNewbie',
            createdAt: new Date(Date.now() - 86400000 * 2).toISOString(),
            comments: [
                { id: 'c1', author: 'TrailMaster88', content: '第一段大概3-4小時，建議帶足夠水（最少1.5L）、防曬、行山鞋。起點係北潭涌，終點係萬宜水庫東壩，風景超靚！', replyTo: null, createdAt: new Date(Date.now() - 86400000).toISOString() },
                { id: 'c2', author: 'MountainGirl', content: '同意！另外建議早上出發，避開正午太陽。帶埋行山杖會輕鬆好多。', replyTo: { commentId: 'c1', author: 'TrailMaster88' }, createdAt: new Date(Date.now() - 3600000 * 20).toISOString() },
                { id: 'c3', author: 'HikingNewbie', content: '多謝兩位！我會早啲出發，仲會帶行山杖試下 😊', replyTo: { commentId: 'c2', author: 'MountainGirl' }, createdAt: new Date(Date.now() - 3600000 * 18).toISOString() }
            ]
        },
        {
            id: '2',
            title: '🌅 龍脊日出打卡攻略分享',
            content: '上個週末去咗龍脊睇日出，真係超值！同大家分享一下時間表同注意事項。凌晨4點半出發，5點半到山頂，日出大概6點15分，整個過程非常順利。',
            tag: '分享',
            author: 'SunriseChaser',
            createdAt: new Date(Date.now() - 86400000 * 5).toISOString(),
            comments: [
                { id: 'c4', author: 'PhotoHiker', content: '龍脊日出真係一流！請問你係搭幾號巴士去？', replyTo: null, createdAt: new Date(Date.now() - 86400000 * 4).toISOString() },
                { id: 'c5', author: 'SunriseChaser', content: '搭9號巴士去石澳，再行上去大約30分鐘。記得帶頭燈！', replyTo: { commentId: 'c4', author: 'PhotoHiker' }, createdAt: new Date(Date.now() - 86400000 * 3).toISOString() }
            ]
        },
        {
            id: '3',
            title: '🥾 推薦幾條適合帶小朋友行的路線',
            content: '想帶7歲小朋友去行山，有冇人推薦難度低、風景靚、路程唔太長嘅路線？最好有廁所設施。',
            tag: '推薦',
            author: 'FamilyHiker',
            createdAt: new Date(Date.now() - 86400000 * 7).toISOString(),
            comments: [
                { id: 'c6', author: 'KidsTrail', content: '大埔滘自然護理區非常適合！有多條顏色路線，最短係黃色路線約1.5小時，有廁所同燒烤場，小朋友好鍾意。', replyTo: null, createdAt: new Date(Date.now() - 86400000 * 6).toISOString() },
                { id: 'c7', author: 'WeekendDad', content: '城門水塘都幾好，路平坦，仲可以睇到猴子！小朋友一定開心。', replyTo: null, createdAt: new Date(Date.now() - 86400000 * 5).toISOString() }
            ]
        }
    ];
    savePosts(demo);
}
