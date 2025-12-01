/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */

// Initialize and add the map
let map1, map2, map3;
let marker1, marker2, marker3;

function clearMaps() {
    if (marker1) marker1.setMap(null);
    if (marker2) marker2.setMap(null);
    if (marker3) marker3.setMap(null);
    const hkCenter = { lat: 22.3193, lng: 114.1694 };

    if (map1) { map1.setCenter(hkCenter); map1.setZoom(12); }
    if (map2) { map2.setCenter(hkCenter); map2.setZoom(12); }
    if (map3) { map3.setCenter(hkCenter); map3.setZoom(12); }

    document.getElementById("map1").innerHTML = "";
    document.getElementById("map2").innerHTML = "";
    document.getElementById("map3").innerHTML = "";
}

async function initMap() {
    const { Map } = await google.maps.importLibrary("maps");
    const hkCenter = { lat: 22.3193, lng: 114.1694 };

    map1 = new Map(document.getElementById("map1"), { center: hkCenter, zoom: 12 });
    map2 = new Map(document.getElementById("map2"), { center: hkCenter, zoom: 12 });
    map3 = new Map(document.getElementById("map3"), { center: hkCenter, zoom: 12 });
}

async function updateMaps(locations) {
    const { Geocoder } = await google.maps.importLibrary("geocoding");
    const geocoder = new Geocoder();

    if (marker1) marker1.setMap(null);
    if (marker2) marker2.setMap(null);
    if (marker3) marker3.setMap(null);

    for (let i = 0; i < 3; i++) {
        if (i >= locations.length) break;

        geocoder.geocode({ address: locations[i] + ", 香港" }, (results, status) => {
            if (status === "OK" && results[0]) {
                const location = results[0].geometry.location;

                switch (i) {
                    case 0:
                        map1.setCenter(location);
                        marker1 = new google.maps.Marker({ map: map1, position: location, title: locations[i] });
                        break;
                    case 1:
                        map2.setCenter(location);
                        marker2 = new google.maps.Marker({ map: map2, position: location, title: locations[i] });
                        break;
                    case 2:
                        map3.setCenter(location);
                        marker3 = new google.maps.Marker({ map: map3, position: location, title: locations[i] });
                        break;
                }
            }
        });
    }
}

// 卡片內大地圖：顯示完整路線 + 起點
async function initCardMap(mapElement, startPoint, geomWkt = '') {
    if (!mapElement) return;

    const { Map } = await google.maps.importLibrary("maps");

    const hkCenter = { lat: 22.3193, lng: 114.1694 };
    const map = new Map(mapElement, {
        center: hkCenter,
        zoom: 12,
        mapTypeControl: false,
        streetViewControl: false
    });

    // 畫紅色完整路線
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
            console.warn("WKT 解析失敗:", e);
        }
    }

    // 起點標記
    if (startPoint && !startPoint.includes('附近') && !startPoint.includes('乘車')) {
        const { Geocoder } = await google.maps.importLibrary("geocoding");
        const geocoder = new Geocoder();
        geocoder.geocode({ address: startPoint + ", 香港" }, (results, status) => {
            if (status === "OK" && results[0]) {
                const pos = results[0].geometry.location;
                map.setCenter(pos);
                new google.maps.Marker({
                    map: map,
                    position: pos,
                    title: startPoint
                });
            }
        });
    }
}