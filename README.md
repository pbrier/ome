# OpenMowerEnhancements

## The backstory

My friend *Jaap* thought I was in need of a hobby project, so he donated me a 
[OpenMower](http://openmower.de). Actually, it is a nicely modified stock (new) 
YardForce 500 with an OpenMower mainboard, RPI and Wifi Dongle, Ublox (Ardusimple) GPS. 

![ImageOfTheOpenMower](OpenMowerInside.jpg)

Take note of the nice decal on the outside!

# The Enhancements

As for the enhancements: I see some room for improvement. Let's experiment and
see what works. If some of the ideas work out, I'll see if they can be merged
back into the OpenMower project (if not already done). 

- [ ] [Securing](secure/secure.md) your openmower
- [ ] Installing a [camera](camera/camera.md) for remote supervision of the robot and some improved pose-estimation (visual odometry).
- [ ] Improved [pose-estimation](pose/estimate.md) by using a 2nd (or dual antenna) GPS receiver (determining heading with a single antenna GPS is 'problematic')
- [ ] Using a [TOF camera](tofcamera/tofcamera.md) or Lidar for improved pose estimation and obstacle avoidance
- [ ] Improved (remote) diagnostics (via MQTT)
- [ ] Properly hosted app (with secure access to robot locally and remote)
- [ ] Migrate to `ROS2`: `ROS1` is EOL and there are many reasons to switch 
(and some reasons not to), For this also have a look at [OpenMowerNext](https://jkaflik.github.io/OpenMowerNext/) and [MogliNext](https://github.com/mowglinext/mowglinext)

In this repo I will document my findings and possible improvements. This is a side-project for me, so be patient...
I'll be using AI for experiments, so expect funky solutions, poor code quality and weird results.

# Wishlist
- [X] Alternative map layers in the App: use my favorite map tile source and allow me to 
make my own custom (annotated) map layers (more recent/accurate local maps). See [here](map/map-sources.jpg)
- [ ] Allow the app server and robot (mqtt) backend to be different, allow for 
switching of robots, and using other 3rd party MQTT servers and https://, wss:// 
connections
- [X] Live video streams in App. See [here](app/video-feed.png)
- [ ] Snapshot image when robot stops or is in error (sent via MQTT or uploaded 
to persistent storage)
- [ ] Always allow manual robot control int the App
- [ ] Always allow stop/abort mission control in the App (also during undocking etc.)
- [ ] RTCM via Wireless link (instead of NTRIP server)
- [ ] More diagnostics in the App (ntrip age etc.)
- [ ] Separate the `datum` of the map from the base-station location and allow 
multiple base-station locations to be enabled or disabled and easily moved. 
I would like to prevent too much damage to the grass around the base-station, and
not need to reposition the map every time

