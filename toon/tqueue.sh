cd /tmp/x; for n in "$@"; do s=$(date +%s); for k in 0 1 2 3; do node trender.js $n $k 4 & done; wait; echo "$n rendered $(ls f_$n | wc -l) frames in $(( $(date +%s)-s ))s"; done
