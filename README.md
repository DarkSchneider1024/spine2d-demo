# spine2d-demo

紅（hong）的 Spine 2D 示範：Spine 4.2 骨架、權重網格、2.5D 折紙轉頭，用官方 spine-player 在瀏覽器播放。

![preview](preview.png)

線上看：https://darkschneider1024.github.io/spine2d-demo/

> **專案規則：** Spine 的東西只放這個專案（spine2d-demo）。不要把 Spine 版本推到 ai-vtuber 或 inochi2D-demo。

## 檔案

| 路徑 | 內容 |
|---|---|
| `index.html` | 網站入口，分兩類：1 亞瑟王（`knights.html`）、2 紅（`red.html`）。舊的 `#編號/動作`、`?who=…` 網址會自動轉過去 |
| `knights.html` | 亞瑟王全部人物：圓桌武士、魔法師、少年亞瑟、艾克特、戰馬、火龍（有骨架），湖中女神與五位路人（單張圖）。網址 `#c=角色&a=動作`；素材由 `tools/sync_knights.py` 產生 |
| `red.html` | 紅的分類目錄＋動作檢查頁：一周目 BOSS、二周目 BOSS、圍城、各章小怪；可慢動作、逐格、連播全部動作、顯示骨頭。網址 `#編號/動作`（例如 `#wolf/attack`）可直接開到那個動作 |
| `hong.html` | 紅的播放頁（三套服裝、表情、說話、踢技），也保留先前的大王與小怪即時展示；舊網址 `index.html?who=…` 會自動轉過來 |
| `assets/monsters/` | 《紅・惡魔來襲的廣場》全部 BOSS、小怪、圍城怪的 Spine 4.2 骨架（`<編號>/<編號>.json`、`.atlas`、`.webp`）與目錄 `monsters.json` |
| `tools/monsters/` | 產生 `assets/monsters/` 的工具（從遊戲錄下每個部件的位置再轉成 Spine） |
| `assets/hong/hong.json` | Spine 4.2 骨架（JSON） |
| `assets/hong/hong.atlas`、`hong.png`、`hong_2.png` | 圖集（2048×2048 兩頁，非預乘 alpha） |
| `assets/hong/hong.turn.json` | 看滑鼠模式用的轉頭係數表（每根折紙骨頭在 yaw ±1、pitch +1 時的位移） |
| `lib/` | 官方 spine-player 4.2.121（iife 版與 CSS）和 Spine Runtimes 授權條款 |
| `tools/build_hong_spine.py` | 從 PSD 分層圖產生上面所有 Spine 檔 |
| `tools/prep_layers.py` | 從 NB3 部件和 2K 分層整理出 1662×2496 對齊圖層 |
| `tools/verify.mjs`、`tools/render.py` | 用 spine-core 在 node 跑動畫、物理並輸出頂點，再用 Python 繪出檢查圖 |
| `assets/hong_kungfu/`、`assets/hong_feather/` | 新服裝側面骨架：功夫紅（拳腳系，18 個動作）、羽毛禮服紅（法師系，14 個動作） |
| `tools/prep_outfit.py`、`tools/build_outfit.py` | 從 NB3 拆件整理兩套服裝圖層並產生上面兩副骨架 |
| `tools/prep_side.py`、`tools/build_hong_side.py` | 從側面_NB3 部件整理圖層並產生 `assets/hong_side/` 側面格鬥骨架 |

`hong.json` 也可以用 Spine 編輯器 4.2 的 Import Data 匯入繼續調整；每個附件的圖片名稱就是圖層名稱（例如 `face`、`bangs`），匯入時把圖片資料夾指到同名的分層 PNG 即可。

## 網頁版小檔（`assets/<角色>/web/`）

網頁播放的是 `tools/optimize_web.py` 產生的小檔，不是建置腳本直接輸出的原尺寸檔。原尺寸檔（`assets/<角色>/<角色>.json`、`.atlas`、`.png`）留著不動，是重建和 Spine 編輯器用的母檔。

- 貼圖縮成 0.5 倍（預乘 alpha 下縮）、裁掉透明邊、透明處補鄰近顏色、重新打包成一頁、存 WebP；圖集用 `offsets` 記錄裁掉的邊，位置和 UV 不變。
- 動作精簡：能用直線內插取代的關鍵影格拿掉（旋轉 0.15°、位移 0.5、縮放 0.002、網格變形 0.5 以內），JSON 壓成一行。
- 檔名帶內容雜湊，`assets/web.json` 記角色 → 檔名，`hong.html` 每次都重新讀它（不快取），所以更新後不會拿到舊檔。
- **重建任何一副紅的骨架之後，要再跑一次** `python3 tools/optimize_web.py <角色>`（不給角色就全部重做），網頁才會用到新版。

