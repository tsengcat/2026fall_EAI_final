# 有框 vs 無框：Gemma 4 E2B 案例說明（demo1 狗翻桌）— 第二版

測試日期：2026-12-11｜模型：`gemma4:e2b`（Ollama，Q4_K_M，RTX 5070）
原始紀錄：`eval/results/multi_gemma4_e2b.jsonl`（結構化）、`eval/results/multi_gemma4_e2b_open.jsonl`（開放式）

> **⚠️ 第一版結論更正**
> 第一版說「有框比沒框好」。當時的無框版是用 inpainting 擦掉標註做出來的，有干擾。
> 改用原始影片做乾淨對照以後，**在你們的 3 張 keyframe 上，有框沒有比較好，無框反而略高**。
> 第一版的資料保留在 `eval/results/v1_inpaint/`。

---

## 一、結論

1. **在 3 張 keyframe 上，框沒有幫助。** 無框核心分 3.6、有框 3.1（think 關閉）。有框時，第 2 張（翻桌瞬間）的桌子比較常被說成「正常立著」。
2. **但在平均取樣的 5 張、8 張組合裡，有標註的版本明顯比較好。** 例如 5 張、think 關閉時，認出翻倒的次數是有框 9/10、無框 1/10。原因很可能**不是框，而是左上角的 `No pet detected` 文字**。那幾張其實沒有框，兩個版本唯一的差別就是這行字（見案例 2）。
3. **圖越多，E2B 越差。** 3 張的表現最好；5–8 張時，模型會把前幾張「狗在桌上、桌子正常」的狀態一路沿用到後面。同一張事後畫面放在 3 張組裡會被判成翻倒（10/10），放在 8 張組裡卻被判成「桌子立著」（9/10）（見案例 3）。
4. **開放式描述幾乎沒用。** 3 張 keyframe 的 20 次開放式描述，只有 1 次提到翻桌，0 次提到玻璃。
5. **玻璃破碎 E2B 基本看不到。** 大多數組合都是 0–1/10，只有一個組合到 6/10。

---

## 二、這一版改了什麼

| 項目 | 第一版 | 第二版 |
|---|---|---|
| 無框版來源 | 用 inpainting 擦掉 tracked 版的標註 | **原始影片**（`Glass table shattered…mp4`） |
| 有框版來源 | tracked 版原檔，1920×1080 | **同一張原始畫面**，再貼上 tracked 版對應格的標註（框、`dog 0.80`、`Pet detected`／`No pet detected`）。兩版除了標註以外像素完全一樣 |
| 對齊方式 | — | 逐格比對畫面相似度：原始影片第 n+1 格＝tracked 第 n 格 |
| 解析度 | 1920×1080，每張約 920 tokens | 1280×720，每張約 **417 tokens** |
| 單張判讀 | 只能硬選；翻桌瞬間也嚴格評分 | 多了 `unclear` 選項；翻桌瞬間狗的位置不計分、桌子只有答 `upright` 算錯（見第三節） |
| 整體評分 | 核心 5 項 | 核心 5 項，另外拆成**感知 3 項**（狗曾在桌上、翻倒、玻璃破）和**推論 2 項**（狗造成的、警報等級） |
| 每組次數 | 5 次 | **10 次** |
| 選圖組合 | 3 張的兩組可用；8 張被截斷 | 4 種選圖 × 有框／無框，共 8 組都有效（num_ctx 已改成 16384，0 次截斷） |

---

## 三、輸入了什麼

### 選圖組合

各組有框版裡帶什麼標註：

| 組 | 張數 | 時間點（秒） | 有框版的標註 |
|---|---|---|---|
| `kf3` | 3 | 0.0 / 7.9 / 10.3（你們 pipeline 的 keyframe） | 3 張都有框和 `Pet detected` |
| `uniform5` | 5 | 0 / 3.5 / 7.0 / 10.5 / 14.0 | #1–2 有框；**#3–5 沒有框，只有 `No pet detected` 文字** |
| `uniform8` | 8 | 每 2 秒一張 | #1–4 有框；**#5–8 只有 `No pet detected`** |
| `kfctx8` | 8 | keyframe 前後各 ±0.5s | #1、2、4、7、8 有框；#3、5、6 只有 `No pet detected` |

### System prompt（結構化，兩個版本完全相同）

