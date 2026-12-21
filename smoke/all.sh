#!/bin/bash
sed -i 's/AZ,EL/A180E55/; s#/home/dspradio/grc_data/#/tmp/#' smoke/out_*/*.py
for f in smoke/out_new/*.py; do n=$(basename $f); diff <(sed 's/sinc_window/sinc/g' smoke/out_old/$n) <(sed 's/sinc_window/sinc/g' $f) | grep '^[<>]' | sort | uniq -c | sed "s|^|DIFF\|$n\||"; echo "DIFF|$n|end"; done
one(){ r=/tmp/o_$(echo $1 | tr / _); timeout 100 python3 smoke/run.py "$1" > $r 2>&1; n=$(echo $1 | sed 's#smoke/out_##; s/\.py//'); echo "RES|$n|$(grep -a '^RESULT|' $r | tail -1 | cut -c1-330)"; grep -a '^LEN' $r | sed "s|^|RES\|$n\||"; grep -aq '^LEN' $r || tail -5 $r | sed "s|^|RES\|$n\|LOG |"; }
export -f one
ls smoke/out_old/*.py smoke/out_new/*.py | xargs -P 4 -I{} bash -c 'one {}'
