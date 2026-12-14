# 寵物監視器影像理解 Benchmark

用來比較不同模型、不同輸入方式（有框／無框、選幾張圖、提示詞、think 開關），判讀監視器畫面的能力。
每個 case 都自帶**圖片、prompt、JSON schema、可接受答案**，可以直接丟給任何支援看圖的 LLM。

目前收錄兩支影片，共 157 個 case：

| 資料集 | 內容 | 有框／無框 | case 數 |
|---|---|---|---|
| `demo1_glass_table` | 白狗跳下玻璃餐桌、桌子翻倒、玻璃碎裂（14.8 秒） | 兩版都有 | 78 |
| `demo3_curtain_pull` | 哈士奇咬住窗簾往房間裡拖，之後放開；左下角還有第二隻狗（取前 15 秒） | **只有有框版**（沒有原始影片） | 79 |

每個資料集的輸入都分別搭配 v2、v3 兩版 prompt（見下方「Prompt 版本」）。

---

## 目錄結構

```
benchmark/
├── README.md
├── run_benchmark.py                     # 對任一 Ollama 模型跑 case 並自動計分
├── make_baseline.py                     # 把 runs/ 的結果合併成基準檔
├── compare_derived.py                   # 比較事件欄位：模型自填 vs 程式推導 vs 聯集（不呼叫模型）
├── reports/derived_comparison.md        # 上面這支的輸出
├── cases/
│   ├── demo1_glass_table.jsonl          # 一行一個 case
│   └── demo3_curtain_pull.jsonl
├── data/demo1_glass_table/
│   ├── images/
│   │   ├── kf3_bbox/ kf3_raw/           # 3 張 keyframe（有框／無框）
│   │   ├── uniform5_bbox/ uniform5_raw/ # 平均取 5 張
│   │   ├── uniform8_bbox/ uniform8_raw/ # 每 2 秒 1 張，共 8 張
│   │   ├── kfctx8_bbox/ kfctx8_raw/     # keyframe 前後各補 ±0.5 秒，共 8 張
│   │   └── single_frames_0.5s/          # 每 0.5 秒 1 張，共 30 張（單張測試用）
│   ├── prompts/                          # prompt 與 schema 的易讀副本（內容和 case 裡相同）
│   └── ground_truth_source.json          # 原始標註
├── data/demo3_curtain_pull/
│   ├── images/
│   │   ├── kf7_bbox/                    # 前 15 秒內的 7 張 keyframe
│   │   ├── uniform5_bbox/               # 0、3.5、7、10.5、14 秒
│   │   ├── uniform8_bbox/               # 每 2 秒 1 張，共 8 張
│   │   ├── refkf8_bbox/                 # 參考畫面（0 秒）+ 7 張 keyframe
│   │   ├── refkf7_bbox/                 # 參考畫面（0 秒）取代第 1 張 keyframe
│   │   ├── kf4_bbox/ kf3_bbox/          # kf7 減量：4 張、3 張 keyframe
│   │   ├── refkf4_bbox/                 # 參考畫面（0 秒）+ 3 張 keyframe
│   │   └── single_frames_0.5s/          # 0–15 秒每 0.5 秒 1 張，共 31 張
│   ├── prompts/
│   └── ground_truth_source.json
├── baselines/
│   ├── gemma4_e2b__demo1_glass_table.json  # E2B 基準結果
│   ├── gemma4_e2b__demo3_curtain_pull.json
│   ├── gemma4_e4b__demo1_glass_table.json  # E4B 基準結果
│   └── gemma4_e4b__demo3_curtain_pull.json
└── runs/                                 # run_benchmark.py 的輸出
```

---

## 收錄的 case

### demo1_glass_table

| suite | prompt | 數量 | 內容 |
|---|---|---|---|
| `multi_image_event` | `struct_v2` | 8 | 4 種選圖 × 有框／無框，結構化 JSON |
| `multi_image_event` | `struct_v3` | 8 | 同上，prompt 多一句偵測框說明 |
| `multi_image_event` | `open` | 2 | `kf3` 有框／無框，開放式描述 |
| `single_frame` | `single_v2` | 30 | 每 0.5 秒一張，逐張用結構化 JSON 問（tracked 影片原樣，有偵測時帶框） |
| `single_frame` | `single_v3` | 30 | 同上，prompt 多一句偵測框說明 |

### demo3_curtain_pull（只取前 15 秒）

| suite | prompt | 數量 | 內容 |
|---|---|---|---|
| `multi_image_event` | `struct_v2` | 8 | `kf7`（7 張 keyframe）、`uniform5`、`uniform8`、`refkf8`、`refkf7`、`kf4`、`kf3`、`refkf4`，都是有框版 |
| `multi_image_event` | `struct_v3` | 8 | 同上，prompt 多一句偵測框說明 |
| `multi_image_event` | `open` | 1 | `kf7` 開放式描述 |
| `single_frame` | `single_v2` | 31 | 0–15 秒每 0.5 秒一張 |
| `single_frame` | `single_v3` | 31 | 同上，prompt 多一句偵測框說明 |

