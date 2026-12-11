## 多圖測試

| 模型 | 提示詞 | think | 選圖 | 張數 | 核心分 | 感知(3) | 推論(2) | 全對率 | 單張判讀 | 漏標籤 | 亂標籤/幻覺 | 解析失敗 | 延遲(s) | 輸入tok | 輸出tok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gemma4:e2b | open | off | kf3_bbox | 3 | 1.0/4 | - | - | 0/5 | - | - | 2/5 | 0/5 | 1.9 | 1305 | 401 |
| gemma4:e2b | struct | off | kf3_bbox | 3 | 3.1/5 | 1.9 | 1.2 | 0/10 | 70% | 6/10 | 1/10 | 0/10 | 0.9 | 1634 | 262 |
| gemma4:e2b | struct | off | kf3_raw | 3 | 3.6/5 | 2.0 | 1.6 | 0/10 | 78% | 5/10 | 3/10 | 0/10 | 0.9 | 1634 | 247 |
| gemma4:e2b | struct | off | uniform5_bbox | 5 | 2.2/5 | 1.9 | 0.3 | 0/10 | 87% | 10/10 | 0/10 | 0/10 | 1.2 | 2469 | 348 |
| gemma4:e2b | struct | off | uniform5_raw | 5 | 1.1/5 | 1.1 | 0.0 | 0/10 | 62% | 10/10 | 0/10 | 0/10 | 1.1 | 2469 | 341 |
| gemma4:e2b | struct | off | uniform8_bbox | 8 | 1.3/5 | 1.2 | 0.1 | 0/10 | 73% | 10/10 | 2/10 | 0/10 | 1.5 | 3721 | 480 |
| gemma4:e2b | struct | off | uniform8_raw | 8 | 1.0/5 | 1.0 | 0.0 | 0/10 | 63% | 10/10 | 2/10 | 0/10 | 1.4 | 3721 | 442 |
| gemma4:e2b | struct | off | kfctx8_bbox | 8 | 1.5/5 | 1.2 | 0.3 | 0/10 | 46% | 10/10 | 0/10 | 0/10 | 1.6 | 3720 | 468 |
| gemma4:e2b | struct | off | kfctx8_raw | 8 | 1.3/5 | 1.1 | 0.2 | 0/10 | 46% | 9/10 | 0/10 | 0/10 | 1.5 | 3720 | 469 |
| gemma4:e2b | struct | on | kf3_bbox | 3 | 3.1/5 | 1.8 | 1.3 | 0/10 | 80% | 8/10 | 3/10 | 0/10 | 4.0 | 1636 | 1211 |
| gemma4:e2b | struct | on | kf3_raw | 3 | 3.3/5 | 2.1 | 1.2 | 1/10 | 98% | 10/10 | 4/10 | 0/10 | 3.8 | 1636 | 1194 |
| gemma4:e2b | struct | on | uniform5_bbox | 5 | 3.0/5 | 2.1 | 0.9 | 0/10 | 81% | 7/10 | 2/10 | 0/10 | 4.3 | 2471 | 1358 |
| gemma4:e2b | struct | on | uniform5_raw | 5 | 1.8/5 | 1.3 | 0.5 | 0/10 | 70% | 8/10 | 6/10 | 0/10 | 4.2 | 2471 | 1304 |
| gemma4:e2b | struct | on | uniform8_bbox | 8 | 3.3/5 | 2.3 | 1.0 | 3/10 | 73% | 5/10 | 3/10 | 0/10 | 4.7 | 3723 | 1516 |
| gemma4:e2b | struct | on | uniform8_raw | 8 | 1.3/5 | 1.2 | 0.1 | 0/10 | 55% | 8/10 | 5/10 | 0/10 | 4.4 | 3723 | 1475 |
| gemma4:e2b | struct | on | kfctx8_bbox | 8 | 1.0/5 | 1.0 | 0.0 | 0/10 | 51% | 10/10 | 2/10 | 0/10 | 4.5 | 3722 | 1524 |
| gemma4:e2b | struct | on | kfctx8_raw | 8 | 1.4/5 | 1.1 | 0.3 | 0/10 | 51% | 10/10 | 4/10 | 0/10 | 4.7 | 3722 | 1536 |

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
