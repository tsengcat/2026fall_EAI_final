## 多圖測試

| 模型 | 提示詞 | think | 選圖 | 張數 | 核心分 | 全對率 | 單張判讀 | 漏標籤 | 亂標籤/幻覺 | 解析失敗 | 延遲(s) | 輸入tok | 輸出tok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma4:e2b | open | off | kf_bbox | 3 | 1.4/4 | 0/5 | - | -/5 | 0/5 | 0/5 | 2.2 | 2850 | 421 |
| gemma4:e2b | open | off | kf_clean | 3 | 1.8/4 | 0/5 | - | -/5 | 1/5 | 0/5 | 2.5 | 2850 | 477 |
| gemma4:e2b | open | off | uniform5 | 5 | 1.6/4 | 0/5 | - | -/5 | 1/5 | 0/5 | 2.6 | 4715 | 485 |
| gemma4:e2b | open | off | uniform8 | 8 | 1.4/4 | 0/5 | - | -/5 | 3/5 | 0/5 | 2.8 | 7512 | 511 |
| gemma4:e2b | open | off | kf_context8 | 8 | 1.2/4 | 0/5 | - | -/5 | 1/5 | 0/5 | 2.7 | 7511 | 485 |
| gemma4:e2b | struct | off | kf_bbox | 3 | 2.4/5 | 0/5 | 67% | 5/5 | 3/5 | 0/5 | 1.1 | 3147 | 201 |
| gemma4:e2b | struct | off | kf_clean | 3 | 1.6/5 | 0/5 | 83% | 5/5 | 4/5 | 0/5 | 1.1 | 3147 | 200 |
| gemma4:e2b | struct | off | uniform5 | 5 | 4.4/5 | 2/5 | 82% | 4/5 | 2/5 | 0/5 | 1.7 | 5012 | 353 |
| gemma4:e2b | struct | off | uniform8 | 8 | 0.8/5 | 0/5 | 56% | 1/5 | 1/5 | 4/5 | 1.9 | 7809 | 380 |
| gemma4:e2b | struct | off | kf_context8 | 8 | 0.2/5 | 0/5 | 57% | 1/5 | 1/5 | 4/5 | 1.8 | 7808 | 379 |
| gemma4:e2b | struct | on | kf_bbox | 3 | 3.0/5 | 1/5 | 77% | 2/5 | 0/5 | 0/5 | 3.9 | 3149 | 1143 |
| gemma4:e2b | struct | on | kf_clean | 3 | 1.4/5 | 0/5 | 60% | 5/5 | 3/5 | 0/5 | 3.9 | 3149 | 1162 |
| gemma4:e2b | struct | on | uniform5 | 5 | 4.2/5 | 2/5 | 80% | 2/5 | 0/5 | 0/5 | 4.7 | 5014 | 1342 |
| gemma4:e2b | struct | on | uniform8 | 8 | 0.0/5 | 0/5 | - | 0/5 | 0/5 | 5/5 | 1.9 | 7811 | 380 |
| gemma4:e2b | struct | on | kf_context8 | 8 | 0.0/5 | 0/5 | - | 0/5 | 0/5 | 5/5 | 2.0 | 7810 | 381 |
| gemma4:e4b | open | off | kf_bbox | 3 | 2.0/4 | 0/2 | - | -/2 | 2/2 | 0/2 | 4.4 | 2850 | 571 |

## 單張感知測試：gemma4:e2b

| 欄位 | 正確率 |
|---|---|
| dog_visible | 20/30 (67%) |
| dog_on_table | 27/29 (93%) |
| furniture_fallen | 23/29 (79%) |
| glass_broken | 16/29 (55%) |
| alert_level | 11/29 (38%) |
| 平均延遲 | 0.61s |

