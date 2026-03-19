<?php

$url_weatherReport = 'https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=en'; 
$url_tempMaxmin = 'https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_since_midnight_maxmin.csv'; 
$url_windGustAvg10min = 'https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_10min_wind.csv';
$url_uvAvg15min = 'https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_15min_uvindex.csv';

function blockSuggestion(bool $useLocalTest=false, string $localFilePath=""):bool{
  $activewarning = getCurrentWeatherWarning('en', $useLocalTest, $localFilePath);
  $blockList = ['WRAINR','WRAINB','TC3','TC8NE','TC8SE','TC8SW','TC8NW','TC9','TC10','WL','WTS','WFNTSA','WTCPRE8','WMSGNL'];
  foreach ($activewarning as $statementCode => $internalCode) {
    if (in_array($internalCode, $blockList)) {
      return true; // Block hiking suggestion
    }
  }
  return false; // Allow hiking suggestion
}

function getCurrentWeatherWarning(string $lang,bool $useLocalTest=false,string $localFilePath=""):array{
  // Connect to HKO API
  if ($useLocalTest) {
    // LOCAL TESTING MODE - use your own JSON file
    $jsonContent = file_get_contents($localFilePath);
    }
  else{
    $url_warning = 'https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=warnsum&lang=' . $lang;
    $jsonContent = false;
    $ch = curl_init($url_warning);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
    curl_setopt($ch, CURLOPT_TIMEOUT, 10);
    curl_setopt($ch, CURLOPT_USERAGENT, 'HikingTrailSuggestionBot/1.0');
    curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, true);
    $jsonContent = curl_exec($ch);
  }

  if ($jsonContent === false) {
    die("Error: Unable to fetch data from HKO API.\n");
  }
  // Decode JSON
  $data = json_decode($jsonContent, true);
  echo "HKO Weather Warning Summary (JSON)\n";
  //echo "Fetched from: " . $url_warning . "\n";
  echo "Retrieved at: " . date('Y-m-d H:i:s') . "\n\n";

  if (empty($data)) {
    echo "No weather warnings are in force right now.\n";
  } 
  else {
    echo "ACTIVE WARNINGS (" . count($data) . "):\n\n";
    foreach ($data as $code => $warning) {
      echo "• " . htmlspecialchars($warning['name']) . "\n";
      echo "  Code          : " . htmlspecialchars($code) . "\n";
      echo "  Internal Code : " . htmlspecialchars($warning['code'] ?? 'N/A') . "\n";
      if (!empty($warning['type'])) {
        echo "  Type          : " . htmlspecialchars($warning['type']) . "\n";
      }
      echo "  Action        : " . htmlspecialchars($warning['actionCode']) . "\n";
      echo "  Issued        : " . htmlspecialchars($warning['issueTime']) . "\n";
      echo "  Updated       : " . htmlspecialchars($warning['updateTime']) . "\n";
      if (!empty($warning['expireTime'])) {
        echo "  Expires       : " . htmlspecialchars($warning['expireTime']) . "\n";
      }
      echo str_repeat("-", 50) . "\n\n";
    }
  }
  echo "Data retrieved successfully!\n";
  $activeWarnings = [];
    foreach ($data as $statementCode => $warning) {
        $internalCode = $warning['code'] ?? '';
        $activeWarnings[$statementCode] = $internalCode;
    }

  return $activeWarnings;
}

function getRegionalHourlyReadings(string $lang, bool $useLocalTest = false, string $localFilePath = ''): array {
    if ($useLocalTest) {
      // === LOCAL TESTING MODE ===
      $jsonContent = @file_get_contents($localFilePath);
      if ($jsonContent === false) {
        return [];
      }
    } 
    else {
      // === LIVE API MODE ===
      $url = 'https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=rhrread&lang=' . $lang;
        
      $ch = curl_init($url);
      curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
      curl_setopt($ch, CURLOPT_TIMEOUT, 15);
      curl_setopt($ch, CURLOPT_USERAGENT, 'HikingTrailSuggestionBot/1.0');
      curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, true);
      $jsonContent = curl_exec($ch);
      if ($jsonContent === false) {
        return [];
      }
    }

    $data = json_decode($jsonContent, true);
    return $data ?? [];
}
?>