`refkf8`、`refkf7` 是「事件前參考畫面 + keyframe」的選圖，參考畫面用片段的第一格（0 秒，窗簾還正常）。
`refkf8` 是把參考畫面加在 7 張 keyframe 前面；`refkf7` 是用它取代第 1 張 keyframe（0.2 秒，那時窗簾已經被狗弄歪了）。
原因見 `eval/demo3_kf7_ablation.md`。

`kf4`、`kf3`、`refkf4` 是 kf7 的減量版，測試能不能用更少張圖：
- 拿掉 0.2 秒（窗簾已經歪了，放第 1 張會干擾比較），以及 5.24、6.24 秒（和 4.24 秒幾乎一樣）。
- `kf4`＝1.8、2.84、4.24、7.24 秒。1.8 秒狗剛咬住，窗簾大致還正常，當作「事前」畫面；2.84 秒開始拉、4.24 秒拉最開、7.24 秒鬆口。
- `kf3`＝1.8、4.24、7.24 秒。
- `refkf4`＝0 秒參考畫面 + 2.84、4.24、7.24 秒，用來比較「1.8 秒的 keyframe」能不能取代獨立的參考畫面。

影片內容（標註細節見 `data/demo3_curtain_pull/ground_truth_source.json`）：
- 0 秒：整個畫面偏綠（攝影機剛啟動），沒有框。
- 0.2–1.8 秒：黑白哈士奇在窗邊聞窗簾，接著咬住。
- 1.8–6.5 秒：咬著窗簾往房間裡拖。
- 約 7 秒：鬆口，窗簾彈回去。
- 8–15 秒：狗站在客廳中間不動。
- 窗簾沒有掉下來，也沒有破。
- 左下角前景一直有第二隻紅棕色哈士奇，只露出頭和背，1.8、4.24、6.24 秒等幾張有被框成第二個框。

### Prompt 版本

| 版本 | 和 v2 的差別 | 基準結果 |
|---|---|---|
| v2（`struct_v2`、`single_v2`） | — | 有（E2B） |
| v3（`struct_v3`、`single_v3`） | 在「只根據畫面中看得到的內容回答…」後面多一行：**如果畫面中有方框（不論顏色），代表框裡的東西是一隻狗。**其餘文字完全相同 | 有（E2B） |

- demo1 只有一隻狗，所以 v3 把任何顏色的框都當成狗。tracked 影片多半是橘框，單張組的 6.5s、7.0s 兩張是綠框。
- demo3 有兩隻狗，兩個框都是橘色，標籤都是 dog，v3 這句話一樣成立。
- 換成有其他動物或人的影片時，這句話要重新設計。
- **每支影片的 prompt 問的東西不同**：demo1 問餐桌和玻璃，demo3 問窗簾。也就是 prompt 會先告訴模型要注意什麼，這比實際部署時更容易。同版本號只代表「有沒有加框的說明」，不同影片之間的分數不能直接比較。
- 完整 prompt 在 `data/<資料集>/prompts/`。

**有框和無框怎麼做出來的（demo1）**
- 兩版都從原始影片 `Glass table shattered under dog while home alone _ Furbo Dog Camera.mp4` 截取，1280×720。
- 有框版是在同一張原始畫面上，貼上 tracked 影片對應格的標註：偵測框、`dog 0.80` 標籤、左上角 `Pet detected`／`No pet detected` 文字。
- 所以兩版**除了標註以外像素完全相同**。對齊方式：原始影片第 n+1 格＝tracked 第 n 格。
- 每張圖帶了什麼標註，寫在 case 的 `images[].overlay`。

**demo3 只有有框版**
- 資料夾裡只有 `demo3_tracked.mp4`，沒有原始影片。用 inpainting 擦掉框做無框版會有干擾（demo1 第一版就是這樣出錯的），所以不做。
- 圖片直接從 tracked 影片截取，再縮成 1280×720。之後如果找到原始影片，可以用 demo1 的做法補上無框版。

---

## Case 格式

`cases/*.jsonl` 每一行是一個 JSON 物件：

| 欄位 | 說明 |
|---|---|
| `id` | `<資料集>/multi/<選圖_版本>/<prompt>` 或 `<資料集>/single/t<秒>/<prompt>`，例如 `demo1_glass_table/multi/kf3_raw/struct_v3`、`demo1_glass_table/single/t07.0/single_v2` |
| `suite` | `multi_image_event` 或 `single_frame` |
| `selection` / `variant` | 選圖方式（`kf3`、`uniform5`…）／`bbox`、`raw`、`tracked` |
| `images` | 依時間順序的圖片：`path`（相對 `benchmark/`）、`t`（秒）、`raw_frame`（只有 demo1）、`tracked_frame`、`overlay` |
| `messages` | 可以直接送出的對話：`system` 加上 `user`（user 帶 `images` 路徑，Ollama 格式） |
| `response_schema` | JSON schema，傳給模型做結構化輸出；開放式 case 為 `null` |
| `recommended_options` | 測試時的參數：`temperature 1.0`、`num_ctx 16384` |
| `scoring` | `accepted_values`（比對欄位）或 `regex`（開放式描述用關鍵字比對） |
| `ground_truth` | 可接受答案，見下一節 |
| `derivation` | （多圖結構化 case）從逐張答案推導事件欄位的規則，見「程式推導事件欄位」 |

### ground_truth 與計分