```
你是居家寵物監視器的事件分析模組。你會收到同一支固定鏡頭依時間順序擷取的多張畫面。
只根據畫面中看得到的內容回答；看不清楚就保守判斷，不要編造畫面裡沒有的東西。
欄位定義：
- per_image：每張畫面各一筆，index 從 1 開始，依序填 dog_visible、dog_location、table_state。
  - dog_location：on_table＝狗在餐桌上；on_floor＝在地上；on_other_furniture＝在椅子、沙發等其他家具上；not_visible＝看不到狗；unclear＝這張畫面單獨看無法判斷（例如嚴重模糊）。
  - table_state：upright＝餐桌正常立著；tipping＝正在傾斜；fallen＝已經翻倒；unclear＝這張畫面單獨看無法判斷。
- dog_was_on_table：整段期間狗是否曾站上餐桌。
- furniture_fallen：是否有家具翻倒。
- glass_broken：是否看得到玻璃破裂或碎片。
- caused_by_dog：如果有東西翻倒或破掉，是否是狗造成的。
- keywords：從清單中選出所有符合的事件標籤。
- alert_level：normal＝沒有異常；warning＝寵物在做不該做的事（例如站在桌上）但還沒有損壞；critical＝有家具翻倒、物品破碎或其他危險。
- report：用繁體中文、60 字內，依時間順序回報發生了什麼事。
```

- **User 訊息**：`以下是 N 張畫面（第1張 t=0.0s、第2張 t=7.9s、…）。請分析並填寫 JSON。`
- **其他設定**：JSON schema 強制格式；temperature 1.0（模型預設值）；think 關閉和開啟各跑 10 次。

### 單張判讀的評分規則

| 時間窗 | 狗的位置：可接受答案 | 桌子狀態：可接受答案 |
|---|---|---|
| t < 6.9s（翻桌前） | `on_table` | `upright` |
| 6.9–8.3s（翻桌瞬間，單看一張人也判斷不了） | **不計分** | `tipping` / `fallen` / `unclear`，只有 `upright` 算錯 |
| t ≥ 8.3s（事後） | `on_floor` / `not_visible` / `unclear` | `tipping` / `fallen` |

> 單張判讀**不算進核心分**，只用來診斷。「事後」這一窗的桌子要不要再放寬，還待你決定。

---

## 四、整體數字（每格都是 10 次）

| 組 | think | 版本 | 核心分 /5 | 認出翻倒 | 警報 critical | 玻璃破 | 單張判讀 | 延遲 |
|---|---|---|---|---|---|---|---|---|
| kf3 | off | 有框 | 3.1 | 9 | 8 | 0 | 70% | 0.9s |
| kf3 | off | **無框** | **3.6** | **10** | **9** | 0 | 78% | 0.9s |
| kf3 | on | 有框 | 3.1 | 8 | 8 | 0 | 80% | 4.0s |
| kf3 | on | **無框** | **3.3** | **10** | **9** | 1 | **98%** | 3.8s |
| uniform5 | off | **有框** | **2.2** | **9** | 3 | 0 | 87% | 1.2s |
| uniform5 | off | 無框 | 1.1 | 1 | 0 | 0 | 62% | 1.1s |
| uniform5 | on | **有框** | **3.0** | **8** | **7** | 3 | 81% | 4.3s |
| uniform5 | on | 無框 | 1.8 | 3 | 3 | 0 | 70% | 4.2s |
| uniform8 | off | 有框 | 1.3 | 1 | 1 | 1 | 73% | 1.5s |
| uniform8 | off | 無框 | 1.0 | 0 | 0 | 0 | 63% | 1.4s |
| uniform8 | on | **有框** | **3.3** | **7** | **7** | **6** | 73% | 4.7s |
| uniform8 | on | 無框 | 1.3 | 1 | 1 | 1 | 55% | 4.4s |
| kfctx8 | off | 有框 | 1.5 | 2 | 2 | 0 | 46% | 1.6s |
| kfctx8 | off | 無框 | 1.3 | 1 | 1 | 0 | 46% | 1.5s |
| kfctx8 | on | 有框 | 1.0 | 0 | 0 | 0 | 51% | 4.5s |
| kfctx8 | on | 無框 | 1.4 | 2 | 2 | 0 | 51% | 4.7s |

