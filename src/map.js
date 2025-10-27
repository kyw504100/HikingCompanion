/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */


// Initialize and add the map
let map1, map2, map3;
let marker1, marker2, marker3;

function clearMaps(){
    if(marker1) marker1.setMap(null);
    if(marker2) marker2.setMap(null);
    if(marker3) marker3.setMap(null);
    // 香港中心位置
    const hkCenter = { lat: 22.3193, lng: 114.1694 };

    if(map1){
        map1.setCenter(hkCenter);
        map1.setZoom(12);
       }
    if (map2) {
        map2.setCenter(hkCenter);
        map2.setZoom(12);
    }
    if (map3) {
        map3.setCenter(hkCenter);
        map3.setZoom(12);
    }
    
    
    document.getElementById("map1").innerHTML = "";
    document.getElementById("map2").innerHTML = "";
    document.getElementById("map3").innerHTML = "";
}

async function initMap() {
  const { Map } = await google.maps.importLibrary("maps");
    
    // 香港中心位置
    const hkCenter = { lat: 22.3193, lng: 114.1694 };
    
    map1 = new Map(document.getElementById("map1"), {
        center: hkCenter,
        zoom: 12,
    });
    
    map2 = new Map(document.getElementById("map2"), {
        center: hkCenter,
        zoom: 12,
    });
    
    map3 = new Map(document.getElementById("map3"), {
        center: hkCenter,
        zoom: 12,
    });
  /**  The location of Uluru
  const position = { lat: -25.344, lng: 131.031 };
  // Request needed libraries.
  //@ts-ignore
  const { Map } = await google.maps.importLibrary("maps");
  const { AdvancedMarkerElement } = await google.maps.importLibrary("marker");

  // The map, centered at Uluru
  map = new Map(document.getElementById("map"), {
    zoom: 4,
    center: position,
    mapId: "DEMO_MAP_ID",
  });

  // The marker, positioned at Uluru
  const marker = new AdvancedMarkerElement({
    map: map,
    position: position,
    title: "Uluru",
  });*/
}

// 更新地圖標記
async function updateMaps(locations) {
    const { Geocoder } = await google.maps.importLibrary("geocoding");
    const geocoder = new Geocoder();
    
    // 清除舊標記
    if (marker1) marker1.setMap(null);
    if (marker2) marker2.setMap(null);
    if (marker3) marker3.setMap(null);
    
    // 更新三個地圖
    for (let i = 0; i < 3; i++) {
        if (i >= locations.length) break;
        
        geocoder.geocode({ address: locations[i] + ", 香港" }, (results, status) => {
            if (status === "OK" && results[0]) {
                const location = results[0].geometry.location;
                
                switch(i) {
                    case 0:
                        map1.setCenter(location);
                        marker1 = new google.maps.Marker({
                            map: map1,
                            position: location,
                            title: locations[i]
                        });
                        break;
                    case 1:
                        map2.setCenter(location);
                        marker2 = new google.maps.Marker({
                            map: map2,
                            position: location,
                            title: locations[i]
                        });
                        break;
                    case 2:
                        map3.setCenter(location);
                        marker3 = new google.maps.Marker({
                            map: map3,
                            position: location,
                            title: locations[i]
                        });
                        break;
                }
            } else {
                console.error(`地址解析失敗: ${locations[i]}`, status);
            }
        });
    }
}