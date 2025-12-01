function parseTrailData(markdownText) {
    const trails = [];
    console.log('原始文本:', markdownText);
    
    // 嘗試多種格式分割
    let sections = markdownText.split(/### \*\*\d+\. /);
    
    if (sections.length <= 1) {
        sections = markdownText.split(/### \d+\. /);
    }
    
    if (sections.length <= 1) {
        sections = markdownText.split(/(?=\n\d+\. )/);
    }
    
    for (let i = 1; i < sections.length && i <= 3; i++) {
        const section = sections[i];
        const trail = {};
        console.log(`處理第${i}段:`, section);
        
        // 提取路線名稱和起點
        let titleMatch = section.match(/\(起點:\s*([^)]+)\)/);
        let nameMatch = section.match(/^([^\n]+)/);
        
        if (titleMatch && nameMatch) {
            trail.startPoint = titleMatch[1].trim();
            
            let rawName = nameMatch[1]
                .replace(/\*+/g, '')
                .replace(/\d+\.\s*/, '')
                .replace(/\s*\([^)]*\)\s*\(起點:[^)]*\).*$/, '')
                .trim();
            
            if (rawName.includes('外界稱為') || rawName.includes('外界對這路線的統稱')) {
                rawName = rawName.split(/\s*\(/)[0].trim();
            }
            
            trail.name = rawName;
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
        
        // 關鍵修改：正確傳 startPoint 和 geom_wkt
        card.addEventListener('click', (event) => {
            if (!event.target.closest('.card-map')) {
                const point = trail.startPoint || trail.name || '香港';
                toggleCard(card, point, trail.geom_wkt || '');
            }
        });
        
        cardsContainer.appendChild(card);
    });
}

// 關鍵修改：接受 geom_wkt 參數
function toggleCard(card, startPoint = '香港島', geomWkt = '') {
    const isExpanded = card.classList.contains('expanded');
    
    document.querySelectorAll('.trail-card').forEach(c => {
        c.classList.remove('expanded');
    });
    
    if (!isExpanded) {
        card.classList.add('expanded');
        const mapElement = card.querySelector('.card-map');
        setTimeout(() => {
            initCardMap(mapElement, startPoint, geomWkt);  // 傳 geom_wkt 進去！
        }, 300);
    }
}

// 關鍵修改：接受 geom_wkt 參數
async function initCardMap(mapElement, startPoint, geomWkt = '') {
    if (!mapElement || !startPoint) return;
    
    const { Map } = await google.maps.importLibrary("maps");
    const { Geocoder } = await google.maps.importLibrary("geocoding");
    const geocoder = new Geocoder();
    
    const hkCenter = { lat: 22.3193, lng: 114.1694 };
    
    const map = new Map(mapElement, {
        center: hkCenter,
        zoom: 12,
    });

    // === 新增：畫出真實路線（紅色粗線）===
    if (geomWkt && geomWkt.includes('LINESTRING')) {
        try {
            const coords = geomWkt
                .replace(/^LINESTRING\s*\(/i, '')
                .replace(')', '')
                .split(',')
                .map(p => {
                    const [lng, lat] = p.trim().split(/\s+/).map(Number);
                    return { lat, lng };
                })
                .filter(p => !isNaN(p.lat) && !isNaN(p.lng));

            if (coords.length > 1) {
                const polyline = new google.maps.Polyline({
                    path: coords,
                    geodesic: true,
                    strokeColor: '#d4380d',
                    strokeOpacity: 0.9,
                    strokeWeight: 6
                });
                polyline.setMap(map);

                const bounds = new google.maps.LatLngBounds();
                coords.forEach(c => bounds.extend(c));
                map.fitBounds(bounds);
                map.setZoom(map.getZoom() - 1);
            }
        } catch (e) {
            console.warn("WKT 解析失敗:", geomWkt, e);
        }
    }

    // 原本的起點定位（保留）
    let searchAddress = startPoint;
    if (startPoint.includes('附近') || startPoint.includes('乘車') || startPoint.includes('步行')) {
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
            map.setCenter(hkCenter);
        }
    });
}