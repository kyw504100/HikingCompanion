/**
 * @license
 * Copyright 2019 Google LLC. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */


// Initialize and add the map
let map;


async function initMap() {
  const {Geocoder} = await google.maps.importLibrary("geocoding");
  const geocoder = new Geocoder();
  const address = "鷹巢山自然教育徑 (九龍小森林)"; // Replace with your desired location name
  
  geocoder.geocode({ address: address }, (results, status) => {
    if (status === "OK") {
      const location = results[0].geometry.location;
      const map1 = new google.maps.Map(document.getElementById("map1"), {
        center: location,
        zoom: 15,
      });
      const map2 = new google.maps.Map(document.getElementById("map2"), {
        center: location,
        zoom: 15,
      });
      const map3 = new google.maps.Map(document.getElementById("map3"), {
        center: location,
        zoom: 15,
      });
      new google.maps.Marker({
        map: map1,
        position: location,
      });
      new google.maps.Marker({
        map: map2,
        position: location,
      });
      new google.maps.Marker({
        map: map3,
        position: location,
      });
    } 
    else {
      console.error("Geocode was not successful for the following reason: " + status);
    }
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

initMap();