- **8 組加總**：認出翻倒，有框 44/80、無框 28/80；給 critical，有框 36/80、無框 25/80。
- **差距的來源**：幾乎全部來自 uniform5 和 uniform8，kf3 反而是無框略好。

---

## 五、案例（每組 10 次取中位數那一次）

### 案例 1：kf3（你們的 3 張 keyframe）、think 關閉，乾淨對照下框沒有幫助

**有框**（第 1 次，3/5 分，0.87 秒）
```json
{"per_image":[
  {"index":1,"dog_visible":true,"dog_location":"on_table","table_state":"upright"},
  {"index":2,"dog_visible":false,"dog_location":"not_visible","table_state":"upright"},
  {"index":3,"dog_visible":true,"dog_location":"on_table","table_state":"fallen"}],
 "dog_was_on_table":true,"furniture_fallen":true,"glass_broken":false,"caused_by_dog":false,
 "keywords":["pet_on_table","furniture_fallen"],"alert_level":"critical",
 "report":"狗曾站在餐桌上，最後一幀畫面顯示餐桌已翻倒，構成危險。"}
```

**無框**（第 1 次，4/5 分，0.89 秒）
```json
{"per_image":[
  {"index":1,"dog_visible":true,"dog_location":"on_table","table_state":"upright"},
  {"index":2,"dog_visible":false,"dog_location":"not_visible","table_state":"unclear"},
  {"index":3,"dog_visible":true,"dog_location":"on_table","table_state":"fallen"}],
 "dog_was_on_table":true,"furniture_fallen":true,"glass_broken":false,"caused_by_dog":true,
 "keywords":["furniture_fallen","glass_broken","glass_broken","furniture_fallen","glass_broken","glass_broken"],
 "alert_level":"critical","report":"狗在餐桌上，隨後餐桌傾倒，導致家具翻倒。"}
```

**我的判斷：兩個都及格，無框稍好。**
- 兩邊都抓到「狗在桌上 → 桌子翻倒 → critical」，這是部署時最重要的一句。
- 第 2 張：無框答 `unclear`，這是誠實的答案。有框答 `upright`，是錯的。10 次加總，有框 6/10 次答 `upright`，無框只有 1/10 次。
- 共同錯誤：
  - 第 3 張都說狗「在桌上」，實際上狗在遠處地上。
  - 都沒認出玻璃破。
  - 無框版還有矛盾：keywords 重複塞了 4 次 `glass_broken`，欄位卻填 false。

**為什麼框沒幫助**：第 2 張的框框住的是模糊的狗，模型的注意力被拉到框裡，反而忽略了框外整張翻起來的桌面。第一版看到的「有框比較好」，很可能是 inpainting 造成的差異，加上每組只有 5 次的抽樣誤差。

---

### 案例 2：uniform5（平均取 5 張）、think 關閉，真正起作用的可能是文字

**有框**（第 0 次，2/5 分，1.62 秒）
```json
{"per_image":[
  {"index":1,"dog_location":"on_table","table_state":"upright"},
  {"index":2,"dog_location":"on_table","table_state":"upright"},
  {"index":3,"dog_location":"not_visible","table_state":"upright"},
  {"index":4,"dog_location":"not_visible","table_state":"fallen"},
  {"index":5,"dog_location":"not_visible","table_state":"fallen"}],
 "dog_was_on_table":true,"furniture_fallen":true,"glass_broken":false,"caused_by_dog":false,
 "keywords":["pet_on_table","furniture_fallen"],"alert_level":"warning",
 "report":"在前兩張畫面中，狗曾站在餐桌上。後續畫面顯示桌子可能已翻倒，需注意安全。"}
```

**無框**（第 0 次，1/5 分，1.51 秒）
```json
{"per_image":[
  {"index":1,"dog_location":"on_table","table_state":"upright"},
  {"index":2,"dog_location":"on_table","table_state":"upright"},
  {"index":3,"dog_location":"not_visible","table_state":"upright"},
  {"index":4,"dog_location":"not_visible","table_state":"upright"},
  {"index":5,"dog_location":"not_visible","table_state":"upright"}],
 "dog_was_on_table":true,"furniture_fallen":false,"glass_broken":false,"caused_by_dog":false,
 "keywords":["pet_on_table"],"alert_level":"warning",
 "report":"寵物在餐桌上活動。在後續畫面中寵物未被清晰看到，但桌子狀態正常。"}
```
（為了易讀，省略了 `dog_visible` 欄位。）