2027-01-02 第一次跑的結果：7 副骨架檔案 38.5MB → 7.8MB，顯示記憶體 267MB → 38MB，關鍵影格約少 65%。`hong.html` 換服裝時只留一副服裝播放器，其他的連 WebGL 一起釋放；`red.html` 只留最近 4 隻怪的貼圖，預設改成「骨架動作」，按了才開遊戲畫面。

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
| `talk` | 3.6 秒 | 說話：邊點頭邊對嘴，中間眨一次眼 |

這些動作的節奏照其他角色共用的動作庫（inochi2D-demo 的 actions.js）移植過來；紅沒有笑眼圖，所以「笑」先用半閉眼代替。

## 眼睛（跟 Inochi2D 紅同樣分層）

每隻眼睛拆成 6 層，順序和 Inochi2D 紅一樣，由後到前：眼白、虹膜、眼高光、下睫毛、上眼影紅尾、上睫毛。圖直接用 Inochi2D 紅的眼睛和眉毛圖層（`tools/ino_eye_layers.py` 依臉的位置重新取樣）。

虹膜和高光用一個跟著眼白變形的裁切遮罩（clipping），所以放大或閉眼時不會露出眼白外面，跟 Inochi2D 的 Mask 一樣。閉眼、眼睛變大、果凍眼的變形量是從 Inochi2D 模型的參數直接讀出來（`tools/ino_eye_fields.py` → `ino_eye_fields.json`），再轉到 Spine 的網格上。頁面上「眼睛」那排按鈕會疊在第 2 軌播，身體動作不會停。

## 嘴型

那台電腦補了 6 張整臉嘴型（閉嘴、あ、い、う、え、お，NB3 正面）。為了不讓整張臉換圖時鼻子、腮紅跟著閃，只把嘴巴附近剪成一塊邊緣柔化的補丁，放在臉上面的 `mouth` 插槽，跟臉用同一組折紙權重，所以轉頭時嘴巴會跟著折。待機（setup）用閉嘴。`lipsync` 只有嘴型、`say_A`～`say_O` 各張一秒，頁面「嘴型」那排按鈕疊在第 3 軌播，身體和眼睛照常動。

## 腰

身體換上那台電腦補的 `nb3_torso_ext80`（肚子往裙子裡多畫 80px）。原本的外套身體圖還在最上面，延長的腰當作墊底圖放在裙子後面，上半跟著身體、下半跟著裙子，彎腰搖擺時腰和裙頭之間不會露空。

## 目前限制

- 身體是正面圖，只有頭有 2.5D 轉向。

## 授權

`lib/` 內的 spine-player 屬於 Esoteric Software 的 Spine Runtimes，依其授權條款（`lib/SPINE-RUNTIMES-LICENSE`）使用，需要有效的 Spine 授權。

## 打鬥（側面格鬥骨架）

`assets/hong_side/` 是紅的側面格鬥骨架，用 Google Drive「54_紅/側面_NB3」的 8 個透明部件組成（2026-12-16 晚上的版本）。
頁面上「打鬥」那排按鈕會切到這副骨架：戰鬥待機（手放下）、準備架勢（舉手備戰）、跑步、衝刺跑、跳躍、空中躍起、蹲下、受擊、前踢、掃腿、迴旋踢、上挑踢、空中踢、天殘腳、嵐腳、風車、百裂腿、殘影閃避、大招緋紅迴旋踢。招式結束回到戰鬥待機；按上面兩排任一個按鈕回到正面骨架。

