# 乾淨骨架（2027-01-02 起，先做惡魔騎士）

目標：小怪和 BOSS 都以 Spine 骨架為準，遊戲只決定「播哪個動作、畫在哪」，長相和動作都在 Spine 檔裡改。

- **母檔在這裡**：`assets/monsters/<編號>/<編號>.json`、`.atlas`、圖集 `.webp`。在 Spine 4.2 編輯器用「匯入資料」開 `.json`，改完照原名匯出覆蓋，再跑 `sh to_game.sh <hong-plaza 資料夾> <編號>` 複製到遊戲（`art/spine/<編號>/`）。
- **遊戲怎麼畫**：`hong-plaza/spine.js` 是所有 Spine 怪共用的繪圖器，只開一個 WebGL 環境，一隻畫好就貼到主畫面。`spine-game.html` 用同一支程式（`lib/game/spine.js`）畫騎士，可以在瀏覽器確認。
- **騎士的骨架**：root → body（傾身、呼吸）→ hip（走路上下）→ 兩條腿各兩節（大腿、小腿）、手臂三節（上臂、前臂、拿劍的手）；披風、胸甲是網格（`cape`、`top`）。換圖招式在 `pose` 骨頭上換整張圖。
- **動作**：`idle` 待機、`walk` 走路（1.93 秒一步循環，遊戲依走速調播放速度）、`rest` 收勢、`stagger` 被打暈、`wind` 出手前蓄力、`cut1～3` 三張出刀圖、`ko` 倒地。
- **遊戲對應**：`game.js` 的 `knightSpine()` 依騎士狀態選動作（`slash1`→`wind`、`slash2`→`cut1～3`、`leap2`→`cut2`……），刀光特效還是遊戲畫。

## 從舊畫法轉過來的工具（一次性）

在 node 裡直接跑遊戲原本的騎士程式（假的 DOM／WebGL，`@napi-rs/canvas` 當畫布），錄下每格畫了什麼，再整理成分層骨架：

```
node record.mjs rec                     # GAME=<hong-plaza> 可指定遊戲資料夾；同時存「改之前」的每格畫面
python3 build_knight.py rec <hong-plaza> out/knight
node bounds.mjs out/knight knight ../../../lib/spine-player.min.js
node verify_knight.mjs out/knight rec ../../../lib/spine-player.min.js ver   # 用官方 Spine 執行檔播新骨架，和舊畫面逐格比
```

2027-01-02 第一次：9 個動作和遊戲原本畫面比，容許 1px 邊緣誤差後，差異最多 0.96% 像素。披風、胸甲的布料改成 10×11 的網格（原本 27×31），看不出差別。`wind` 的微抖在遊戲裡跟著總時間走，這裡從動作開始算，相位不同。

2027-01-02 修正：劍尖不可以低過腳底（2D 遊戲腳底是最低點）。`node lift_sword.mjs <knight 資料夾> <spine-player.min.js>` 會算每個零件動作裡劍尖的最低點，不夠高就把上臂整段抬高：收勢抬 11 度、被打暈抬 27 度、待機 1 度。之後在編輯器改動作時也請守這條。

## 狼人家族（2027-01-02）

`assets/monsters/werewolf/`：狼人、飛斧狼人、弩手狼人、盾衛狼人、鉤爪狼人、刺客狼人共用一副骨架，每種一個造型（skin），武器、盾、頭盔都在造型裡（`g_<裝備>` 骨頭＋插槽）。
動作：`idle`、`walk`（遊戲依走速調速度）、`wind`、`act`（0～1 秒＝狀態進度）、`recover`（出手後 0.25 秒）、`stun`；不同的種類用 `<種類>/<動作>`，例如 `wtk/wind`。原本 FoeRig 的動作也原樣放在 `base/<名稱>`（補間換成等價的貝茲曲線）。
動作修正：飛斧狼人、刺客狼人原本出手時武器一直豎著，像拿著斧頭出拳；改成出手時斧頭往前砍、匕首往前刺（`fix_swing.py whx:75 asn:90`）。所有裝備都檢查過不低於腳底（`check_low.mjs`）。

重建：`node rec_family.mjs fam wolf whx wxb wtk wcl asn` → `python3 build_family.py fam/family.json <hong-plaza> werewolf wolf out/werewolf` → `python3 fix_swing.py out/werewolf/werewolf.json whx:75 asn:90` → `python3 add_base.py out/werewolf/werewolf.json <hong-plaza>/art/mon/mon.json werewolf` → `node bounds.mjs out/werewolf werewolf <spine-player.min.js>`。
