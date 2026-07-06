# Localization / Pose Estimate

The robot needs a good estimate of its current position in order to navigate properly. This is a well known and difficult problem. 

### GPS

RTK-GPS solves this by haveing the ability to determine a position in space downto the centimeter level (using satelites located 20.000km away in space!). However there are limitations

- Accuracy can only be achieved using clear-sky uninterrupted signals from the satelites. Fog, Rain and thunder, solar flares all can mess things up. 
- A realtime (<1 second latency) RTK data-stream is required from a nearby (<10km baseline reference) station
- Obstructions from buildings, trees or bushes impair the reception and cause loss of accuracy or failure to determine the position at all
- Relfections from buildings, the ground or nearby structures can cause false readings
- Signal interference (you embedded computer, mobile phone, WiFi etc.) can also mess up things. Let alone deliberate interference by Jamming emitters of your eastern neighbors.

### Dual antenna

Two antennas can improve things. Haveing two receivers mounted at diferent locations, fading can be mitigated. Also: immedate heading estimations can be made using the two determined locations of the two antennas

### Antenna Array

Using an array of antennas can even further improve matters, as you can mittigate multi-path reception

https://insidegnss.com/geometric-beamforming-with-low-cost-antenna-arrays/


### Tripple-band receivers

Using more than 2 frequency bands can also improve the position estimation, as there is more (redundant) information available at different frequencies. Some of the atmospheric disturbances can be estimated locally without the RTK signal and multi-path receptions can be cancelled more effectively.


# Vision (2D/3D)

Just as you percieve the environment with your eyes to determine your location, a robot can use vision.

### Lidar, TOF cameras

TOF cameras provide a direct depth image

Lidar is a scanning distance measurement


# Acoustic

Ultrasonic distance measurement