- **`fields`**：每個欄位的「可接受值清單」，`null` 表示不計分。得分率＝命中欄位數 ÷ 計分欄位數。

  | | demo1 | demo3 |
  |---|---|---|
  | multi 感知（`perception`） | `dog_was_on_table`、`furniture_fallen`、`glass_broken` | `dog_pulled_curtain`（是）、`curtain_fallen`（否） |
  | multi 推論（`inference`） | `caused_by_dog`、`alert_level` | `still_pulling_at_end`（否）、`alert_level`（warning） |
  | single | `dog_visible`、`dog_location`、`furniture_fallen`、`glass_broken`、`alert_level` | `dog_visible`、`dog_action`、`curtain_state`、`object_damaged`、`alert_level` |

  - demo3 的 `still_pulling_at_end` 是在問「最後一張畫面時狗是否還在拉」。三組選圖的最後一張是 7.24、14、14 秒，狗都已經鬆口，答案都是「否」。這一項用來測模型會不會把前面的狀態一路沿用到最後。
- **`field_groups`**（multi）：`perception`（感知，demo1 3 項、demo3 2 項）和 `inference`（推論 2 項）。
- demo3 原本還有 `multiple_dogs`（有沒有第二隻狗），2026-12-12 已從 prompt、schema、正解和計分中移除。開放式描述的 `two_dogs` 關鍵字檢查、keywords 裡的 `multiple_pets` 標籤則保留。
- **`per_image`**（multi）：每張圖的可接受值，不算進得分率，另外列為「單張判讀」。轉換期的畫面可以答 `unclear`。
  - demo1：`dog_location`、`table_state`。翻桌瞬間（6.9–8.3 秒）狗的位置不計分；桌子答 `tipping`、`fallen`、`unclear` 都算對。
  - demo3：`dog_action`、`curtain_state`。剛咬上窗簾（0.9–2.0 秒）和剛放開（6.7–7.8 秒）時，窗簾答 `normal`、`pulled`、`unclear` 都算對。
- **`keywords_required` / `keywords_forbidden`**：必須出現的標籤，以及不該出現的標籤（例如 `person_present`）。
- **`regex_checks`**（open）：demo1 檢查描述中是否提到狗、在桌上、翻倒、玻璃碎；demo3 檢查是否提到狗、窗簾、咬／拉、第二隻狗。

> ⚠️ 兩支影片的標註都是 Claude 依每 0.5 秒一張檢視完成的（2026-12-11），**尚未經人工複核**。正式使用前，建議先確認 `ground_truth_source.json`。

---

## 怎麼跑

用 Ollama 上的任一模型（在專案根目錄執行）：

```powershell
uv run python benchmark/run_benchmark.py --model gemma4:e2b --runs 3 --baseline baselines/gemma4_e2b__demo1_glass_table.json baselines/gemma4_e2b__demo3_curtain_pull.json
```

常用參數：

| 參數 | 用途 |
|---|---|
| `--cases cases/demo3_curtain_pull.jsonl` | 只跑某一支影片（預設跑 `cases/` 底下全部） |
| `--baseline A.json B.json` | 對照的基準檔，可以給多個 |
| `--suite multi_image_event` | 只跑多圖 case |
| `--filter kf3 uniform5` | 只跑 id 含這些字串的 case |
| `--filter struct_v3` | 只跑 v3 prompt 的多圖 case |
| `--think` | 開啟 thinking |
| `--temperature 0` | 覆寫溫度 |
| `--runs N` | 每個 case 重複 N 次。temperature 1.0 下波動不小，建議 ≥ 5 |

輸出會寫到 `runs/<模型>__<時間>.jsonl`，最後印出各 case 的得分率，並和基準對照。

### 丟給其他 LLM

`messages` 是 Ollama 格式：圖片路徑放在 user 訊息的 `images`。換成 OpenAI 相容 API 時，把每張圖讀成 base64，轉成 `image_url` 區塊：

```python
import base64, json
case = json.loads(open("benchmark/cases/demo1_glass_table.jsonl", encoding="utf-8").readline())
system = [m for m in case["messages"] if m["role"] == "system"]  # 開放式 case 沒有 system
user_msg = case["messages"][-1]
content = [{"type": "text", "text": user_msg["content"]}] + [
    {"type": "image_url",
     "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(open("benchmark/" + p, "rb").read()).decode()}}
    for p in user_msg["images"]
]
messages = system + [{"role": "user", "content": content}]
# response_format = {"type": "json_schema", "json_schema": {"name": "result", "schema": case["response_schema"]}}
```

拿到輸出後，可以用 `run_benchmark.py` 裡的 `score(case, content)` 計分。

### 程式推導事件欄位

多圖結構化 case 帶有 `derivation` 規則：把能從逐張答案推出的事件欄位，改由程式推導；推不出來的欄位沿用模型自己的答案。
`run_benchmark.py` 會同時印出「得分率」（模型自填）和「推導後」兩欄；基準檔裡對應的是 `mean_ratio` 和 `derived_mean_ratio`。

