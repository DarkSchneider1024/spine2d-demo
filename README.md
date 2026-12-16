# spine2d-demo

紅（hong）的 Spine 2D 示範：Spine 4.2 骨架、權重網格、2.5D 折紙轉頭，用官方 spine-player 在瀏覽器播放。

![preview](preview.png)

線上看：https://darkschneider1024.github.io/spine2d-demo/

> **專案規則：** Spine 的東西只放這個專案（spine2d-demo）。不要把 Spine 版本推到 ai-vtuber 或 inochi2D-demo。

## 檔案

| 路徑 | 內容 |
|---|---|
| `index.html` | 播放頁。按鈕切換：看滑鼠、待機、轉頭、觸碰、眨眼；點角色會有觸碰反應 |
| `assets/hong/hong.json` | Spine 4.2 骨架（JSON） |
| `assets/hong/hong.atlas`、`hong.png`、`hong_2.png` | 圖集（2048×2048 兩頁，非預乘 alpha） |
| `assets/hong/hong.turn.json` | 看滑鼠模式用的轉頭係數表（每根折紙骨頭在 yaw ±1、pitch +1 時的位移） |
| `lib/` | 官方 spine-player 4.2.121（iife 版與 CSS）和 Spine Runtimes 授權條款 |
| `tools/build_hong_spine.py` | 從 PSD 分層圖產生上面所有 Spine 檔 |
| `tools/prep_layers.py` | 從 NB3 部件和 2K 分層整理出 1662×2496 對齊圖層 |
| `tools/verify.mjs`、`tools/render.py` | 用 spine-core 在 node 跑動畫、物理並輸出頂點，再用 Python 繪出檢查圖 |

`hong.json` 也可以用 Spine 編輯器 4.2 的 Import Data 匯入繼續調整；每個附件的圖片名稱就是圖層名稱（例如 `face`、`bangs`），匯入時把圖片資料夾指到同名的分層 PNG 即可。

## 骨架

- `root > hip`：`skirt > skirt_hem`（裙擺物理）、`waist`、`spine_upper > chest`
- `chest`：`shoulder_R/L > elbow_R/L > wrist_R/L`、`head`
- `head`：折紙格骨頭、`eye_R/L > pupil_R/L`、`brow_R/L`、後髮鏈 `hair_back_0..3`、側髮鏈 `side_R/L_0..2`
- 權重網格：身體（腰部釘在 hip，上身跟 spine_upper，胸口跟 chest 呼吸）、手臂（肩、肘、腕三段）、裙子（腰到裙擺漸變）、頭髮（沿骨鏈線性分配）
- 物理約束（Spine 4.2 physics）：後髮 3 根、側髮各 2 根、裙擺 1 根

## 2.5D 折紙轉頭

臉和瀏海不是整張平移，而是綁在一個 3 欄 × 4 列的「折紙格」骨頭上（左／中／右 × 上／中／下／下巴以下），用平滑的帳篷形權重分配。

- 左右轉（yaw）：中間那欄移動得比兩側多，轉向那一側的邊緣幾乎不動、另一側稍微跟上，看起來像紙沿著中線折起來。
- 上下看（pitch）：中間那列（眼睛高度）移動得比上下兩列多，像沿著眼睛那條橫線折。
- 每層有自己的深度：瀏海 1.3、眉毛 1.2、瞳孔再多一點、臉 1.0、側髮 0.45、後髮反方向，產生視差。

動畫裡的轉頭直接把這些位移寫成 translate 關鍵影格；看滑鼠模式則在每一格用 `hong.turn.json` 即時算出位移。

## 動畫

