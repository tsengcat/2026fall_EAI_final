# 事件欄位：模型自填 vs 程式推導 vs 聯集

產生方式：`uv run python benchmark/compare_derived.py > benchmark/reports/derived_comparison.md`（2026-12-12，只重新計分已存的輸出，沒有呼叫模型。demo3 是移除 `multiple_dogs` 後重跑的結果，含 kf4、kf3、refkf4）

- 模型自填：模型自己填的事件欄位
- 推導後：能從逐張答案推出的事件欄位改用程式推導（規則在每個 case 的 `derivation`），其餘沿用模型答案
- 聯集：模型或推導任一說「有」就算有；警報取兩者較高的等級
- 推導救回／推導弄錯：逐欄位計，模型錯但推導對／模型對但推導錯的次數

| 資料集 | 模型 | think | case | 次數 | 模型自填 | 推導後 | 聯集 | 推導救回 | 推導弄錯 |
|---|---|---|---|---|---|---|---|---|---|
| demo1_glass_table | gemma4:e2b | off | kf3_bbox/struct_v2 | 10 | 62% | 80% | 80% | 9 | 0 |
| demo1_glass_table | gemma4:e2b | off | kf3_bbox/struct_v3 | 10 | 76% | 80% | 80% | 2 | 0 |
| demo1_glass_table | gemma4:e2b | off | kf3_raw/struct_v2 | 10 | 72% | 80% | 80% | 4 | 0 |
| demo1_glass_table | gemma4:e2b | off | kf3_raw/struct_v3 | 10 | 80% | 80% | 80% | 0 | 0 |
| demo1_glass_table | gemma4:e2b | off | kfctx8_bbox/struct_v2 | 10 | 30% | 32% | 32% | 1 | 0 |
| demo1_glass_table | gemma4:e2b | off | kfctx8_bbox/struct_v3 | 10 | 46% | 50% | 50% | 2 | 0 |
| demo1_glass_table | gemma4:e2b | off | kfctx8_raw/struct_v2 | 10 | 26% | 26% | 26% | 0 | 0 |
| demo1_glass_table | gemma4:e2b | off | kfctx8_raw/struct_v3 | 10 | 44% | 44% | 46% | 1 | 1 |
| demo1_glass_table | gemma4:e2b | off | uniform5_bbox/struct_v2 | 10 | 44% | 74% | 74% | 15 | 0 |
| demo1_glass_table | gemma4:e2b | off | uniform5_bbox/struct_v3 | 10 | 36% | 68% | 68% | 16 | 0 |
| demo1_glass_table | gemma4:e2b | off | uniform5_raw/struct_v2 | 10 | 22% | 26% | 26% | 2 | 0 |
| demo1_glass_table | gemma4:e2b | off | uniform5_raw/struct_v3 | 10 | 26% | 26% | 26% | 0 | 0 |
| demo1_glass_table | gemma4:e2b | off | uniform8_bbox/struct_v2 | 10 | 26% | 22% | 26% | 0 | 2 |
| demo1_glass_table | gemma4:e2b | off | uniform8_bbox/struct_v3 | 10 | 26% | 22% | 26% | 0 | 2 |
| demo1_glass_table | gemma4:e2b | off | uniform8_raw/struct_v2 | 10 | 20% | 20% | 20% | 0 | 0 |
| demo1_glass_table | gemma4:e2b | off | uniform8_raw/struct_v3 | 10 | 22% | 20% | 22% | 0 | 1 |
| demo1_glass_table | gemma4:e2b | on | kf3_bbox/struct_v2 | 10 | 62% | 68% | 68% | 3 | 0 |
| demo1_glass_table | gemma4:e2b | on | kf3_bbox/struct_v3 | 10 | 70% | 80% | 80% | 5 | 0 |
| demo1_glass_table | gemma4:e2b | on | kf3_raw/struct_v2 | 10 | 66% | 82% | 82% | 8 | 0 |
| demo1_glass_table | gemma4:e2b | on | kf3_raw/struct_v3 | 10 | 72% | 82% | 82% | 5 | 0 |
| demo1_glass_table | gemma4:e2b | on | kfctx8_bbox/struct_v2 | 10 | 20% | 20% | 20% | 0 | 0 |
| demo1_glass_table | gemma4:e2b | on | kfctx8_bbox/struct_v3 | 10 | 20% | 20% | 20% | 0 | 0 |
| demo1_glass_table | gemma4:e2b | on | kfctx8_raw/struct_v2 | 10 | 28% | 24% | 28% | 0 | 2 |
| demo1_glass_table | gemma4:e2b | on | kfctx8_raw/struct_v3 | 10 | 20% | 22% | 22% | 1 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform5_bbox/struct_v2 | 10 | 60% | 74% | 74% | 7 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform5_bbox/struct_v3 | 10 | 64% | 82% | 82% | 9 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform5_raw/struct_v2 | 10 | 36% | 38% | 38% | 1 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform5_raw/struct_v3 | 10 | 54% | 64% | 66% | 6 | 1 |
| demo1_glass_table | gemma4:e2b | on | uniform8_bbox/struct_v2 | 10 | 66% | 74% | 74% | 4 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform8_bbox/struct_v3 | 10 | 42% | 50% | 50% | 4 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform8_raw/struct_v2 | 10 | 26% | 28% | 28% | 1 | 0 |
| demo1_glass_table | gemma4:e2b | on | uniform8_raw/struct_v3 | 10 | 28% | 28% | 28% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | kf3_bbox/struct_v2 | 10 | 48% | 84% | 84% | 18 | 0 |
| demo1_glass_table | gemma4:e4b | off | kf3_bbox/struct_v3 | 10 | 34% | 70% | 70% | 18 | 0 |
| demo1_glass_table | gemma4:e4b | off | kf3_raw/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | kf3_raw/struct_v3 | 10 | 94% | 94% | 94% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | kfctx8_bbox/struct_v2 | 10 | 88% | 78% | 96% | 4 | 9 |
| demo1_glass_table | gemma4:e4b | off | kfctx8_bbox/struct_v3 | 10 | 100% | 76% | 100% | 0 | 12 |
| demo1_glass_table | gemma4:e4b | off | kfctx8_raw/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | kfctx8_raw/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform5_bbox/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform5_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform5_raw/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform5_raw/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform8_bbox/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform8_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | off | uniform8_raw/struct_v2 | 10 | 100% | 88% | 100% | 0 | 6 |
| demo1_glass_table | gemma4:e4b | off | uniform8_raw/struct_v3 | 10 | 100% | 82% | 100% | 0 | 9 |
| demo1_glass_table | gemma4:e4b | on | kf3_bbox/struct_v2 | 10 | 86% | 94% | 94% | 4 | 0 |
| demo1_glass_table | gemma4:e4b | on | kf3_bbox/struct_v3 | 10 | 80% | 88% | 88% | 4 | 0 |
| demo1_glass_table | gemma4:e4b | on | kf3_raw/struct_v2 | 10 | 96% | 96% | 96% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | kf3_raw/struct_v3 | 10 | 98% | 98% | 98% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | kfctx8_bbox/struct_v2 | 10 | 98% | 98% | 98% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | kfctx8_bbox/struct_v3 | 10 | 92% | 92% | 92% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | kfctx8_raw/struct_v2 | 10 | 92% | 92% | 92% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | kfctx8_raw/struct_v3 | 10 | 96% | 96% | 96% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform5_bbox/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform5_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform5_raw/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform5_raw/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform8_bbox/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform8_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform8_raw/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo1_glass_table | gemma4:e4b | on | uniform8_raw/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | kf3_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | kf3_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | kf4_bbox/struct_v2 | 10 | 88% | 100% | 100% | 5 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | kf4_bbox/struct_v3 | 10 | 98% | 100% | 100% | 1 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | kf7_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | kf7_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | refkf4_bbox/struct_v2 | 10 | 90% | 100% | 100% | 4 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | refkf4_bbox/struct_v3 | 10 | 95% | 100% | 100% | 2 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | refkf7_bbox/struct_v2 | 10 | 52% | 60% | 60% | 3 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | refkf7_bbox/struct_v3 | 10 | 75% | 100% | 100% | 10 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | refkf8_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | refkf8_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | uniform5_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | uniform5_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | uniform8_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | off | uniform8_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | kf3_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | kf3_bbox/struct_v3 | 10 | 52% | 55% | 55% | 1 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | kf4_bbox/struct_v2 | 10 | 98% | 100% | 98% | 1 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | kf4_bbox/struct_v3 | 10 | 98% | 100% | 100% | 1 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | kf7_bbox/struct_v2 | 10 | 52% | 60% | 60% | 3 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | kf7_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | refkf4_bbox/struct_v2 | 10 | 92% | 100% | 95% | 3 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | refkf4_bbox/struct_v3 | 10 | 88% | 95% | 95% | 3 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | refkf7_bbox/struct_v2 | 10 | 62% | 70% | 68% | 3 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | refkf7_bbox/struct_v3 | 10 | 65% | 88% | 82% | 9 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | refkf8_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | refkf8_bbox/struct_v3 | 10 | 52% | 52% | 52% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | uniform5_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | uniform5_bbox/struct_v3 | 10 | 55% | 60% | 60% | 2 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | uniform8_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e2b | on | uniform8_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | kf3_bbox/struct_v2 | 10 | 78% | 75% | 78% | 0 | 1 |
| demo3_curtain_pull | gemma4:e4b | off | kf3_bbox/struct_v3 | 10 | 88% | 85% | 88% | 0 | 1 |
| demo3_curtain_pull | gemma4:e4b | off | kf4_bbox/struct_v2 | 10 | 100% | 95% | 100% | 0 | 2 |
| demo3_curtain_pull | gemma4:e4b | off | kf4_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | kf7_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | kf7_bbox/struct_v3 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | refkf4_bbox/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | refkf4_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | refkf7_bbox/struct_v2 | 10 | 92% | 100% | 92% | 3 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | refkf7_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | refkf8_bbox/struct_v2 | 10 | 80% | 85% | 80% | 2 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | refkf8_bbox/struct_v3 | 10 | 72% | 75% | 72% | 1 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | uniform5_bbox/struct_v2 | 10 | 98% | 100% | 98% | 1 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | uniform5_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | uniform8_bbox/struct_v2 | 10 | 78% | 80% | 80% | 1 | 0 |
| demo3_curtain_pull | gemma4:e4b | off | uniform8_bbox/struct_v3 | 10 | 60% | 60% | 60% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | kf3_bbox/struct_v2 | 10 | 65% | 65% | 65% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | kf3_bbox/struct_v3 | 10 | 82% | 90% | 90% | 3 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | kf4_bbox/struct_v2 | 10 | 98% | 100% | 98% | 1 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | kf4_bbox/struct_v3 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | kf7_bbox/struct_v2 | 10 | 78% | 78% | 78% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | kf7_bbox/struct_v3 | 10 | 72% | 78% | 75% | 2 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | refkf4_bbox/struct_v2 | 10 | 100% | 100% | 100% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | refkf4_bbox/struct_v3 | 10 | 98% | 100% | 98% | 1 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | refkf7_bbox/struct_v2 | 10 | 85% | 90% | 85% | 2 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | refkf7_bbox/struct_v3 | 10 | 95% | 100% | 95% | 2 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | refkf8_bbox/struct_v2 | 10 | 70% | 80% | 70% | 4 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | refkf8_bbox/struct_v3 | 10 | 72% | 80% | 72% | 3 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | uniform5_bbox/struct_v2 | 10 | 95% | 100% | 95% | 2 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | uniform5_bbox/struct_v3 | 10 | 95% | 100% | 100% | 2 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | uniform8_bbox/struct_v2 | 10 | 50% | 50% | 50% | 0 | 0 |
| demo3_curtain_pull | gemma4:e4b | on | uniform8_bbox/struct_v3 | 10 | 52% | 55% | 52% | 1 | 0 |

