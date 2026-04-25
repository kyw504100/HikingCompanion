function parseTrailData(markdownText) {
    const trails = [];
    console.log('原始文本:', markdownText);
    
    // 固定格式分割：### **1. 路線名稱**
    let sections = markdownText.split(/### \*\*\d+\. /);
    
    console.log('分割結果:', sections.length, '個段落');
    
    for (let i = 1; i < sections.length && i <= 3; i++) {
        const section = sections[i];
        const trail = {};
        console.log(`處理第${i}段:`, section);
        
        // 提取路線名稱和起點 - 固定格式：路線名稱** (起點: 起點名稱)
        const titleMatch = section.match(/^([^*]+)\*\*\s*\(起點:\s*([^)]+)\)/);
        if (titleMatch) {
            trail.name = titleMatch[1].trim();
            trail.startPoint = titleMatch[2].trim();
        }
        
        // 按行分割並提取資訊 - 固定格式
        const lines = section.split('\n');
        lines.forEach(line => {
            const cleanLine = line.replace(/[*#．]+/g, '').trim();
            
            if (cleanLine.includes('難度﹕')) {
                trail.difficulty = cleanLine.split('﹕')[1]?.trim() || '未知';
            } else if (cleanLine.includes('路線﹕')) {
                trail.route = cleanLine.split('﹕')[1]?.trim() || '未知';
            } else if (cleanLine.includes('長度＆時長﹕')) {
                trail.length = cleanLine.split('﹕')[1]?.trim() || '未知';
            } else if (cleanLine.includes('交通﹕')) {
                trail.transport = cleanLine.split('﹕')[1]?.trim() || '未知';
            } else if (cleanLine.includes('特色﹕')) {
                trail.features = cleanLine.split('﹕')[1]?.trim() || '未知';
            }
        });
        
        console.log('解析結果:', trail);
        
        if (trail.name && trail.startPoint) {
            trails.push(trail);
            console.log(`成功解析第${i}條路線:`, trail.name);
        } else {
            console.log(`第${i}條路線解析失敗:`, { name: trail.name, startPoint: trail.startPoint });
        }
    }
    
    console.log('最終trails:', trails);
    return trails;
}

function createTrailCards(trails, container) {
    const cardsContainer = container || document.getElementById('trail-cards');
    if (!cardsContainer) return;
    
    // 獲取當前語言
    const currentLang = window.i18n ? window.i18n.getCurrentLanguage() : 'zh';
    
    // 獲取翻譯文字
    const difficultyLabel = window.i18n ? window.i18n.t('card.difficulty') : '難度';
    const startPointLabel = window.i18n ? window.i18n.t('card.start_point') : '起點';
    const clickHint = window.i18n ? window.i18n.t('card.click_hint') : '點擊查看詳細資料';
    const routeLabel = window.i18n ? window.i18n.t('card.route') : '路線';
    const lengthLabel = window.i18n ? window.i18n.t('card.length_duration') : '長度＆時長';
    const transportLabel = window.i18n ? window.i18n.t('card.transport') : '交通';
    const featuresLabel = window.i18n ? window.i18n.t('card.features') : '特色';
    const startImgLabel = window.i18n ? window.i18n.t('card.start_img_label') : '📍 起點參考';
    const endImgLabel = window.i18n ? window.i18n.t('card.end_img_label') : '🏁 終點參考';
    
    trails.forEach((trail, index) => {
        const card = document.createElement('div');
        card.className = 'trail-card';
        
        // 處理不同數據格式（RAG vs V3）
        const name = trail.name || trail.Trail_name_Ch || '未知路線';
        const difficulty = trail.difficulty || trail.Difficult_Ch || '未知';
        const startPoint = trail.startPoint || trail.start_point || '未知';
        const route = trail.route || `${startPoint} → ${name}`;
        const length = trail.length || '未知';
        const transport = trail.transport || '未知';
        const features = trail.features || trail.introduction_Ch || '未知';
        
        const addHttps = (url) => {
            if (!url) return '';
            const firstUrl = url.trim().split(/\s+/)[0];
            if (!firstUrl) return '';
            if (firstUrl.startsWith('http://') || firstUrl.startsWith('https://')) return firstUrl;
            return 'https://' + firstUrl;
        };
        
        const startingImg = addHttps(trail.starting_image_path);
        const endingImg = addHttps(trail.ending_image_path);
        
        // 檢查是否已收藏
        const isFavorited = isTrailFavorited(name);
        const heartIcon = isFavorited ? '❤️' : '♡';
        const heartClass = isFavorited ? 'favorited' : '';
        
        card.innerHTML = `
            <div class="card-header">
                <div class="card-title">${escapeHtml(name)}</div>
                <button class="favorite-btn ${heartClass}" onclick="toggleFavorite(event, this)" data-trail='${JSON.stringify(trail).replace(/'/g, "&apos;")}'>
                    ${heartIcon}
                </button>
            </div>
            <div class="card-basic-info">
                <span><strong>${difficultyLabel}:</strong> ${escapeHtml(difficulty)}</span>
                <span><strong>${startPointLabel}:</strong> ${escapeHtml(startPoint)}</span>
            </div>
            <div class="click-hint">${clickHint}</div>
            <div class="card-details">
                <div class="detail-grid">
                    ${route ? `
                    <div class="detail-block">
                        <div class="detail-label">${routeLabel}</div>
                        <div class="detail-value">${escapeHtml(route)}</div>
                    </div>` : ''}
                    ${length ? `
                    <div class="detail-block">
                        <div class="detail-label">${lengthLabel}</div>
                        <div class="detail-value">${escapeHtml(length)}</div>
                    </div>` : ''}
                    ${transport ? `
                    <div class="detail-block detail-block-wide">
                        <div class="detail-label">${transportLabel}</div>
                        <div class="detail-value">${escapeHtml(transport)}</div>
                    </div>` : ''}
                    ${features ? `
                    <div class="detail-block detail-block-wide">
                        <div class="detail-label">${featuresLabel}</div>
                        <div class="detail-value">${escapeHtml(features)}</div>
                    </div>` : ''}
                </div>
                ${(startingImg || endingImg) ? `
                <div class="detail-section">
                    <div class="detail-section-title">圖片參考</div>
                    <div class="trail-img-grid">
                        ${startingImg ? `
                        <div class="trail-img-wrap">
                            <span class="trail-img-label">${startImgLabel}</span>
                            <img src="${startingImg}" alt="起點" class="trail-img"
                                 onclick="event.stopPropagation(); openLightbox('${startingImg}', '${startImgLabel}')"
                                 onerror="this.closest('.trail-img-wrap').style.display='none'">
                        </div>` : ''}
                        ${endingImg ? `
                        <div class="trail-img-wrap">
                            <span class="trail-img-label">${endImgLabel}</span>
                            <img src="${endingImg}" alt="終點" class="trail-img"
                                 onclick="event.stopPropagation(); openLightbox('${endingImg}', '${endImgLabel}')"
                                 onerror="this.closest('.trail-img-wrap').style.display='none'">
                        </div>` : ''}
                    </div>
                </div>` : ''}
                <div class="detail-section">
                    <div class="detail-section-title">路線地圖</div>
                    <div class="card-map" id="cardMap${index + 1}" onclick="event.stopPropagation();"></div>
                </div>
            </div>
        `;
        
        card.addEventListener('click', (event) => {
            if (!event.target.closest('.card-map') && !event.target.closest('.favorite-btn')) {
                toggleCard(card, startPoint, trail.geom_wkt || '');
            }
        });
        
        cardsContainer.appendChild(card);
    });
}

function toggleCard(card, startPoint, geomWkt = '') {
    const isExpanded = card.classList.contains('expanded');
    
    if (!isExpanded) {
        card.classList.add('expanded');
        const mapElement = card.querySelector('.card-map');
        setTimeout(() => {
            initCardMap(mapElement, startPoint, geomWkt);
        }, 300);
    } else {
        card.classList.remove('expanded');
    }
}

async function initCardMap(mapElement, startPoint, geomWkt = '') {
    if (!mapElement || !startPoint) return;
    
    const hkCenter = [22.3193, 114.1694];
    const map = L.map(mapElement).setView(hkCenter, 12);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);
    
    // 優先使用RAG的真實geom_wkt數據
    if (geomWkt && geomWkt.includes('LINESTRING')) {
        try {
            console.log('使用RAG真實路線數據:', geomWkt);
            const coords = geomWkt
                .replace(/^LINESTRING\s*\(/i, '')
                .replace(')', '')
                .split(',')
                .map(p => {
                    const [lng, lat] = p.trim().split(/\s+/).map(Number);
                    return [lat, lng];
                })
                .filter(p => !isNaN(p[0]) && !isNaN(p[1]));

            if (coords.length > 1) {
                const polyline = L.polyline(coords, {
                    color: '#d4380d',
                    weight: 6,
                    opacity: 0.9
                }).addTo(map);
                
                L.marker(coords[0], {
                    icon: L.icon({
                        iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
                        shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                        iconSize: [25, 41],
                        iconAnchor: [12, 41],
                        popupAnchor: [1, -34],
                        shadowSize: [41, 41]
                    })
                }).addTo(map).bindPopup(`<b>起點:</b> ${startPoint}`);
                
                const endPoint = coords[coords.length - 1];
                L.marker(endPoint, {
                    icon: L.icon({
                        iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
                        shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                        iconSize: [25, 41],
                        iconAnchor: [12, 41],
                        popupAnchor: [1, -34],
                        shadowSize: [41, 41]
                    })
                }).addTo(map).bindPopup('<b>終點</b>');
                
                map.fitBounds(polyline.getBounds(), { padding: [20, 20] });
                return;
            }
        } catch (e) {
            console.warn('RAG路線解析失敗:', e);
        }
    }
    
    // 後備：使用V3的模擬數據
    console.log('使用V3模擬路線數據');
    const trailData = getTrailCoordinates(startPoint);
    
    if (trailData.coordinates && trailData.coordinates.length > 0) {
        const polyline = L.polyline(trailData.coordinates, {
            color: '#d4380d',
            weight: 6,
            opacity: 0.8
        }).addTo(map);
        
        L.marker(trailData.coordinates[0], {
            icon: L.icon({
                iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
                shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                iconSize: [25, 41],
                iconAnchor: [12, 41],
                popupAnchor: [1, -34],
                shadowSize: [41, 41]
            })
        }).addTo(map).bindPopup(`<b>起點:</b> ${startPoint}`);
        
        const endPoint = trailData.coordinates[trailData.coordinates.length - 1];
        L.marker(endPoint, {
            icon: L.icon({
                iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
                shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/0.7.7/images/marker-shadow.png',
                iconSize: [25, 41],
                iconAnchor: [12, 41],
                popupAnchor: [1, -34],
                shadowSize: [41, 41]
            })
        }).addTo(map).bindPopup('<b>終點</b>');
        
        map.fitBounds(polyline.getBounds(), { padding: [20, 20] });
    } else {
        const startCoords = getLocationCoordinates(startPoint);
        L.marker(startCoords).addTo(map).bindPopup(`<b>${startPoint}</b>`);
        map.setView(startCoords, 14);
    }
}

// V3的模擬路線數據（後備使用）
function getTrailCoordinates(startPoint) {
    console.log('尋找路線數據:', startPoint);
    
    const mockTrails = {
        '石澳': { name: '龍脊', coordinates: [[22.2461, 114.2536], [22.2489, 114.2578], [22.2512, 114.2634], [22.2534, 114.2689]] },
        '龍脊': { name: '龍脊', coordinates: [[22.2461, 114.2536], [22.2489, 114.2578], [22.2512, 114.2634], [22.2534, 114.2689]] },
        '大潭': { name: '大潭水塘', coordinates: [[22.2234, 114.2156], [22.2267, 114.2189], [22.2298, 114.2223], [22.2234, 114.2156]] },
        '山頂': { name: '太平山頂環迴步行徑', coordinates: [[22.2706, 114.1492], [22.2723, 114.1456], [22.2745, 114.1423], [22.2706, 114.1492]] },
        '太平山': { name: '太平山頂環迴步行徑', coordinates: [[22.2706, 114.1492], [22.2723, 114.1456], [22.2745, 114.1423], [22.2706, 114.1492]] },
        '城門': { name: '城門水塘', coordinates: [[22.3967, 114.1344], [22.3989, 114.1378], [22.4012, 114.1412], [22.3967, 114.1344]] },
        '獅子山': { name: '獅子山', coordinates: [[22.3456, 114.1789], [22.3489, 114.1823], [22.3523, 114.1856]] },
        '飛鵝山': { name: '飛鵝山', coordinates: [[22.3234, 114.2456], [22.3267, 114.2489], [22.3298, 114.2523]] },
        '沙田': { name: '道風山徑', coordinates: [[22.3817, 114.1878], [22.3834, 114.1895], [22.3817, 114.1878]] },
        '火炭': { name: '九肚山自然徑', coordinates: [[22.3967, 114.1944], [22.3989, 114.1978], [22.4012, 114.2012], [22.3817, 114.1878]] }
    };
    
    for (const [key, trail] of Object.entries(mockTrails)) {
        if (startPoint.includes(key)) {
            console.log('匹配到路線:', trail.name);
            return trail;
        }
    }
    
    return { name: '預設路線', coordinates: [[22.3193, 114.1694], [22.3223, 114.1724], [22.3253, 114.1754]] };
}

function getLocationCoordinates(locationName) {
    const locations = {
        '石澳': [22.2461, 114.2536], '大潭': [22.2234, 114.2156], '山頂': [22.2706, 114.1492],
        '太平山': [22.2706, 114.1492], '城門': [22.3967, 114.1344], '沙田': [22.3817, 114.1878],
        '火炭': [22.3967, 114.1944], '獅子山': [22.3456, 114.1789], '飛鵝山': [22.3234, 114.2456]
    };
    
    for (const [key, coords] of Object.entries(locations)) {
        if (locationName.includes(key)) return coords;
    }
    
    return [22.3193, 114.1694];
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 收藏功能
function toggleFavorite(event, button) {
    event.stopPropagation();
    
    const trailData = JSON.parse(button.getAttribute('data-trail'));
    const trailName = trailData.name || trailData.Trail_name_Ch;
    
    if (button.classList.contains('favorited')) {
        const result = removeTrailFromFavorites(trailName);
        if (result.success) {
            button.classList.remove('favorited');
            button.textContent = '♡';
            const message = window.i18n ? window.i18n.t('card.favorite_remove') : '已取消收藏';
            showToast(message);
        }
    } else {
        const result = saveTrailToFavorites(trailData);
        if (result.success) {
            button.classList.add('favorited');
            button.textContent = '❤️';
            const message = window.i18n ? window.i18n.t('card.favorite_add') : '收藏成功！';
            showToast(message);
        } else {
            showToast(result.message);
        }
    }
}

// 顯示提示消息
function showToast(message) {
    const toast = document.createElement('div');
    toast.className = 'toast-message';
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.classList.add('show');
    }, 10);
    
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 2000);
}

function openLightbox(src, label) {
    let overlay = document.getElementById('imgLightbox');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.id = 'imgLightbox';
        overlay.className = 'lightbox-overlay';
        overlay.innerHTML = `
            <div class="lightbox-box" onclick="event.stopPropagation()">
                <div class="lightbox-label" id="lightboxLabel"></div>
                <img id="lightboxImg" src="" alt="">
            </div>
        `;
        overlay.addEventListener('click', () => overlay.classList.remove('active'));
        document.body.appendChild(overlay);
    }
    document.getElementById('lightboxImg').src = src;
    document.getElementById('lightboxLabel').textContent = label;
    overlay.classList.add('active');
}