| 影片 | 推導的欄位 | 規則 |
|---|---|---|
| demo1 | `dog_was_on_table` | 任一張 `dog_location = on_table` |
| demo1 | `furniture_fallen` | 任一張 `table_state` 是 `tipping` 或 `fallen`（逐張正解本來就接受 tipping） |
| demo1 | `caused_by_dog` | 有翻倒，而且狗上過桌 |
| demo1 | `alert_level` | 翻倒 → critical；上過桌 → warning；否則 normal |
| demo3 | `dog_pulled_curtain` | 任一張窗簾 `pulled`，或狗的動作是 `biting_pulling` |
| demo3 | `curtain_fallen` | 任一張窗簾 `fallen` |
| demo3 | `still_pulling_at_end` | 最後一張狗的動作是 `biting_pulling` |
| demo3 | `alert_level` | 掉下 → critical；有拉 → warning；否則 normal |

`glass_broken` 推不出來，沿用模型的答案。

已存的跑分可以直接重新計分比較，不用重跑模型：

```powershell
uv run python benchmark/compare_derived.py
```

另外也會算「聯集」：模型或推導任一說「有」就算有，警報取較高的等級。結果見 `reports/derived_comparison.md`（下表的 demo3 只算原本 5 種選圖：kf7、uniform5、uniform8、refkf8、refkf7；kf4、kf3、refkf4 另外列在 demo3 的 E4B 章節）：

| 資料集 | 模型 | 模型自填（think 關／開） | 推導後 | 聯集 |
|---|---|---|---|---|
| demo1 | E2B | 41%／46% | 47%／52% | 48%／53% |
| demo1 | E4B | 92%／96% | 92%／97% | 97%／97% |
| demo3 | E2B | 53%／54% | 56%／58% | 56%／57% |
| demo3 | E4B | 78%／76% | 80%／81% | 78%／77% |

- **E2B：推導有幫助**，平均 +3 到 +6 分。個別組合最多 +32（demo1 uniform5 有框），很少變差（最多 −4）。E2B 常常逐張看到了，事件欄位卻沒跟著答「是」。
- **E4B：平均差不多，但兩個方向都有。**
  - demo1 kf3 有框 +36：逐張說桌子「傾斜」，事件欄位卻答沒翻倒。
  - kfctx8 有框 −24、uniform8 無框 −18：E4B 逐張判讀很保守，桌子倒後常答 `unclear`，但事件欄位答對了，推導反而改錯。
  - 所以 E4B 用「聯集」最好（demo1 think 關 92% → 97%）。
- **誤報**：demo3 有兩欄的正解是「否」（窗簾掉下、最後還在拉）。推導在這兩欄的錯誤**最少**，例如 E4B think on（原本 5 種選圖），200 次中模型自填錯 29 次、推導錯 16 次、聯集錯 29 次。
- ⚠️ **限制**：兩支影片都有發生事件，沒有「什麼都沒發生」的片段，所以還量不到推導或聯集在平靜畫面上會不會誤報。

### 把結果存成基準

跑完後，用 `make_baseline.py` 把 `runs/` 的輸出合併進基準檔。同一個 case + think 模式會被覆蓋，其他項目保留：

```powershell
uv run python benchmark/make_baseline.py --out baselines/<模型>__demo1_glass_table.json --runs runs/<輸出檔>.jsonl
```

每個模型各用一個基準檔，之後跑 `run_benchmark.py` 時，用 `--baseline` 指定要對照哪一個。

---

## 基準結果：gemma4:e2b（Q4_K_M，Ollama 0.40.16，RTX 5070）

### demo1_glass_table

#### 多圖 `struct_v2` / `struct_v3`（每格 10 次的平均得分率）

| 選圖 | 張數 | 版本 | v2 think off | v3 think off | v2 think on | v3 think on |
|---|---|---|---|---|---|---|
| kf3 | 3 | 有框 | 62% | 76% | 62% | 70% |
| kf3 | 3 | 無框 | 72% | **80%** | 66% | 72% |
| uniform5 | 5 | 有框 | 44% | 36% | 60% | 64% |
| uniform5 | 5 | 無框 | 22% | 26% | 36% | 54% |
| uniform8 | 8 | 有框 | 26% | 26% | 66% | 42% |
| uniform8 | 8 | 無框 | 20% | 22% | 26% | 28% |
| kfctx8 | 8 | 有框 | 30% | 46% | 20% | 20% |
| kfctx8 | 8 | 無框 | 26% | 44% | 28% | 20% |

- 目前最好的設定：**kf3、無框、think off、v3**，得分率 80%（核心分 4.0/5），約 1.0 秒。
- **v3 的效果**：kf3 四種組合都進步，進步主要來自推論項（狗造成的、警報等級）。但**無框組也一樣進步**，所以這句話的作用比較像「告訴模型主角是狗」，而不是讓模型看懂框。其他組有升有降，在 10 次抽樣的波動範圍內。

- **延遲**：think off 約 0.9 秒（3 張）到 1.5 秒（8 張）；think on 約 4–4.7 秒。
- **輸入大小**：每張 1280×720 圖約 417 tokens。

#### 多圖 `open`（think off，10 次）

| | 有框 | 無框 |
|---|---|---|
| kf3 得分率 | 25% | 30% |

20 次裡只有 1 次提到翻桌，0 次提到玻璃。

#### 單張（30 張，think off，各 1 次）

| 欄位 | 正確 |
|---|---|
| dog_visible | 19/30 |
| 狗在不在桌上 | 26/29 |
| furniture_fallen | 22/29 |
| glass_broken | 17/29 |
| alert_level | 9/29 |
| 平均得分率／延遲 | 64%／0.43 秒 |

