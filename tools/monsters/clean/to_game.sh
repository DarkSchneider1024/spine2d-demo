#!/bin/sh
# 把整理好的 Spine 骨架（展示頁這邊是唯一的母檔）複製到遊戲：sh to_game.sh <carrot-games 的 hong-plaza 資料夾> [編號…]
G="$1"; shift; R="$(cd "$(dirname "$0")/../../.." && pwd)"; [ $# -gt 0 ] || set -- knight
for id in "$@"; do mkdir -p "$G/art/spine/$id"; cp "$R/assets/monsters/$id/$id.json" "$R/assets/monsters/$id/$id.atlas" "$R"/assets/monsters/$id/$id*.webp "$G/art/spine/$id/"; rm -f "$G/art/spine/$id/thumb.webp"; echo "$id → $G/art/spine/$id"; done
cp "$R/lib/spine-player.min.js" "$R/lib/SPINE-RUNTIMES-LICENSE" "$G/lib/"
