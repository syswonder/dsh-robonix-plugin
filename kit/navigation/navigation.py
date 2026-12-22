"""Direct waypoint control and sparse occupancy mapping from simulator poses.

No localization or global planner. The caller supplies clear waypoints and
handles the elevator. Floor labels assume the lift is on the robot's level
during mapping, as in the single-car trip.
"""
import math
import time


RESOLUTION = 0.2
MAX_RANGE = 8.0


def _sample(state):
    if state.get("paused") or (state.get("lift") or {}).get("moving"):
        raise RuntimeError("Cannot navigate while paused or riding")
    pose = state["x"], state["y"], state["yaw"]
    scan = state["scan"]
    if (not all(map(math.isfinite, pose)) or len(scan) < 72
            or not all(0 <= r <= MAX_RANGE for r in scan)):
        raise RuntimeError("Invalid pose or lidar scan")
    return (*pose, scan, (state.get("lift") or {}).get("floor", 0))


def _blocked(scan, reverse):
    # Inspect the swept corridor in the commanded direction, including
    # the 0.12 m the base can travel before the velocity watchdog expires.
    for i, radius in enumerate(scan):
        if radius > 0.7:
            continue
        angle = math.tau * i / len(scan)
        along = radius * math.cos(angle) * (-1 if reverse else 1)
        if 0 <= along <= 0.54 and abs(radius * math.sin(angle)) <= 0.32:
            return True
    return False


class Navigator:
    def __init__(self, io):
        self.io = io
        self._floors = {}

    def _integrate(self, x, y, yaw, scan, floor):
        cells, count = self._floors.get(str(floor), ({}, 0))
        hits = set()
        for i, radius in enumerate(scan):
            angle = yaw + math.tau * i / len(scan)
            dx, dy = math.cos(angle), math.sin(angle)
            # Sample at half-cell intervals. Current hits override free
            # observations within a scan. Later scans can clear old doors.
            for step in range(math.ceil(radius * 2 / RESOLUTION)):
                d = step * 0.5
                cells[math.floor(x / RESOLUTION + d * dx),
                      math.floor(y / RESOLUTION + d * dy)] = False
            if radius < MAX_RANGE:
                hits.add((math.floor((x + radius * dx) / RESOLUTION),
                          math.floor((y + radius * dy) / RESOLUTION)))
        cells.update(dict.fromkeys(hits, True))
        self._floors[str(floor)] = cells, count + 1

    def observe(self, state=None):
        """Integrate a stationary-floor sample, acquiring one if omitted."""
        self._integrate(*_sample(self.io.sense() if state is None else state))
        return self.snapshot()

    def snapshot(self):
        floors = {}
        for floor, (cells, count) in self._floors.items():
            hits = sum(cells.values())
            floors[floor] = dict(scans=count, occupied=hits, free=len(cells) - hits)
        return dict(source="simulator_pose_lidar", resolution_m=RESOLUTION, floors=floors)

    def navigate(self, x, y, timeout=60.0):
        """Follow one clear segment. Never turn around just to back out."""
        try:
            if not all(map(math.isfinite, (x, y, timeout))) or timeout <= 0:
                raise ValueError("Expected finite target and positive timeout")
            deadline = time.monotonic() + timeout
            reverse = None
            while True:
                px, py, yaw, scan, floor = _sample(self.io.sense())
                self._integrate(px, py, yaw, scan, floor)
                if time.monotonic() >= deadline:
                    raise TimeoutError("Waypoint timed out")
                distance = math.hypot(x - px, y - py)
                if distance <= 0.08:
                    return dict(x=px, y=py, yaw=yaw, floor=floor, distance=distance)
                bearing = math.atan2(y - py, x - px) - yaw
                if reverse is None:
                    reverse = math.cos(bearing) < -0.5
                error = math.remainder(bearing + (math.pi if reverse else 0), math.tau)
                speed = min(0.4, 2 * distance) if abs(error) < 0.35 else 0.0
                if speed and _blocked(scan, reverse):
                    raise RuntimeError("Obstacle in waypoint path")
                self.io.twist(-speed if reverse else speed, max(-1., min(1., 4 * error)))
                time.sleep(0.05)
        finally:
            self.io.twist(0., 0.)