以上是 `single_v2`。`single_v3` 平均 62%，30 張裡只有 2 張結果不同，可以視為沒有影響。

#### 從 demo1 基準看到的重點
1. **圖越多越差**：模型會把前幾張的狀態沿用到後面的畫面。
2. **框本身沒有穩定的幫助**：`No pet detected` 這類文字標註，可能才是起作用的部分。
3. **開放式描述幾乎抓不到事件。**
4. **玻璃碎片很難看出來。**

完整分析見 `eval/bbox_vs_clean_cases.md`。

### demo3_curtain_pull

> ⚠️ **計分注意**：核心 4 項裡，`curtain_fallen` 和 `still_pulling_at_end` 的正解是「否」。一個什麼都沒看到、全答「沒事」的模型，也能拿到 **50%**。
> 所以 demo3 另外看「**事件偵測 2 項**」：`dog_pulled_curtain`、`alert_level`。這兩項要真的看到才答得對，什麼都沒看到就是 0%。
>
> 2026-12-12 移除 `multiple_dogs` 後，多圖結構化 case 全部重跑，下面是新結果。舊版（核心 5 項、事件偵測 3 項）的原始輸出移到 `runs/archive/`。

#### 多圖（有框，每格 10 次）

| 選圖 | 張數 | prompt | think off 核心 | think off 事件偵測 | think on 核心 | think on 事件偵測 |
|---|---|---|---|---|---|---|
| kf7 | 7 | v2 | 50% | 0% | 52% | 5% |
| kf7 | 7 | v3 | 50% | 0% | 50% | 0% |
| uniform5 | 5 | v2 | 50% | 0% | 50% | 0% |
| uniform5 | 5 | v3 | 50% | 0% | 55% | 10% |
| uniform8 | 8 | v2 | 50% | 0% | 50% | 0% |
| uniform8 | 8 | v3 | 50% | 0% | 50% | 0% |
| refkf8 | 8 | v2 | 50% | 0% | 50% | 0% |
| refkf8 | 8 | v3 | 50% | 0% | 52% | 10% |
| refkf7 | 7 | v2 | 52% | 5% | 62% | 35% |
| refkf7 | 7 | v3 | 75% | 50% | 65% | 55% |
| kf4 | 4 | v2 | 88% | 75% | **98%** | **100%** |
| kf4 | 4 | v3 | **98%** | **95%** | **98%** | 95% |
| kf3 | 3 | v2 | 50% | 0% | 50% | 0% |
| kf3 | 3 | v3 | 50% | 0% | 52% | 5% |
| refkf4 | 4 | v2 | 90% | 80% | 92% | 95% |
| refkf4 | 4 | v3 | 95% | 90% | 88% | 85% |

- **原本 5 種選圖裡，只有 `refkf7` 看得出來**：v3 think off 拉窗簾 7/10、警報 3/10；其他組合拉窗簾 0–1/10。
  - `refkf7` v3 think off 的推導後分數是 100%：逐張判讀其實每次都看到了，是事件欄位沒跟著答。
- **減到 4 張（`kf4`、`refkf4`）以後，E2B 幾乎全對**：拉窗簾 8–10/10，逐張判讀 79–98%。見 E4B 章節的「kf7 減量」。
- 舊版 uniform5 + v3 + think off 的 40%，重跑後是 0%，確定是抽樣波動。
- **延遲**：think off 0.9–1.7 秒，think on 3.6–5.4 秒。輸入約 1,660 tokens（3 張）、2,070（4 張）、3,320（7 張）。
- JSON 沒有解析失敗。

#### 多圖 `open`（kf7，think off，10 次）

- 得分率 43%：10 次都有提到狗，但**沒有一次提到窗簾**。
- 有 7 次說有「另一隻狗」。但從內容看，是把不同畫面裡的同一隻狗當成不同的狗，不是真的看到左下角那隻。

#### 單張（31 張，think off，各 1 次）

| 欄位 | 正確 |
|---|---|
| dog_visible | 31/31 |
| dog_action | 19/31 |
| curtain_state | 20/31 |
| object_damaged | 31/31 |
| alert_level | 20/31 |
| 平均得分率／延遲 | 78%／0.38 秒 |

- 拉扯期間（1.5–6.5 秒，共 11 張）**0/11** 認出狗在咬窗簾，全部答「站著或走動、窗簾正常、沒有異常」。
- 78% 主要來自後半段：8–15 秒什麼事都沒發生，答「沒事」剛好是正解。
- `single_v2` 和 `single_v3` 的得分完全相同。

#### 從 demo3 基準看到的重點

1. **E2B 在 7–8 張圖時看不出「狗咬著窗簾拖」。** 單張判讀 0/11；原本 5 種選圖除了 `refkf7` 以外，拉窗簾都是 0–1/10。**但減到 4 張（`kf4`）就變成 8–10/10**，見「kf7 減量」。
2. **最常見的輸出是「狗在走動或奔跑、窗簾正常、沒有異常」。** 多圖 200 次裡有 50 次亂標 `person_present`。
3. **第二隻狗幾乎認不出來**：舊版 `multiple_dogs` 最多 4/10。kf7 有 3 張框住了第二隻狗，加上 v3 說明「框代表狗」以後還是沒用。這一項已從計分移除。
4. **think on 幫助很小**：原本 5 種選圖裡，只有 `refkf7` v2 的事件偵測從 5% 升到 35%，延遲卻變成 3 倍。
5. **和 demo1 對照**：桌子整張翻倒這種大範圍的變化，E2B 在 3 張圖時還抓得到；窗簾被拉開這種物件形狀的改變，就抓不到。