| 名稱 | 長度 | 內容 |
|---|---|---|
| `idle` | 6 秒循環 | 呼吸、身體微晃、頭小幅轉動、手臂擺動、2.2 秒眨眼 |
| `head_turn` | 5 秒循環 | 折紙轉頭左右 0.85、上下 0.45 |
| `touch` | 2.4 秒 | 被碰到時頭往後縮、手臂張開、眨眼 |
| `blink` | 0.24 秒 | 照 Inochi2D 紅的閉眼變形，眼白、下睫毛、眼影一起淡出，可放在第 2 軌疊加 |
| `big_eyes` | 3 秒 | 眼睛變大（Inochi2D 的「上吊眼」）：眼白上下撐開、虹膜和高光放大 24%、睫毛和眼尾往上提、眉毛微抬 |
| `jelly_eyes` | 3 秒 | 果凍眼：虹膜和高光像果凍一樣晃 2.2 下再停 |
| `eyes_closed` | 3 秒 | 閉眼 0.25 秒閉上，停到 2.6 秒再睜開 |
| `wave` | 4.4 秒 | 舉起左手揮、頭微歪、瞇眼 |
| `nod` | 1.8 秒 | 點兩下 |
| `shake` | 1.9 秒 | 搖頭、皺眉 |
| `think` | 3.2 秒 | 歪頭往上看、眉毛一高一低 |
| `happy` | 2.4 秒 | 搖頭晃腦、瞇眼、手臂擺 |
| `happy_hop` | 2.0 秒 | 跳兩下 |
| `angry` | 2.2 秒 | 皺眉、氣得發抖、手肘彎 |
| `surprise` | 2.0 秒 | 往上一跳、眼睛睜大、瞳孔縮小 |
| `look_around` | 5.2 秒 | 左看右看再往上看 |
| `rock` | 2.4 秒 | 上身和頭左右搖 |

這些動作的節奏照其他角色共用的動作庫（inochi2D-demo 的 actions.js）移植過來；紅沒有嘴型和笑眼圖，所以「笑」先用半閉眼代替，嘴巴不會動。

## 眼睛（跟 Inochi2D 紅同樣分層）

每隻眼睛拆成 6 層，順序和 Inochi2D 紅一樣，由後到前：眼白、虹膜、眼高光、下睫毛、上眼影紅尾、上睫毛。圖直接用 Inochi2D 紅的眼睛和眉毛圖層（`tools/ino_eye_layers.py` 依臉的位置重新取樣）。

虹膜和高光用一個跟著眼白變形的裁切遮罩（clipping），所以放大或閉眼時不會露出眼白外面，跟 Inochi2D 的 Mask 一樣。閉眼、眼睛變大、果凍眼的變形量是從 Inochi2D 模型的參數直接讀出來（`tools/ino_eye_fields.py` → `ino_eye_fields.json`），再轉到 Spine 的網格上。頁面上「眼睛」那排按鈕會疊在第 2 軌播，身體動作不會停。

## 目前限制

- 嘴巴是畫在臉上的，還不能開口說話；要對嘴需要另外的嘴型圖。
- 身體是正面圖，只有頭有 2.5D 轉向。

## 授權

`lib/` 內的 spine-player 屬於 Esoteric Software 的 Spine Runtimes，依其授權條款（`lib/SPINE-RUNTIMES-LICENSE`）使用，需要有效的 Spine 授權。

## 打鬥（側面格鬥骨架）

`assets/hong_brawler/` 是紅的側面格鬥骨架，原樣複製自 ai-vtuber 的 `public/spine/hong/20261216-v2/`（2026-12-16 早上做的版本，未修改）。
頁面上「打鬥」那排按鈕會切到這副骨架：戰鬥待機、跑步、衝刺跑、跳躍、空中躍起、掃腿、迴旋踢、上挑踢、空中踢、天殘腳、嵐腳、風車、殘影閃避、大招緋紅迴旋踢。招式結束回到戰鬥待機；按上面兩排任一個按鈕回到正面骨架。
招式是整張姿勢圖換圖，所以 defaultMix 設 0（和原本 ai-vtuber 的設定一樣）。這副骨架用 Spine 4.3 編輯器輸出，用本頁的 4.2 runtime 載入、所有動畫都測過能播。