| t | 對/總 | 錯在哪 | 模型回報 |
|---|---|---|---|
| 0.0 | 5/5 |  | 狗站在餐桌上，需要注意安全。 |
| 0.5 | 4/5 | alert_level | 一隻狗站在木桌上，場景目前正常。 |
| 1.0 | 4/5 | alert_level | 一隻狗站在木桌上，場景目前正常。 |
| 1.5 | 4/5 | alert_level | 一隻狗站在餐桌上，情況正常。 |
| 2.0 | 4/5 | alert_level | 一隻狗站在餐桌上，目前情況正常。 |
| 2.5 | 4/5 | alert_level | 一隻白狗站在木製餐桌上，場景正常。 |
| 3.0 | 4/5 | alert_level | 白狗正在餐桌上舔舐，環境正常無異常。 |
| 3.5 | 4/5 | alert_level | 白色狗在餐桌上舔舐，一切正常。 |
| 4.0 | 4/5 | alert_level | 白色狗正站在餐桌上，狀態正常，無異常或危險。 |
| 4.5 | 4/5 | alert_level | 白狗躺在玻璃桌面上，環境正常。 |
| 5.0 | 4/5 | alert_level | 一隻狗在餐桌上行走，場景正常。 |
| 5.5 | 4/5 | alert_level | 白狗站在透明桌面上，場景正常無異常。 |
| 6.0 | 4/5 | alert_level | 一隻白狗站在餐桌上，場景正常。 |
| 6.5 | 4/5 | alert_level | 一隻狗站在餐桌上，情況正常。 |
| 7.0 | 2/2 |  | 畫面中有一隻狗正在跑過餐桌上，需注意安全。 |
| 7.5 | 1/4 | dog_on_table, furniture_fallen, alert_level | 一隻貓在桌上行走，場景平靜無異常。 |
| 8.0 | 2/5 | furniture_fallen, glass_broken, alert_level | 畫面中有一隻狗在地上奔跑，環境看起來正常。 |
| 8.5 | 2/5 | furniture_fallen, glass_broken, alert_level | 畫面中有一隻狗在地上躺著，環境看起來正常。 |
| 9.0 | 1/5 | dog_visible, furniture_fallen, glass_broken, alert_level | 畫面中沒有偵測到寵物，室內家具狀態正常。 |
| 9.5 | 3/5 | dog_visible, glass_broken | 餐桌已翻倒，有家具倒塌的危險情況。 |
| 10.0 | 3/5 | dog_visible, glass_broken | 餐桌已翻倒，造成危險，請立即檢查。 |
| 10.5 | 3/5 | dog_on_table, glass_broken | 狗躺在傾倒的木桌上，情況危急，有家具翻倒。 |
| 11.0 | 3/5 | dog_visible, glass_broken | 餐桌已翻倒，情況危急，需立即檢查。 |
| 11.5 | 3/5 | furniture_fallen, glass_broken | 餐桌已翻倒，情況危急，請立即檢查。 |
| 12.0 | 3/5 | dog_visible, glass_broken | 一張木桌看起來像是被撞傷，家具處於危險狀態。 |
| 12.5 | 3/5 | dog_visible, glass_broken | 餐桌已翻倒，情況危急，請立即檢查。 |
| 13.0 | 4/5 | dog_visible | 餐桌表面有明顯的裂痕和破壞，情況危急。 |
| 13.5 | 3/5 | dog_visible, glass_broken | 餐桌已翻倒，情況危急，請立即處理。 |
| 14.0 | 3/5 | dog_visible, glass_broken | 餐桌已嚴重傾斜，情況危急，請立即處理。 |
| 14.5 | 1/5 | dog_visible, furniture_fallen, glass_broken, alert_level | 畫面顯示一個木桌表面有玻璃碎片，但未觀察到寵物或危險狀況。 |

## 單張感知測試：gemma4:e4b

| 欄位 | 正確率 |
|---|---|
| dog_visible | 19/30 (63%) |
| dog_on_table | 25/29 (86%) |
| furniture_fallen | 19/29 (66%) |
| glass_broken | 24/29 (83%) |
| alert_level | 23/29 (79%) |
| 平均延遲 | 0.74s |

