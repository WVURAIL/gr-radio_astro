#!/bin/bash
export SMOKE=$PWD/smoke
sed -i 's/AZ,EL/A180E55/' smoke/out/*.py      # the pointing has to be filled in before observing
one(){ r=/tmp/o_$(basename $1); timeout 90 python3 smoke/run.py "$1" > $r 2>&1; n=$(basename $1 .py); echo "RES|$n|$(grep -a '^RESULT|' $r | tail -1)|trouble lines $(grep -aciE 'handler caught|traceback|error|exception' $r)"; grep -a '^SIM' $r | awk '!s[$0]++' | head -24 | sed "s|^|RES\|$n\||"; grep -aiE 'handler caught|traceback|error|exception' $r | sort | uniq -c | head -5 | sed "s|^|RES\|$n\|LOG |"; grep -aq '^RESULT|' $r || tail -4 $r | sed "s|^|RES\|$n\|LOG |"; }
export -f one
ls smoke/out/*.py smoke/saved_fmradio.py | xargs -P 4 -I{} bash -c 'one {}'