- 14 招全部用同一組部件做**骨骼旋轉＋網格變形**，沒有整張姿勢換圖，所以招式之間有 0.12 秒混合。
- 骨架：hip > chest > head（後髮 4 節，含物理），左右各 大腿 > 小腿 > 腳、上臂 > 前臂 > 手，裙子 2 節（下擺有物理）。手腳是一整條圖，用加權網格在膝蓋、手肘彎。
- 部件疊放順序照答案圖：後髮、arm_near、leg_far、leg_near、身體、裙子、arm_far、頭（檔名的 near/far 和實際前後相反，arm_far 才在身體前面）。
- 嵐腳和大招的紅色刀光沿用舊骨架的 `vfx_crimson_slash.png`（特效，不是身體部件）。
- 手肘的網格混合帶加寬（70px），手彎起來是弧線，不會折出凹痕。
- 跑步、衝刺跑：兩腳差半個週期，往前跨時膝蓋才彎，髖的高度每格算過讓較低的鞋底貼地，身體前傾。
- 近側的腳畫在身體前面、裙子後面，所以上挑踢、天殘腳、大招抬腳時腳不會穿過身體；裙子加了前後兩片（skirt_f、skirt_b），跟著大腿的角度自動掀起。
- 手臂拆成上臂、前臂、手三張圖（`tools/split_arms.py` 從原本的整條手臂切出來，原圖不動），各自掛在自己的骨頭上。手肘那裡前臂有圓頭蓋住上臂，彎起來是清楚的折角，不會像整條軟管一樣彎；手從袖口切開，袖口蓋住手腕，手腕可以單獨轉。
- 大腿頂端藏在裙子下的那一截改成跟著骨盆（hip）走，抬腳時那一截在原地折起來，不會甩到臀部後面露出來。
- 大招緋紅迴旋踢重做成 1.75 秒：先下沉蓄力，迴旋踢和上挑踢都是甩出去略過頭再收回，停頓時仍在微動；手、胸、頭比腿慢幾格跟上；跳起時身體收窄、手往內收當作轉身，再展開成空中踢，落地屈膝緩衝後回到架勢。站地的腳由骨架算高度，不會飄或陷進地面。
- `tools/prep_side2.py`（在複本上）：後髮補上原圖被頭和身體擋住、沒畫的地方，頭髮甩動時不會露出破洞；另做一張 `neck_fill` 墊在下巴和領口之間。

- 2026-12-22 飄髮與新風車（`tools/side_air_flow.py`，貼圖 `hong_side_air.png`，可重複執行，`build_hong_side.py` 重建時自動帶上）：**飄髮**——跳躍、空中躍起、空中踢、天殘腳、大招空中段換成往後橫飄的後髮，上升時髮尾往下拖、下墜時往上揚，落地換回垂髮；**風車** `skill_windmill` 重做——空中一字馬連轉四圈（側面→斜背→背面→斜正面），一字馬專用裙有前後兩層夾住雙腿，龍捲風後半圈在背後、前半圈在前面；所有動作加上黑色安全褲。
- 2026-12-22 踢腿也換上前後兩層的裙子（`side_air_flow.py` 的 `KICKS`）：前踢、掃腿、迴旋踢、上挑踢、空中踢、天殘腳、嵐腳、百裂腿、大招，腿抬高時自動換上，放下換回。裙襬用 7 根扇形骨 `sq_0`～`sq_6`，前緣跟著踢的腿、後緣跟著站的腿；換裙期間安全褲改用長版 `so_leg_*_k`，蓋到襪口。
- 2026-12-23 `look_camera`（`side_air_flow.py`）：頭轉 45 度看鏡頭，疊在待機上播（track 1），播完停住，五官與後髮一起跟著轉；示範頁在戰鬥待機 2 秒後自動播。待機加上呼吸（`chest` 微微升降）。跑步步幅縮小（`build_hong_side.py`）。
- 2026-12-22 新增 4 個動作（`tools/side_moves_extra.py`，只加動畫，圖檔和原有動作沒動）：**百裂腿** `skill_hyakuretsu`（抬膝後小腿連彈 14 下、高低交錯，最後一記高踢收尾）、**前踢** `front_kick`、**蹲下** `crouch`、**受擊** `hurt`。只用腳攻擊；站地的腳用雙骨 IK 釘住，不會滑動或浮起。`build_hong_side.py` 重建時會自動帶上；也可以單獨執行 `python3 tools/side_moves_extra.py`。

- 2026-12-25 **裙子改差分**（`tools/side_skirt.mjs`，貼圖 `hong_side_skirt.png`，網格 `tools/side_skirt_parts.json`）：三片裙子（自然、抬腿約 45 度、抬腿約 100 度）依大腿角度自動換片，每片綁在 `hip`／`thigh_f`／`thigh_b`，換片之間裙襬仍跟著大腿動，始終蓋住大腿。取代先前的前後兩層裙、扇形骨裙襬和黑色安全褲；裙底的大腿根改成深色。風車一字馬專用裙沒有改。需要 node，不用裝套件，`build_hong_side.py` 重建時會自動帶上（大腿根的深色是直接改在 `hong_side.png`，從部件重建時要再補一次）。
- 2026-12-25 **提膝格擋** `leg_check`（`tools/side_moves_extra.py`）：0.62 秒，前腳提膝、小腿直立擋下踢擊，雙手護頭，接招時身體震一下。

驗收與近似（詳見 `tools/side_qa.py`、`tools/prep_side.py`）：

