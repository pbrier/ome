nc openmower.local 8888 | tee `date "+%s"`.mjpg | mplayer -fps 30 -demuxer lavf -vf flip=vflip  -
