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
- [ ] Using a TOF camera or Lidar for improved pose estimation and obstacle avoidance
- [ ] Improved (remote) diagnostics (via MQTT)
- [ ] Properly hosted app (with secure access to robot locally and remote)
- [ ] Migrate to `ROS2`: `ROS1` is EOL and there are many reasons to switch 
(and some reasons not to)

In this repo I will document my findings and possible improvements. This is a side-project for me, so be patient...


