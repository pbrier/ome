#!/usr/bin/env python3
"""Sparse-optical-flow visual odometry for the OpenMower camera.

Tracks Shi-Tomasi corners frame-to-frame with Lucas-Kanade optical flow and
reports, at the stream's frame rate (10 FPS by default, see camera.md):

  - horizontal speed  (px/s, or m/s if --distance is given)
  - vertical speed    (px/s, or m/s if --distance is given)
  - horizontal (yaw) rotation rate, in deg/s, derived from the focal length
  - forward displacement (px, or m if --distance is given): the vertical
    speed integrated over time, i.e. a running total distance traveled

The yaw estimate uses the small-angle pinhole relationship: a camera rotation
of theta radians about the vertical axis shifts every image point by
approximately dx = focal_length_px * theta, regardless of scene depth. Real
translation shifts also show up as dx, so this is a rough estimate that mixes
panning and sideways motion -- good enough to flag "the robot is turning" but
not a substitute for a full 6-DoF solve.

All three reported values are smoothed with a first-order low-pass filter
(--tau, default 0.5s) since raw frame-to-frame flow is noisy.
"""
import argparse
import math
import signal
import subprocess
import time

import cv2
import numpy as np

_stop_requested = False


def _request_stop(signum, frame):
    global _stop_requested
    _stop_requested = True

LK_PARAMS = dict(
    winSize=(21, 21),
    maxLevel=3,
    criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
)


def draw_arrow(frame, dx, dy, center, scale=5, color=(0, 0, 255)):
    tip = (int(center[0] + dx * scale), int(center[1] + dy * scale))
    cv2.arrowedLine(frame, center, tip, color, 2, tipLength=0.3)


def draw_outlined_text(frame, text, org):
    """White text with a black outline, readable against any background."""
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)