| t | 對/總 | 錯在哪 | 模型回報 |
|---|---|---|---|
| 0.0 | 5/5 |  | 狗狗站在茶几上，狀況需留意，請注意安全。 |
| 0.5 | 5/5 |  | 白色狗站立在餐桌上，應注意寵物行為。 |
| 1.0 | 5/5 |  | 白色狗狗站在餐桌上，狀況正常但需注意。 |
| 1.5 | 4/5 | dog_on_table | 狗狗站在餐桌上，請注意寵物安全。 |
| 2.0 | 4/5 | dog_on_table | 白色狗狗站立在餐桌上，請留意牠的行為。 |
| 2.5 | 5/5 |  | 狗狗正站在餐桌上，請注意寵物行為。 |
| 3.0 | 5/5 |  | 狗狗正在餐桌上行走，請注意安全。 |
| 3.5 | 5/5 |  | 白色狗狗正在餐桌上，請注意牠的行為。 |
| 4.0 | 5/5 |  | 狗狗站在餐桌上，應注意引導它離開桌面。 |
| 4.5 | 4/5 | dog_on_table | 狗狗站在餐桌上，行動正常，請留意寵物行為。 |
| 5.0 | 5/5 |  | 狗狗站在餐桌上，情況尚可，請留意行為。 |
| 5.5 | 5/5 |  | 狗狗站在餐桌上，狀態正常，需留意寵物行為。 |
| 6.0 | 4/5 | dog_on_table | 狗狗站在餐桌上，請注意寵物行為安全。 |
| 6.5 | 5/5 |  | 狗狗正在餐桌上行走，請注意，建議移開寵物。 |
| 7.0 | 2/2 |  | 白色寵物正在餐桌上奔跑，請留意狀況。 |
| 7.5 | 2/4 | furniture_fallen, alert_level | 寵物在桌上活動，請留意狀況。 |
| 8.0 | 1/5 | dog_visible, furniture_fallen, glass_broken, alert_level | 畫面中無寵物可見，家具狀態正常，無明顯異常。 |
| 8.5 | 1/5 | dog_visible, furniture_fallen, glass_broken, alert_level | 畫面中未偵測到寵物，環境看起來正常。 |
| 9.0 | 1/5 | dog_visible, furniture_fallen, glass_broken, alert_level | 畫面中無寵物可見，餐桌維持正常狀態。 |
| 9.5 | 4/5 | dog_visible | 餐桌傾倒，疑似有玻璃碎裂，狀況緊急。 |
| 10.0 | 4/5 | dog_visible | 餐桌翻倒，並有玻璃碎裂，情況危險。 |
| 10.5 | 5/5 |  | 餐桌傾斜且有玻璃破碎，狗在桌上，情況危急。 |
| 11.0 | 4/5 | furniture_fallen | 餐桌上有玻璃碎裂，寵物在桌上，情況危險。 |
| 11.5 | 2/5 | furniture_fallen, glass_broken, alert_level | 畫面中無寵物活動，餐桌狀態正常。 |
| 12.0 | 1/5 | dog_visible, furniture_fallen, glass_broken, alert_level | 畫面顯示餐桌狀態正常，無寵物或明顯異常現象。 |
| 12.5 | 3/5 | dog_visible, furniture_fallen | 餐桌上玻璃有明顯破損，情況緊急需留意。 |
| 13.0 | 3/5 | dog_visible, furniture_fallen | 餐桌表面有玻璃破碎，情況危險，請注意。 |
| 13.5 | 4/5 | dog_visible | 餐桌被撞翻，有玻璃碎片散落一地，狀況危險。 |
| 14.0 | 4/5 | dog_visible | 餐桌有傾斜與玻璃碎裂，情況危險。 |
| 14.5 | 3/5 | dog_visible, furniture_fallen | 餐桌玻璃已碎裂，檢視環境安全狀況。 |