---

## 基準結果：gemma4:e4b，和 E2B 對照

E4B＝`gemma4:e4b`（7.5B，Q4_K_M），跑法和 E2B 完全相同：temperature 1.0、num_ctx 16384；多圖 think 關、開各 10 次，單張 1 次。12 GB 顯卡可以完全放進 GPU。
基準檔：`baselines/gemma4_e4b__demo1_glass_table.json`、`baselines/gemma4_e4b__demo3_curtain_pull.json`。

### demo1_glass_table（核心 5 項得分率）

**think off**

| 選圖 | 張數 | 版本 | E2B v2 | E4B v2 | E2B v3 | E4B v3 |
|---|---|---|---|---|---|---|
| kf3 | 3 | 有框 | 62% | 48% | 76% | 34% |
| kf3 | 3 | 無框 | 72% | **100%** | 80% | 94% |
| uniform5 | 5 | 有框 | 44% | **100%** | 36% | **100%** |
| uniform5 | 5 | 無框 | 22% | **100%** | 26% | **100%** |
| uniform8 | 8 | 有框 | 26% | **100%** | 26% | **100%** |
| uniform8 | 8 | 無框 | 20% | **100%** | 22% | **100%** |
| kfctx8 | 8 | 有框 | 30% | 88% | 46% | **100%** |
| kfctx8 | 8 | 無框 | 26% | **100%** | 44% | **100%** |

**think on**

| 選圖 | 張數 | 版本 | E2B v2 | E4B v2 | E2B v3 | E4B v3 |
|---|---|---|---|---|---|---|
| kf3 | 3 | 有框 | 62% | 86% | 70% | 80% |
| kf3 | 3 | 無框 | 66% | 96% | 72% | 98% |
| uniform5 | 5 | 有框 | 60% | 100% | 64% | 100% |
| uniform5 | 5 | 無框 | 36% | 100% | 54% | 100% |
| uniform8 | 8 | 有框 | 66% | 100% | 42% | 100% |
| uniform8 | 8 | 無框 | 26% | 100% | 28% | 100% |
| kfctx8 | 8 | 有框 | 20% | 98% | 20% | 92% |
| kfctx8 | 8 | 無框 | 28% | 92% | 20% | 96% |

- **E4B 幾乎全對。** 5–8 張的組合 think off 就有 88–100%，玻璃碎也看得到，多數組合 10/10。
- **E4B 是真的看到，不是一律答「是」。** 逐張的桌子狀態依序答「立著 → 傾斜 → 翻倒」，時間點正確；多圖裡的單張判讀，大多數組合在 80–100%。think off 的 160 次裡，沒有任何禁用標籤。
- **E2B「圖越多越差」的問題，在 E4B 沒有出現**：8 張也是 100%。
- **框對 E4B 有害（kf3）**：kf3 有框 think off 只有 48%（v3 34%），無框是 100%。有框時，常把第 3 張（10.29 秒，桌子已經翻倒）說成「正在傾斜」，也比較少提到玻璃。其他選圖有框、無框都接近 100%。
- **v3 的框說明對 E4B 沒有幫助**：kf3 有框反而從 48% 降到 34%。
- **開放式**：E4B 45–50%（E2B 25–30%），提到玻璃 7/20、翻倒 3/20。被算成幻覺的 8 次，多半是「如果桌上有食物……」這類假設性的風險說明，只有 1 次把狗說成白貓。
- **單張**：E4B 75%（E2B 64%）。「玻璃碎」只在 10 秒以後出現，時間正確。
- **延遲**：think off 1.2 秒（3 張）到 2.2 秒（8 張），約 E2B 的 1.3 倍；think on 5.4–8.8 秒。

### demo3_curtain_pull（事件偵測 2 項；括號內是核心 4 項）

2026-12-12 移除 `multiple_dogs` 後重跑的結果。