def draw_hbar(frame, rect, value, max_value, color, label):
    """Horizontal bar filling left/right from a center zero-line, in `rect` = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = rect
    cx = (x0 + x1) // 2

    cv2.rectangle(frame, (x0, y0), (x1, y1), (40, 40, 40), -1)
    cv2.rectangle(frame, (x0, y0), (x1, y1), (200, 200, 200), 1)

    frac = max(-1.0, min(1.0, value / max_value)) if max_value else 0.0
    bar_end = cx + int(frac * ((x1 - x0) // 2))
    x_lo, x_hi = (cx, bar_end) if bar_end >= cx else (bar_end, cx)
    cv2.rectangle(frame, (x_lo, y0), (x_hi, y1), color, -1)
    cv2.line(frame, (cx, y0), (cx, y1), (255, 255, 255), 1)

    cv2.putText(
        frame, f"{label}: {value:+.1f}", (x0 + 8, y1 - 8),
        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA,
    )


def draw_vbar(frame, rect, value, max_value, color, label):
    """Vertical bar filling up/down from a center zero-line, in `rect` = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = rect
    cy = (y0 + y1) // 2

    cv2.rectangle(frame, (x0, y0), (x1, y1), (40, 40, 40), -1)
    cv2.rectangle(frame, (x0, y0), (x1, y1), (200, 200, 200), 1)

    frac = max(-1.0, min(1.0, value / max_value)) if max_value else 0.0
    bar_end = cy + int(frac * ((y1 - y0) // 2))
    y_lo, y_hi = (cy, bar_end) if bar_end >= cy else (bar_end, cy)
    cv2.rectangle(frame, (x0, y_lo), (x1, y_hi), color, -1)
    cv2.line(frame, (x0, cy), (x1, cy), (255, 255, 255), 1)

    cv2.putText(frame, label, (x0 + 4, y0 + 16),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, f"{value:+.1f}", (x0 + 4, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1, cv2.LINE_AA)


class LowPassFilter:
    """Exponential moving average with time constant `tau` (seconds).

    Handles irregular dt: alpha = dt / (tau + dt), so the effective smoothing
    stays correct even if frames arrive late or early.
    """

    def __init__(self, tau):
        self.tau = tau
        self.value = None

    def update(self, raw, dt):
        if self.value is None:
            self.value = raw
        else:
            alpha = dt / (self.tau + dt) if (self.tau + dt) > 0 else 1.0
            self.value += alpha * (raw - self.value)
        return self.value


class ForwardDisplacement:
    """Integrates a forward/backward speed signal over time into a running total.

    Assumes vertical image-plane flow corresponds to forward/backward robot
    motion, which holds for a forward- or down-looking camera (an optical-mouse
    style setup) but not for a purely sideways-looking one.
    """

    def __init__(self):
        self.total = 0.0

    def update(self, speed, dt):
        self.total += speed * dt
        return self.total


def export_graph(path, frames, vy_values, yaw_values, distance_values, heading_values, distance_scale=None):
    """Save a summary figure: vertical speed & yaw rate vs frame, their running

    integrals (forward distance & heading) vs frame, and a turtle plot of the
    dead-reckoned path (heading rotates by the integrated yaw, then each
    frame's incremental forward distance is taken in that heading's direction).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    frames = np.asarray(frames)
    vy_values = np.asarray(vy_values)
    yaw_values = np.asarray(yaw_values)
    distance_values = np.asarray(distance_values)
    heading_values = np.asarray(heading_values)

    if distance_scale is not None:
        vy_plot, speed_unit = vy_values * distance_scale, "m/s"
        distance_plot, distance_unit = distance_values * distance_scale, "m"
    else:
        vy_plot, speed_unit = vy_values, "px/s"
        distance_plot, distance_unit = distance_values, "px"

    # Turtle plot: each frame's incremental forward distance (the derivative of
    # the already-integrated distance, so it stays consistent with the plot
    # above it) is taken in the direction of that frame's cumulative heading.
    steps = np.diff(np.concatenate(([0.0], distance_plot)))
    heading_rad = np.radians(heading_values)
    x = np.concatenate(([0.0], np.cumsum(steps * np.sin(heading_rad))))
    y = np.concatenate(([0.0], np.cumsum(steps * np.cos(heading_rad))))

    fig = plt.figure(figsize=(11, 11))
    gs = fig.add_gridspec(3, 2, height_ratios=[1, 1, 1.6])

    ax = fig.add_subplot(gs[0, 0])
    ax.plot(frames, vy_plot, color="tab:blue")
    ax.set_title(f"vertical speed ({speed_unit})")
    ax.set_xlabel("frame")
    ax.set_ylabel(speed_unit)
    ax.grid(True, alpha=0.3)

    ax = fig.add_subplot(gs[0, 1])
    ax.plot(frames, yaw_values, color="tab:orange")
    ax.set_title("yaw rate (deg/s)")
    ax.set_xlabel("frame")
    ax.set_ylabel("deg/s")
    ax.grid(True, alpha=0.3)

    ax = fig.add_subplot(gs[1, 0])
    ax.plot(frames, distance_plot, color="tab:blue")
    ax.set_title(f"forward distance ({distance_unit})")
    ax.set_xlabel("frame")
    ax.set_ylabel(distance_unit)
    ax.grid(True, alpha=0.3)

    ax = fig.add_subplot(gs[1, 1])
    ax.plot(frames, heading_values, color="tab:orange")
    ax.set_title("heading (deg)")
    ax.set_xlabel("frame")
    ax.set_ylabel("deg")
    ax.grid(True, alpha=0.3)

    ax = fig.add_subplot(gs[2, :])
    ax.plot(x, y, color="tab:green")
    ax.plot(x[0], y[0], marker="o", color="black", label="start")
    ax.plot(x[-1], y[-1], marker="x", color="red", label="end")
    ax.set_title(f"turtle plot of dead-reckoned path ({distance_unit})")
    ax.set_xlabel(distance_unit)
    ax.set_ylabel(distance_unit)
    ax.set_aspect("equal", adjustable="datalim")
    ax.grid(True, alpha=0.3)
    ax.legend()

    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


class FfmpegWriter:
    """Encodes frames to H.264/mp4 via a piped `ffmpeg` process.

    cv2.VideoWriter can't do this directly: the pip opencv-python wheel's
    bundled FFmpeg has no libx264 (only patent-unencumbered codecs like
    mp4v/MJPG, which most browsers won't play), so frames are piped as raw
    BGR to a real ffmpeg process instead. `+faststart` moves the moov atom to
    the front of the file so browsers can start playback before it's fully
    downloaded.
    """

    def __init__(self, path, fps, width, height):
        cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps),
            "-i", "-",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            path,
        ]
        self.process = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame):
        self.process.stdin.write(frame.tobytes())

    def release(self):
        self.process.stdin.close()
        self.process.wait()


class VisualOdometry:
    def __init__(self, focal_length_px, max_corners=200, min_tracked=30):
        self.focal_length_px = focal_length_px
        self.max_corners = max_corners
        self.min_tracked = min_tracked
        self.prev_gray = None
        self.prev_pts = None

    def _detect(self, gray):
        pts = cv2.goodFeaturesToTrack(
            gray, maxCorners=self.max_corners, qualityLevel=0.01, minDistance=7
        )
        return pts

    def update(self, frame, dt):
        """Feed one new frame, return (dx_px, dy_px, yaw_rad) since the last call.

        Returns None on the first frame (no previous frame to compare against)
        or if too few features could be tracked.
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if self.prev_gray is None or self.prev_pts is None:
            self.prev_gray = gray
            self.prev_pts = self._detect(gray)
            return None

        new_pts, status, _ = cv2.calcOpticalFlowPyrLK(
            self.prev_gray, gray, self.prev_pts, None, **LK_PARAMS
        )
        status = status.reshape(-1).astype(bool)
        old_good = self.prev_pts[status]
        new_good = new_pts[status]

        result = None
        if len(new_good) >= self.min_tracked:
            flow = (new_good - old_good).reshape(-1, 2)
            # Median is robust against a handful of mistracked points.
            dx = float(np.median(flow[:, 0]))
            dy = float(np.median(flow[:, 1]))
            yaw_rad = math.atan2(dx, self.focal_length_px)
            result = (dx, dy, yaw_rad)

        # Re-detect once the tracked set has thinned out, otherwise keep tracking.
        if len(new_good) < self.min_tracked:
            self.prev_pts = self._detect(gray)
        else:
            self.prev_pts = new_good.reshape(-1, 1, 2)
        self.prev_gray = gray
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="0", help="camera index or video file path")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=float, default=10.0)
    parser.add_argument(
        "--focal", type=float, default=None,
        help="focal length in pixels; defaults to --width (~typical webcam FOV)",
    )
    parser.add_argument(
        "--distance", type=float, default=None,
        help="distance in meters from camera to the tracked surface; "
             "if given, speeds are also reported in m/s",
    )
    parser.add_argument("--no-display", action="store_true", help="run headless")
    parser.add_argument("--output", default=None, help="write annotated frames to this video file")
    parser.add_argument(
        "--arrows", action="store_true",
        help="overlay a flow arrow (scaled dx/dy) at the frame center",
    )
    parser.add_argument(
        "--bargraph", action="store_true",
        help="overlay a bar graph of horizontal/vertical speed and yaw rate",
    )
    parser.add_argument(
        "--bar-max-speed", type=float, default=300.0,
        help="px/s value that fills the horizontal/vertical bars fully (default: 300)",
    )
    parser.add_argument(
        "--bar-max-yaw", type=float, default=180.0,
        help="deg/s value that fills the yaw bar fully (default: 180)",
    )
    parser.add_argument(
        "--tau", type=float, default=0.5,
        help="low-pass filter time constant in seconds applied to the reported "
             "horizontal/vertical/yaw output (default: 0.5)",
    )
    parser.add_argument(
        "--skip-frames", type=int, default=0,
        help="discard this many frames from the input before processing starts (default: 0)",
    )
    parser.add_argument(
        "--num-frames", type=int, default=0,
        help="stop after reading this many frames (default: 0 = unlimited)",
    )
    parser.add_argument(
        "--step-frames", type=int, default=0,
        help="discard this many extra frames after each processed frame (default: 0)",
    )
    parser.add_argument(
        "--export-graph", default=None,
        help="save a matplotlib summary figure (vertical speed & yaw rate vs frame, "
             "their integrals, and a turtle plot of the dead-reckoned path) to this "
             "file when the run ends",
    )
    args = parser.parse_args()

    source = int(args.source) if args.source.isdigit() else args.source
    focal_length_px = args.focal if args.focal is not None else args.width

    signal.signal(signal.SIGINT, _request_stop)
    signal.signal(signal.SIGTERM, _request_stop)

    cam = cv2.VideoCapture(source)
    cam.set(cv2.CAP_PROP_FPS, args.fps)
    cam.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cam.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)

    for _ in range(args.skip_frames):
        if not cam.read()[0]:
            break

    vo = VisualOdometry(focal_length_px)
    vx_filter = LowPassFilter(args.tau)
    vy_filter = LowPassFilter(args.tau)
    yaw_filter = LowPassFilter(args.tau)
    forward_distance = ForwardDisplacement()
    heading_deg = 0.0
    history_frame, history_vy, history_yaw = [], [], []
    history_distance, history_heading = [], []
    last_time = time.time()
    is_file = isinstance(source, str)  # files decode far faster than realtime
    writer = None
    HBAR_THICKNESS = 30
    VBAR_THICKNESS = 40

    try:
        frame_nr = 0
        frames_read = 0
        while not _stop_requested:
            loop_start = time.time()
            ret, frame = cam.read()
            if not ret:
                break
            frames_read += 1
            for _ in range(args.step_frames):
                if not cam.read()[0]:
                    break
            h, w = frame.shape[:2]

            if args.output and writer is None:
                writer = FfmpegWriter(args.output, args.fps, w, h)

            if is_file:
                elapsed = time.time() - loop_start
                time.sleep(max(0.0, 1.0 / args.fps - elapsed))

            now = time.time()
            dt = now - last_time
            last_time = now
            if dt <= 0:
                dt = 1.0 / args.fps

            result = vo.update(frame, dt)
            if result is not None:
                dx, dy, yaw_rad = result
                vx_px = vx_filter.update(dx / dt, dt)
                vy_px = vy_filter.update(dy / dt, dt)
                yaw_deg_s = yaw_filter.update(math.degrees(yaw_rad) / dt, dt)
                distance_px = forward_distance.update(vy_px, dt)
                heading_deg += yaw_deg_s * dt

                line = f"frame={frame_nr}  horizontal={vx_px:+7.1f} px/s  vertical={vy_px:+7.1f} px/s  yaw={yaw_deg_s:+6.2f} deg/s"
                if args.distance is not None:
                    scale = args.distance / focal_length_px
                    line += f"  |  horizontal={vx_px * scale:+.3f} m/s  vertical={vy_px * scale:+.3f} m/s"
                    line += f"  |  forward_distance={distance_px * scale:+.3f} m"
                else:
                    line += f"  |  forward_distance={distance_px:+.1f} px"
                print(line, flush=True)
                frame_nr += 1

                if args.export_graph:
                    history_frame.append(frames_read)
                    history_vy.append(vy_px)
                    history_yaw.append(yaw_deg_s)
                    history_distance.append(distance_px)
                    history_heading.append(heading_deg)
                if args.arrows:
                    draw_arrow(frame, dx, dy, (w // 2, h // 2))
                if args.bargraph:
                    draw_hbar(
                        frame, (0, 0, w, HBAR_THICKNESS),
                        yaw_deg_s, args.bar_max_yaw, (255, 150, 0), "yaw deg/s",
                    )
                    draw_hbar(
                        frame, (0, h - HBAR_THICKNESS, w, h),
                        vx_px, args.bar_max_speed, (0, 200, 0), "horizontal px/s",
                    )
                    draw_vbar(
                        frame, (0, HBAR_THICKNESS, VBAR_THICKNESS, h - HBAR_THICKNESS),
                        vy_px, args.bar_max_speed, (0, 150, 255), "V",
                    )
                    # Forward displacement is the integral of the vertical speed, so its
                    # rate is the same tau-filtered vy_px shown on the left "V" bar.
                    draw_vbar(
                        frame, (w - VBAR_THICKNESS, HBAR_THICKNESS, w, h - HBAR_THICKNESS),
                        vy_px, args.bar_max_speed, (150, 0, 255), "FWD",
                    )

            draw_outlined_text(frame, f"frame: {frames_read}", (w - 160, 24))

            if writer is not None:
                writer.write(frame)

            if not args.no_display:
                cv2.imshow("visual odometry", frame)
                if cv2.waitKey(1) == ord("q"):
                    break

            if args.num_frames > 0 and frames_read >= args.num_frames:
                break
    finally:
        cam.release()
        if writer is not None:
            writer.release()
        if not args.no_display:
            cv2.destroyAllWindows()
        if args.export_graph:
            if history_frame:
                scale = args.distance / focal_length_px if args.distance is not None else None
                export_graph(
                    args.export_graph, history_frame, history_vy, history_yaw,
                    history_distance, history_heading, distance_scale=scale,
                )
            else:
                print("--export-graph: no frames were tracked, nothing to plot", flush=True)


if __name__ == "__main__":
    main()
