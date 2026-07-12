# Visual odometry

This is an experiment to see if we can extract motion information from the camera image (visual odometry).

A tool has been `viped` to extract motion from the video frames.
This is the command-line doc:

```
usage: visual_odometry.py [-h] [--source SOURCE] [--width WIDTH]
                          [--height HEIGHT] [--fps FPS] [--focal FOCAL]
                          [--distance DISTANCE] [--no-display]
                          [--output OUTPUT] [--arrows] [--bargraph]
                          [--bar-max-speed BAR_MAX_SPEED]
                          [--bar-max-yaw BAR_MAX_YAW] [--tau TAU]
                          [--skip-frames SKIP_FRAMES]
                          [--num-frames NUM_FRAMES]
                          [--step-frames STEP_FRAMES]
                          [--export-graph EXPORT_GRAPH]

Sparse-optical-flow visual odometry for the OpenMower camera. Tracks Shi-
Tomasi corners frame-to-frame with Lucas-Kanade optical flow and reports, at
the stream's frame rate (10 FPS by default, see camera.md): - horizontal speed
(px/s, or m/s if --distance is given) - vertical speed (px/s, or m/s if
--distance is given) - horizontal (yaw) rotation rate, in deg/s, derived from
the focal length - forward displacement (px, or m if --distance is given): the
vertical speed integrated over time, i.e. a running total distance traveled
The yaw estimate uses the small-angle pinhole relationship: a camera rotation
of theta radians about the vertical axis shifts every image point by
approximately dx = focal_length_px * theta, regardless of scene depth. Real
translation shifts also show up as dx, so this is a rough estimate that mixes
panning and sideways motion -- good enough to flag "the robot is turning" but
not a substitute for a full 6-DoF solve. All three reported values are
smoothed with a first-order low-pass filter (--tau, default 0.5s) since raw
frame-to-frame flow is noisy.

options:
  -h, --help            show this help message and exit
  --source SOURCE       camera index or video file path
  --width WIDTH
  --height HEIGHT
  --fps FPS
  --focal FOCAL         focal length in pixels; defaults to --width (~typical
                        webcam FOV)
  --distance DISTANCE   distance in meters from camera to the tracked surface;
                        if given, speeds are also reported in m/s
  --no-display          run headless
  --output OUTPUT       write annotated frames to this video file
  --arrows              overlay a flow arrow (scaled dx/dy) at the frame
                        center
  --bargraph            overlay a bar graph of horizontal/vertical speed and
                        yaw rate
  --bar-max-speed BAR_MAX_SPEED
                        px/s value that fills the horizontal/vertical bars
                        fully (default: 300)
  --bar-max-yaw BAR_MAX_YAW
                        deg/s value that fills the yaw bar fully (default:
                        180)
  --tau TAU             low-pass filter time constant in seconds applied to
                        the reported horizontal/vertical/yaw output (default:
                        0.5)
  --skip-frames SKIP_FRAMES
                        discard this many frames from the input before
                        processing starts (default: 0)
  --num-frames NUM_FRAMES
                        stop after reading this many frames (default: 0 =
                        unlimited)
  --step-frames STEP_FRAMES
                        discard this many extra frames after each processed
                        frame (default: 0)
  --export-graph EXPORT_GRAPH
                        save a matplotlib summary figure (vertical speed & yaw
                        rate vs frame, their integrals, and a turtle plot of
                        the dead-reckoned path) to this file when the run ends
```

# Results

When applied to a [test video](../video/test1.mjpg_annotated.mp4) (made with a 640x480 global shutter USB camera) we get the following results:

![image-results](../video/test1.mjpg.png)