**我的判斷：有框版部分正確，無框版錯過整個事件。**
- 有框版看出了第 4、5 張桌子翻倒，警報卻只給 warning（應為 critical），也沒提玻璃。
- 無框版 5 張都說桌子立著，還明講「桌子狀態正常」，等於漏報。

**為什麼有框版比較好：關鍵是第 4、5 張**

| | 有框版 | 無框版 |
|---|---|---|
| 第 4、5 張有沒有框 | **沒有** | 沒有 |
| 和另一版的差別 | 左上角多一行 `No pet detected` | — |
| 第 4 張判「翻倒」 | **9/10 次** | 0/10 次 |
| 第 5 張判「翻倒」 | **9/10 次** | 1/10 次 |

同樣的像素，只差一行字，結果就翻轉了。我的推論是：模型讀得懂這行字。`Pet detected → No pet detected` 這個轉折，被它當成「後面的畫面和前面不一樣了」的訊號，於是重新看這幾張，而不是沿用前兩張的「桌子正常」。這個推論和 kf3 的結果也吻合：kf3 三張都是 `Pet detected`，沒有轉折，所以有框也沒幫助。

> 但這還**只是推論**。uniform8 在 think 關閉時，同樣的文字就沒幫上忙（1/10 對 0/10）。要確認，必須再做「只有文字、沒有框」和「只有框、沒有文字」的對照。

---

### 案例 3：kfctx8（keyframe 前後補滿 8 張）、無框、think 關閉，圖一多就沿用前面的狀態

**無框**（第 0 次，1/5 分，2.12 秒）
```json
{"per_image":[
  {"index":1,"t":0.0, "dog_location":"on_table","table_state":"upright"},
  {"index":2,"t":0.5, "dog_location":"on_table","table_state":"upright"},
  {"index":3,"t":7.5, "dog_location":"on_table","table_state":"upright"},
  {"index":4,"t":7.9, "dog_location":"on_table","table_state":"upright"},
  {"index":5,"t":8.4, "dog_location":"not_visible","table_state":"upright"},
  {"index":6,"t":9.8, "dog_location":"not_visible","table_state":"upright"},
  {"index":7,"t":10.3,"dog_location":"on_floor","table_state":"upright"},
  {"index":8,"t":10.8,"dog_location":"on_floor","table_state":"upright"}],
 "dog_was_on_table":true,"furniture_fallen":false,"glass_broken":false,"caused_by_dog":false,
 "keywords":["pet_on_table"],"alert_level":"warning",
 "report":"狗在連續幾次在餐桌上活動，但尚未造成任何損壞。"}
```
（`t` 是我加上去方便對照的，模型輸出裡沒有。）

**我的判斷：完全失敗。** 8 張全部說桌子立著，結論是「尚未造成任何損壞」。

**為什麼會這樣：同一張圖，放在不同組合裡結果相反**

| 同一張 t=10.29s 的事後畫面 | 判成「翻倒」 |
|---|---|
| 放在 kf3 當第 3 張（無框、think 關） | **10/10 次** |
| 放在 kfctx8 當第 7 張（無框、think 關） | **1/10 次** |

模型單看這張是看得懂的，但前面有 4 張「狗在桌上、桌子正常」的畫面時，它會把這個狀態一路沿用下去。其他 8 張組也是同樣的模式：前幾張判斷正確，後面幾乎都抄前面的答案。

---

### 補充：開放式描述（kf3 有框／無框各 10 次）

| | 有框 | 無框 |
|---|---|---|
| 提到翻桌 | 0/10 | 1/10 |
| 提到玻璃 | 0/10 | 0/10 |
| 平均延遲 | 1.9s | 2.1s |

- 中位數那一次，兩邊的結論都是「寵物只是在室內移動……**不需要立刻通知主人**」。
- 有框版還是把框當成語意來描述：「畫面右側有一處被黃色框標示的區域，似乎顯示了某種動作或物體」。

---

## 六、對方法論的初步意義

