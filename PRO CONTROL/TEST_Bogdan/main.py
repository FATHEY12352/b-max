from RobotAPI import Robot
import numpy as np
from time import time,sleep


my_robot = Robot()

fps = 0
fps_time = time()
fps_count = 0
while True:
    fps_count += 1
    if time() - fps_time >= 1:
        fps = fps_count
        fps_count = 0
        fps_time = time()

    frame0 = my_robot.get_frame(0)
    frame1 = my_robot.get_frame(1)

    if frame0 is None or frame1 is None:
        # Небольшая пауза, чтобы не забивать логгер
        sleep(0.01)
        continue

    combined = np.hstack((frame0, frame1))

    telemetry = {
        "fps": fps,
        "temp": "45.4",
        "status": "working"
    }


    my_robot.send_telemetry(telemetry=telemetry, frame=combined)