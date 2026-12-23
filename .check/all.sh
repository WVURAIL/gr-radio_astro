# usage: all.sh <tag> <examples folder> program...
tag=$1; ex=$2; shift 2
for p in "$@"; do
  w=$(mktemp -d); cp -r $ex/nsf $w/nsf; cd $w/nsf; [ -f /tmp/gen/$p.py ] && [ "$tag" = generated ] && cp /tmp/gen/$p.py .
  python3 $CHK/setconf.py; c=$(grep -oE 'ObsName = ObsName = "[A-Za-z0-9]+"' $p.py | head -1 | cut -d'"' -f2)
  sleep 300 | python3 -u $CHK/run_one.py $p > log 2>&1 & 
  for i in $(seq 1 ${T:-22}); do sleep 1; pgrep -f "run_one.py $p" >/dev/null || break; done
  pkill -INT -f "run_one.py $p"; s=0; while pgrep -f "run_one.py $p" >/dev/null && [ $s -lt 20 ]; do sleep 1; s=$((s+1)); done
  if [ $s -ge 20 ]; then q="DID NOT STOP"; pkill -9 -f "run_one.py $p"; else q="stopped in ${s}s"; fi; pkill -f "sleep 300"; wait 2>/dev/null
  echo "RUN [$tag] $p ran ${i}s, $q; $(grep -E '^(ValueError|RuntimeError|TypeError|NameError|AttributeError|KeyError|IndexError|UnboundLocalError|ImportError|ModuleNotFoundError)' log | tail -1 | cut -c1-150) $(grep -c 'FAKE stream on' log) start; $(grep 'OUT OF RANGE' log | head -1)"
  python3 $CHK/read.py $p $c.conf 2>&1 | grep -E "^RUN|Error" | tail -1 | sed 's/^/  /'
done