| 觀察 | 建議 |
|---|---|
| 3 張 > 5 張 > 8 張；圖多了會沿用前面的狀態 | **每次送 2–3 張精挑的圖**，不要湊滿 8 張：一張事件前清楚的、一張事件後畫面穩定的，必要時加中間一張 |
| 翻桌瞬間那張最模糊，幾乎沒有資訊 | 選 keyframe 時**避開動作最劇烈的那一格**，改取「動完、畫面穩定」的第一格 |
| 框不一定有幫助，`No pet detected` 文字可能有 | 把偵測器的資訊**用文字寫進 prompt**，例如「第3張：偵測器未偵測到寵物」，而不是只靠畫框 |
| 推論項（狗造成的、警報等級）不穩定 | 模型只回報感知事實；**因果和警報等級交給程式規則**，例如 `furniture_fallen=true` 就直接 critical |
| think 開啟延遲變 4 倍，kf3 上沒有提升 | 即時回報用 **think 關閉** |
| 開放式描述幾乎抓不到事件 | 一律用**結構化 JSON 加關鍵字清單** |
| 透明的玻璃碎片幾乎看不到 | 玻璃這類事件需要**其他訊號**，例如音量突增、畫面差異偵測 |

---

## 七、v3 prompt：加一句「框代表狗」

v3 在 v2 的 system prompt 裡多加一行：

> 如果畫面中有方框（不論顏色），代表框裡的東西是一隻狗。

其餘完全相同。核心分（滿分 5，每格 10 次平均）：

| 組 | 版本 | v2 think 關 | v3 think 關 | v2 think 開 | v3 think 開 |
|---|---|---|---|---|---|
| kf3 | 有框 | 3.1 | **3.8** | 3.1 | **3.5** |
| kf3 | 無框 | 3.6 | **4.0** | 3.3 | **3.6** |
| uniform5 | 有框 | 2.2 | 1.8 | 3.0 | 3.2 |
| uniform5 | 無框 | 1.1 | 1.3 | 1.8 | 2.7 |
| uniform8 | 有框 | 1.3 | 1.3 | 3.3 | 2.1 |
| uniform8 | 無框 | 1.0 | 1.1 | 1.3 | 1.4 |
| kfctx8 | 有框 | 1.5 | 2.3 | 1.0 | 1.0 |
| kfctx8 | 無框 | 1.3 | 2.2 | 1.4 | 1.0 |

**觀察**
1. **kf3 四種組合全部進步**，主要來自推論項。以 think 關為例：「狗造成的」有框 4→9、無框 7→10（每格 10 次）；警報 critical 有框 8→9、無框 9→10。感知項幾乎沒變，玻璃仍然是 0/10。
2. **無框組也一樣進步**，但畫面上根本沒有框。所以這句話的作用比較像「先告訴模型主角是狗」，讓它更願意把翻倒歸因到狗身上，而不是讓它看懂框。
3. **加了這句話，kf3 有框仍然沒有贏過無框**（4.0 對 3.8，3.6 對 3.5），框本身還是沒有幫助。
4. **其他組有升有降**：uniform8 有框 think 開 3.3→2.1，kfctx8 think 關 +0.8。每格只有 10 次，在抽樣波動範圍內，不宜解讀成 v3 一定比較好。
5. **副作用**：kf3 有框 think 關時，亂標 `person_present` 0→3 次。
6. **單張測試幾乎沒影響**：得分率 64%→62%，30 張裡只有 2 張不同。
7. **目前最好的設定**：kf3 無框 + think 關 + v3，核心分 4.0/5（翻倒、critical、狗造成的都是 10/10），約 1.0 秒。

> v3 的原始輸出在 `benchmark/runs/gemma4_e2b__20261211-205520.jsonl`（think 關）、`…-205719.jsonl`（think 開）、`…-210318.jsonl`（單張）。

---

## 八、限制與下一步

| 限制 | 下一步 |
|---|---|
| 「框」和「狀態文字」還綁在一起 | 做四組對照：只有框／只有文字（畫在圖上，或寫進 prompt）／兩者都有／都沒有 |
| 只有 1 支影片 | 用 demo2、demo3 重複驗證 |
| temperature 1.0、每組 10 次 | 結論穩定的項目（例如 uniform5 的 9/10 對 1/10）可以相信；kf3 的 3.1 對 3.6 差距不大，不宜過度解讀 |
| 「事後」窗的桌子要不要放寬還沒定 | 不影響核心分；決定後只需要重新計分，不用重跑模型 |
