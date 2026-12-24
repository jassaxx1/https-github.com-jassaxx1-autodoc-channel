n=$1; out=/tmp/x/$2.mp4
ffmpeg -v error -y -framerate 30 -i f_$n/%05d.jpg -i a_$n/mix.wav -af "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000" -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p -color_range tv -vf "scale=in_range=pc:out_range=tv,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -ac 2 -shortest -movflags +faststart $out && ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames -of compact $out
ffmpeg -hide_banner -i $out -af ebur128=peak=true -vn -f null - 2>&1 | grep -E "I:|Peak:" | tail -2