| 選圖 | 張數 | prompt | E2B think off | E4B think off | E2B think on | E4B think on |
|---|---|---|---|---|---|---|
| kf7 | 7 | v2 | 0%（50%） | 0%（50%） | 5%（52%） | 60%（78%） |
| kf7 | 7 | v3 | 0%（50%） | 0%（50%） | 0%（50%） | 65%（72%） |
| uniform5 | 5 | v2 | 0%（50%） | **100%（98%）** | 0%（50%） | **100%（95%）** |
| uniform5 | 5 | v3 | 0%（50%） | **100%（100%）** | 10%（55%） | 90%（95%） |
| uniform8 | 8 | v2 | 0%（50%） | 55%（78%） | 0%（50%） | 0%（50%） |
| uniform8 | 8 | v3 | 0%（50%） | 20%（60%） | 0%（50%） | 10%（52%） |
| refkf8 | 8 | v2 | 0%（50%） | 70%（80%） | 0%（50%） | 85%（70%） |
| refkf8 | 8 | v3 | 0%（50%） | 50%（72%） | 10%（52%） | 80%（72%） |
| refkf7 | 7 | v2 | 5%（52%） | **100%（92%）** | 35%（62%） | 90%（85%） |
| refkf7 | 7 | v3 | 50%（75%） | **100%（100%）** | 55%（65%） | 95%（95%） |
| kf4 | 4 | v2 | 75%（88%） | **100%（100%）** | **100%（98%）** | **100%（98%）** |
| kf4 | 4 | v3 | **95%（98%）** | **100%（100%）** | 95%（98%） | **100%（100%）** |
| kf3 | 3 | v2 | 0%（50%） | 55%（78%） | 0%（50%） | 30%（65%） |
| kf3 | 3 | v3 | 0%（50%） | 75%（88%） | 5%（52%） | 65%（82%） |
| refkf4 | 4 | v2 | 80%（90%） | **100%（100%）** | 95%（92%） | **100%（100%）** |
| refkf4 | 4 | v3 | 90%（95%） | **100%（100%）** | 85%（88%） | **100%（98%）** |

- **uniform5、refkf7：E4B think off 拉窗簾、警報都是 10/10。** 舊版卡在 67%，是因為第二隻狗 0/10。
  - uniform5 逐張判讀還是會把第 2 張的「窗簾被拉開」一路沿用到 10.5、14 秒（40 次裡 37 次）。
- **kf7（7 張）和 uniform8（8 張），E4B 也幾乎看不出來**，雖然 kf7 有 5 張都是狗咬著窗簾。
  - kf7 think off 還是 0/10；think on 拉窗簾 6/10，比舊版（v2 4/10）好一點，但延遲 6 秒以上。
  - **原因已查出（見 `eval/demo3_kf7_ablation.md`）**：kf7 的第 1 張（0.2 秒）窗簾已經被狗弄歪了。E4B 是拿第 1 張當「原本的樣子」來比較，所以後面窗簾拉得更開也不覺得有變化。
  - 把第 1 張拿掉，或換成窗簾正常的 0 秒、0.5 秒畫面，kf7 就變成 10/10。張數不是原因。
- **新的選圖 `refkf7`、`refkf8`（事件前參考畫面 + keyframe）**：
  - `refkf7`（0 秒參考畫面取代 0.2 秒那張）：E4B 拉窗簾 10/10（think on 9–10/10），和 uniform5 一樣好。
  - `refkf8`（只在前面加上參考畫面，0.2 秒那張保留）：E4B think off 只有 5–7/10，窗簾已歪的畫面還是有干擾。
  - E2B 在 `refkf7` 也有部分改善：v3 拉窗簾 7/10（think 關、開都是），原本 kf7 是 0/10。
- **kf7 減量（`kf4`、`kf3`、`refkf4`）**：
  - **`kf4`（1.8、2.84、4.24、7.24 秒）兩個模型都幾乎全對**：E4B 四種設定都是 10/10，E2B 拉窗簾 8–10/10。是目前唯一 E2B think off 也穩定認得出來的選圖。
  - 比 kf7 少 3 張，輸入從約 3,320 tokens 降到約 2,070；think off 延遲 1.2–1.4 秒（kf7 是 1.5–1.9 秒）。
  - **`refkf4`（0 秒參考畫面 + 2.84、4.24、7.24 秒）和 `kf4` 差不多**：E4B 10/10，E2B 8–10/10。所以 1.8 秒這張 keyframe（狗剛咬住、窗簾大致正常）可以當參考畫面，不一定要另外存一張事前畫面。
  - **`kf3`（1.8、4.24、7.24 秒）明顯變差**：E2B 0–1/10，E4B 3–7/10。
    - E2B 在 kf3 幾乎每次都把 3 張都答成「站著、窗簾正常」，連 4.24 秒拉最開的那張也是；同一張圖放在 kf4 裡，E2B 會答「咬住、窗簾被拉開」。
    - 差別只在少了 2.84 秒。可能是需要連續兩張拉扯畫面，模型才會當成事件，但**原因還沒驗證**。
- **第二隻狗**：舊版 E4B 全部 0/10，已從計分移除。
- **幻覺**：E4B 多圖 200 次裡 `person_present` 3 次（都在 think on），E2B 50 次。E4B 在認不出事件的組合會標 `no_event`（28 次）。
- **移除 `multiple_dogs` 對其他欄位沒有一致的影響**：拉窗簾的平均命中率，E4B 從 55% → 59%（think off）、58% → 68%（think on）；E2B 從 12% → 8%、26% → 14%。方向相反，而且每組只有 10 次。
- **開放式**：E4B 也沒有提到窗簾（0/10）。
- **單張**：E4B 67%、E2B 78%。
  - 拉扯期間（11 張）兩個模型都是 0/11。
  - E4B 的 `dog_action` 幾乎都答 `not_visible`，同時 `dog_visible` 又答 true，所以分數反而比較低。
- **延遲**：think off 1.1–2.1 秒，think on 4.6–7.4 秒（3–4 張的組合最快）。

### 綜合

