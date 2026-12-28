cd "$(dirname "$0")/.."; export PYTHONIOENCODING=utf-8
python srv8.py "$PWD/rec" & SP=$!; sleep 1
timeout 40 python -X utf8 spn/src.py | cut -c1-120
n=0; P=; for f in "foe:arch foe:asn foe:axe foe:bat foe:bird foe:bone foe:brute foe:bsw foe:giant foe:gmage foe:gob foe:gobb foe:gred foe:grider foe:gxb foe:horse foe:soldier foe:tank foe:wcl foe:whx foe:wolf foe:wraith foe:wtk foe:wxb" "boss:knight boss:werewolf boss:dire boss:king boss:king2 boss:troll" "boss:colossus boss:elder boss:drake boss:demon1 boss:demon2 boss:demon3 boss:demon4 boss:dtail" "siege:beast siege:gob siege:bone siege:wolf siege:mage siege:troll siege:bat siege:ladder siege:front"; do n=$((n+1)); timeout 300 python -X utf8 spn/cap.py $f > spn/c$n.log 2>&1 & P="$P $!"; done; wait $P; kill $SP
grep -h "失敗\|沒收\|圖 " spn/c?.log
L=($(ls spn/raw | sed 's/.json//')); P=; for i in 0 1 2 3; do A=(); for ((j=i;j<${#L[@]};j+=4)); do A+=(${L[j]}); done; timeout 500 python -X utf8 spn/build.py spn/out ${A[@]} > spn/blog/$i.log 2>&1 & P="$P $!"; done; wait $P; grep -h "Error\|失敗" spn/blog/?.log
cat spn/blog/?.log | wc -l; python -X utf8 spn/site.py C:/GitRoot/CarrotStudio/spine2d-demo