| 資料集 | 模型 | think | 次數 | 模型自填 | 推導後 | 聯集 | 正解為「否」的欄位答錯（模型／推導／聯集） |
|---|---|---|---|---|---|---|---|
| demo1_glass_table | gemma4:e2b | off | 160 | 41% | 47% | 48% | 沒有這類欄位 |
| demo1_glass_table | gemma4:e2b | on | 160 | 46% | 52% | 53% | 沒有這類欄位 |
| demo1_glass_table | gemma4:e4b | off | 160 | 92% | 92% | 97% | 沒有這類欄位 |
| demo1_glass_table | gemma4:e4b | on | 160 | 96% | 97% | 97% | 沒有這類欄位 |
| demo3_curtain_pull | gemma4:e2b | off | 160 | 62% | 66% | 66% | 0／0／0（共 320） |
| demo3_curtain_pull | gemma4:e2b | on | 160 | 63% | 68% | 67% | 13／7／13（共 320） |
| demo3_curtain_pull | gemma4:e4b | off | 160 | 84% | 85% | 84% | 7／0／7（共 320） |
| demo3_curtain_pull | gemma4:e4b | on | 160 | 82% | 85% | 83% | 31／16／31（共 320） |

demo1_glass_table 推導的欄位：dog_was_on_table, furniture_fallen, caused_by_dog, alert_level（其餘欄位沿用模型答案）

demo3_curtain_pull 推導的欄位：dog_pulled_curtain, curtain_fallen, still_pulling_at_end, alert_level（其餘欄位沿用模型答案）
