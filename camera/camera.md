# Camera

You can install a RPI camera, but the (flat) cable to the front is going 
to be long and sensitive (mechanically and for signal integrity), so I opted
for a USB (2 MPixel, [UVC](https://en.wikipedia.org/wiki/USB_video_device_class)) 
camera. In the Yardforce robot it fits nicely in the front plastic part.
The only downside is that the height of the camera equals the height of the 
charging paddles, so there is a risk of poking out the robot's eye.

![Camera](camera.jpg)

So what does the camera see:

![docking](docking.jpg)

This is a picture of the docking station (with added white stripe). Note 
that when using such a low-end webcam (not a [global shutter](https://www.raspberrypi.com/products/raspberry-pi-global-shutter-camera/)) camera will introduce motion blur and motion artifacts, but we have to start somewhere! There are USB global shutter cameras but they are a bit more expensive. We'll deal with that later.

## How to use the camera

You can use the camera using the RPI included [`v4l2-ctl`](https://manpages.debian.org/unstable/v4l-utils/v4l2-ctl.1.en.html) application. There's a ton of options, but it can save to file and stream to the network.
Next is an example command that will record *600 frames* to a file at *10 frames/second* (1 minute total). 

The option `--set-parm=10` sets the framerate and `--stream-count=600` the number of frames. If you omit the last option, it will save until stopped (by `Ctrl-C` or `kill`) and if you do not set the framerate, it will try to achieve the default (fastest?) framerate.

```
$ v4l2-ctl --set-parm=10 --device /dev/video0 --set-fmt-video=width=1920,height=1080,pixelformat=MJPG --stream-mmap --stream-to=/tmp/undock.mjpg --stream-count=600 
```

The recorded file can be played with `mplayer` (`vlc` will not play it, and many other players only show the 1st frame).

## Streaming via the network

Two options: use existing SW on RPI or use a docker container to stream it

### Stream using installed software
You can use `v4l2-ctl` to stream to `stdout` and use `netcat` to forward it:
```
$ v4l2-ctl --set-parm=10 --device /dev/video0 --set-fmt-video=width=1920,height=1080,pixelformat=MJPG --stream-mmap --stream-to=- | nc -l 8888
```
And on the other side pick it up with mplayer:
```
$ nc openmower.local 8888 | mplayer -fps 30 -demuxer lavf "http://openmower.local:8888/?action=stream&ignored.mjpg"
```
or to save to a file:
```
$ nc openmower.local 8888 > test.mjpg # save to file
$ mplayer test.mjpg # play the file
```

### Streaming using v4l2-ctl and `qvidcap`
note: You have to set `pixelformat=0` (uncompressed) 
otherwise qvidcap does not seem to understand it.
Depending on your network you may need to reduce your framerate:
```
# on host PC (to show the image) start qvidcap:
$ qvidcap -p
# On your openmower, start sending the video stream 
$ v4l2-ctl --set-parm=4 --device /dev/video0 --set-fmt-video=width=1920,height=1080,pixelformat=0 --stream-mmap --stream-to-host [your-host-pc-ip]
```
### Docker route (rtps server)

https://github.com/mpromonet/v4l2rtspserver
```
$ docker run --privileged --device=/dev/video0 -v /dev:/dev -p 8554:8554 -it mpromonet/v4l2rtspserver
```
Seems to do the job, but I'm not able to view the stream in any way (used `VLC` and `mplayer`)

https://hub.docker.com/r/mpromonet/webrtc-streamer/
Does not seem to run (missing sll libraries?)

### Docker `mjepgstreamer`
So the final contender: `mjpegstreamer` in a docker container: https://github.com/patsoffice/docker-mjpg-streamer

```
$ docker run -d --device=/dev/video0 -p 8888:8080   patsoffice/mjpg-streamer mjpg_streamer mjpg_streamer -i 'input_uvc.so -d /dev/video0'
```

*Note: You need the explicit commandline for `mjpegstreamer` as the intial start command seems to complain about not finding `/dev/video0`

And now point your browser to: `http://openmower.local:8888/?action=stream_0`

and we have an image!

![browser-image.jpg](browser-image.jpg)
Yes: it is upside down. We'll deal with that later.

You can also use mplayer again:
```
$ mplayer -fps 30 -demuxer lavf "http://openmower.local:8888/?action=stream&ignored.mjpg"
```
CPU load on the RPI seems to be low: <1% while streaming!

### Some image-processing in openCV (docker route)
OK. We need to do some image processing anyway, so lets use OpenCV. 
We could install all the dependencies on the target, but this will add a 
lot of clutter and in the spirit of OpenMower: lets use a docker container.

```
# A simple opencv program to capture images
import time
import cv2

print("open camera")
cam = cv2.VideoCapture(0) # open default camera (0)
cam.set(cv2.CAP_PROP_FPS, 10)
cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)  # 1600
cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480) # 1200

# Get the default frame width and height
frame_width = int(cam.get(cv2.CAP_PROP_FRAME_WIDTH))
frame_height = int(cam.get(cv2.CAP_PROP_FRAME_HEIGHT))
print("size:", frame_width, frame_height)

n = 0
last_time = time.time()
while True:
    ret, frame = cam.read()
    n +=1 
    if n % 100 == 0:
        print(100 / (time.time()-last_time) )
        last_time = time.time()
        cv2.imwrite( "/ws/{}.jpg".format(n) , frame)
    if cv2.waitKey(1) == ord('q'):
        break
cam.release()
```

Lets run it:

```
$ docker run -ti --device /dev/video0 -v `pwd`:/ws sgtwilko/rpi-raspbian-opencv:latest /bin/bash -c "python3 /ws/cap.py"
```

This seems to get *10 fps* at *10%* system load.

Now for some [Image Processing!](imageprocessing.md)

And Why not show the image in the [app](app/app.md)