1. **E4B 明顯比 E2B 強**，延遲只多約 30%。在 5–8 張、think off 的條件下，demo1 幾乎滿分（約 1.6–2.2 秒）。
2. **E4B 擅長大範圍的場景變化**，例如桌子翻倒、玻璃碎。**「畫面角落的第二隻狗」兩個模型都抓不到**（所以已從 demo3 計分移除）。「物件被拉動」（窗簾）要有參考畫面才抓得到（見第 4 點）。
3. **框沒有穩定的幫助。** 在 demo1 的 kf3，兩個模型都是無框比較好，E4B 的差距更大（100% 對 48%）。
4. **第 1 張要是「事情發生前」的正常畫面，而且最好拿掉「第一次偵測到狗」那張。**
   - demo3 用 `refkf7` 選圖後，E4B 從 0/10 變成 10/10，E2B 也有部分改善。
   - 參考畫面也可以是 keyframe 裡「狗剛碰到、物件還大致正常」的那張（`kf4` 的 1.8 秒），效果和 0 秒參考畫面（`refkf4`）差不多。
   - 參考畫面要早到「物件還正常」的時候。「偵測到狗之前的最後一格」不夠早，因為那時狗已經碰到窗簾了。
   - demo1 的事後畫面本身就很明顯（桌子倒、玻璃碎），沒有參考畫面也認得出來，所以參考畫面的效果不明顯。
   - 詳見 `eval/demo3_kf7_ablation.md`。
5. **張數少一點反而比較好，但不能太少。** demo3 的 `kf4`（4 張）讓 E2B 從 0/10 變成 8–10/10，E4B 也是 10/10；再減到 `kf3`（3 張）就掉回 0–7/10。kf7 能刪的是「開頭已經歪掉的那張」和「重複的拉扯畫面」，至少要留兩張拉扯畫面。
6. 再提醒一次：demo1 的核心 5 項全是「是」，demo3 有 2 項是「否」，兩支影片的分數不能直接比較。

---

## 新增其他影片

- **只有 tracked 影片（有框版）**：照 `eval/export_demo3.py` 做。
  1. 寫一份標註，例如 `eval/demo3_ground_truth.json`，包含事件答案、每張圖的可接受值和選圖。
  2. 改 prompt 裡要問的物件。
  3. 執行腳本，就會產生 `cases/` 和 `data/`。
- **有原始影片（有框／無框都做）**：參考 `eval/gemma_eval.py` 的 `prepare`（先對齊兩支影片，再把標註貼回原始畫面），以及 `eval/export_benchmark.py`。
- `run_benchmark.py` 會讀取 `cases/` 底下所有 `.jsonl`，不需要改程式。

---

## 版本紀錄

| 版本 | 日期 | 內容 |
|---|---|---|
| v2 | 2026-12-11 | 第一版收錄 demo1。無框版改用原始影片；單張判讀加入 `unclear` 選項，翻桌瞬間放寬評分。舊版用 inpainting 做無框圖，有干擾，**沒有收錄**（存放在 `eval/results/v1_inpaint/`） |
| v3 prompt | 2026-12-11 | 新增 `struct_v3`、`single_v3`：多一句「如果畫面中有方框（不論顏色），代表框裡的東西是一隻狗。」v2 的 case 和基準都保留。單張 case 的 id 加上 prompt 後綴（`…/t07.0/single_v2`），和多圖 case 的格式一致 |
| v3 基準 | 2026-12-11 | E2B 跑完 v3：多圖 think 關/開各 10 次，單張 1 次。用 `make_baseline.py` 合併進基準檔，78 個 case 都有基準 |
| demo3 | 2026-12-11 | 新增 `demo3_curtain_pull`（前 15 秒，只有有框版），69 個 case，附 E2B 基準。`run_benchmark.py` 的 `--baseline` 可以一次給多個檔案 |
| E4B 基準 | 2026-12-11 | 兩支影片都用 `gemma4:e4b` 跑完同樣的測試（多圖 think 關/開各 10 次，單張 1 次），新增兩個 E4B 基準檔 |
| 參考畫面選圖 | 2026-12-12 | demo3 新增 `refkf8`、`refkf7`（事件前參考畫面 + keyframe），共 4 個 case，E2B、E4B 都有基準。demo1 的第 1 張 keyframe 本身就是參考畫面，不另外加 |
| 程式推導 | 2026-12-12 | 多圖結構化 case 加上 `derivation`，`run_benchmark.py` 多一欄「推導後」。新增 `compare_derived.py`；`make_baseline.py --rescore` 可以替舊跑分補上推導後分數，四個基準檔都已補上 |
| demo3 移除 multiple_dogs | 2026-12-12 | demo3 的 `struct_v2`、`struct_v3`（10 個多圖結構化 case）拿掉 `multiple_dogs`：prompt 定義行、schema 欄位、正解、感知組都刪除，case id 不變。核心變 4 項、事件偵測變 2 項。圖片和單張 case 沒變。E2B、E4B 都重跑（think 關/開各 10 次）並更新基準；舊版原始輸出移到 `runs/archive/` |
| kf7 減量 | 2026-12-12 | demo3 新增 `kf4`、`kf3`、`refkf4` 選圖（6 個 case，demo3 共 79 個），E2B、E4B 都跑完 think 關/開各 10 次並加入基準。`reports/derived_comparison.md` 重新產生 |