- 8 個部件疊回答案圖幾乎完全吻合（平均色差約 7/255，沒有缺洞）。
- leg_near / leg_far 把黑絲畫到大腿根，但答案圖裙擺到絲襪口之間是皮膚。這裡先用 `prep_side.py` 在複本上把大腿補成膚色（原檔沒動），**建議重生兩條腿**。
- 答案圖的手是張開的，招式裡沒有握拳。

重建：`python3 tools/prep_side.py <側面_NB3 資料夾> side_v1`、`python3 tools/prep_side2.py side_v1 side_v2`，再 `python3 tools/build_hong_side.py side_v2 assets/hong_side assets/hong_brawler/vfx_crimson_slash.png`。
`node tools/side_loadtest.mjs assets/hong_side` 檢查每個動畫能播；`tools/side_verify.mjs` + `tools/side_render.py` 出逐格圖。

`assets/hong_brawler/` 原本是從 ai-vtuber 複製的舊側面骨架，頁面早已不用；2027-01-02 刪掉，只留建置大招要用的刀光特效 `vfx_crimson_slash.png`（舊檔在 git 歷史 db36790 以前）。
- 2026-12-23 風車改成倒立螺旋槳（同一支 `tools/side_air_flow.py`）：翻身雙手撐地，兩腿一字張開當螺旋槳轉約四圈，外圍是黑色筆刷殘影（後半圈在身後、前半圈在身前，用 Spine clipping 分前後），再翻身落地。身體、左右腿是 NB3 透明部件（`hs_body`、`hs_leg_l`、`hs_leg_r`），殘影是 `hs_spin`。取代 12-22 的站姿風車。
- 2026-12-23 風車的身體跟著腿一起轉：側面→正面→另一側→背面輪換（`hs_body`、`hs_front`、`hs_back`），剛好四圈轉回側面。同時修正 `hong_side_air.png` 高度不足、右腿等部件被截掉的錯。
- 2026-12-23 展示頁重排：角色佔滿主畫面，45 個按鈕分成動作、表情、說話、移動、踢技五組。手機在底部用分頁切換（可收起），平板、桌機和手機橫放在右側全部列出。鏡頭依動作自動遠近（`index.html` 的 `SHOTS`，單位是骨架座標 [左, 右, 上]），新增動作幅度較大時在這裡加一行。
- 2026-12-23 側面部件修正（`tools/side_fix_parts.py`）：**脖子**獨立成一層 `neck`（取代 `neck_fill` 墊片，上端跟頭、下端跟胸口），側面和斜背面的身體（`torso`、`qb_torso`）不再帶下巴；側面頭拿掉下巴下面那撮碎髮；裙下大腿換成 NB3 重生的乾淨膚色；側面後髮的髮尾換回原圖的自然髮尖。**動作**：待機與戰鬥待機改成兩腳平貼地面；四個角度的裙子加長到和踢腿、跳躍時換上的裙子一樣長；跳躍時的飄髮縮到和垂髮一樣長（到臀部，`FLOW_FIT`），動作結束前先換回垂髮，不會閃一下。
  - 用 `build_hong_side.py` 重建之後，要再依序執行 `python3 tools/side_fix_parts.py <側面_NB3/修正_20261223>`、`python3 tools/side_air_flow.py`，否則上面的修正會不見。兩支都可以重複執行。
  - 暫用部件：Gemini 畫圖服務過載，以下三處沒有新的 NB3 圖，先由 `side_fix_parts.py` 用原圖修整——45 度頭 `look` 的遠側側髮與脖子、斜背面脖子 `qb_neck`（原圖切出、不含下巴）、後腿 `leg_b` 的裙下膚色。之後有新圖，放成 `look.png`／`qb_neck.png`／`leg_far.png` 再跑一次就會換上。

## 怪物改成乾淨骨架（2027-01-02 起）

- 惡魔騎士（`assets/monsters/knight/`）已改成有父子階層、可在 Spine 編輯器改的骨架，遊戲直接讀同一份檔案。做法、工具和比對結果見 `tools/monsters/clean/README.md`；`spine-game.html` 用遊戲同一支繪圖器播騎士。其他怪還是下面說的錄影版，之後一隻隻換。

## 怪物模型怎麼來的

- 直接錄下遊戲每 1/30 秒畫出的每個部件（位置、旋轉、縮放、透明度、布料網格），再轉成 Spine 骨頭和關鍵影格，所以動作和遊戲裡一致。
- 每個部件一根骨頭，全部掛在 `root` 底下，沒有父子階層；適合檢查動作，要在 Spine 編輯器裡大改動作時不方便。
- 只有角色本體，刀光、火球、落石、光暈等特效不在裡面。
- 遊戲改了動作後的更新順序：`patch.py` → `cap.py` → `src.py` → `build.py` → `site.py` → `look.py - --thumb`（縮圖）。
