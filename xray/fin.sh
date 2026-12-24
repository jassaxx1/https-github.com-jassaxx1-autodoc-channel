cd /tmp/x
while read ep k f; do v=$k.mp4; ffmpeg -v error -y -framerate $f -i f_$ep/%05d.jpg -i $v -map 0:v -map 1:a -c:a copy -c:v libx264 -preset medium -crf 25 -vf "scale=in_range=pc:out_range=tv,format=yuv420p" -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart ready/$k/$v </dev/null; echo $k $(stat -c %s ready/$k/$v) $(ffprobe -v error -show_entries format=duration -of csv=p=0 ready/$k/$v) err=$(ffmpeg -v error -i ready/$k/$v -f null - 2>&1 </dev/null| wc -l); done <<L
xeve christmas-eve-heart 30
xmilk santa-milk 30
xsanta one-night-as-santa 24
xdess dessert-stomach 30
xsmell christmas-smell 30
xdinner christmas-dinner-journey 24
xstill dinner-still-inside 30
xscale christmas-scale 30
xleft bad-leftovers 24
L
