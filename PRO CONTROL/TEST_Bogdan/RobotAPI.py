import logging
# import sys
import os
import cv2
import socket
import numpy as np
import time
from datetime import datetime
import zmq
from zmq.utils import monitor as zmq_monitor
from picamera2 import Picamera2
from libcamera import Transform
import threading
import json

class FatalLogger(logging.Logger):
    def critical(self, msg, *args, **kwargs):
        super().critical(msg, *args, **kwargs)
        super().critical("!!! ПРОГРАММА ОСТАНОВЛЕНА ИЗ-ЗА ВЫШЕУКАЗАННОЙ ОШИБКИ !!!")
        os._exit(1)

class Robot():
    def __init__(self, TCP_PORT=9999, flag_cameras=True, flag_connect=True, jpeg_quality=80, cameras_config={"transform": Transform(vflip=True, hflip=True), "main": {"size": (640, 480), "format": "BGR888"}, "controls":{"FrameRate": 60}}):
        self.logs = []
        self.flag_cameras = flag_cameras
        self.flag_connect = flag_connect

        self.make_logger()

        if self.flag_cameras:
            self.cameras = self.init_cameras(cameras_config)
            self.jpeg_quality = jpeg_quality
            self.thread_stream_cameras = None
            self.frame=None

        if self.flag_connect:
            self.flag_connection = False

            self.telemetry = {}

            self.thread_zmq = threading.Thread(target=self.zmq_server, args=(5555,), daemon=True)
            self.thread_zmq.start()


    def make_logger(self):
        def cleanup_old_logs(folder):
            # Получаем список всех .log файлов в папке, сортируем по времени создания
            logs = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith('.log')]
            logs.sort(key=os.path.getctime)

            while len(logs) >= 15:
                oldest_log = logs.pop(0)
                os.remove(oldest_log)

        log_dir = "Robot_logs"
        os.makedirs(log_dir, exist_ok=True)

        cleanup_old_logs(log_dir)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_filename = os.path.join(log_dir, f"Robot_log_{timestamp}.log")

        logging.setLoggerClass(FatalLogger)
        self.logger = logging.getLogger("Robot")
        self.logger.setLevel(logging.DEBUG)

        s_handler = logging.StreamHandler()
        s_handler.setLevel(logging.DEBUG)
        s_format = logging.Formatter('%(name)s - %(levelname)s - %(message)s')
        s_handler.setFormatter(s_format)
        self.logger.addHandler(s_handler)

        f_handler = logging.FileHandler(filename=log_filename, encoding="utf-8")
        f_handler.setLevel(logging.INFO)
        f_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        f_handler.setFormatter(f_format)
        self.logger.addHandler(f_handler)

        self.logger.info(f"Лог записывается в: {log_filename}")

    def init_cameras(self, cameras_config):
        transform=cameras_config["transform"]
        main=cameras_config["main"]
        controls=cameras_config["controls"]

        try:
            picam0 = Picamera2(camera_num=0)
            picam1 = Picamera2(camera_num=1)

            for cam in [picam0, picam1]:
                config = cam.create_preview_configuration(
                    transform=transform,
                    main=main,
                    controls=controls
                )
                cam.configure(config)
                cam.start()

            self.logger.info('Камеры запущены')
            return picam0, picam1
        except Exception as e:
            self.logger.critical(e)

    def get_frame(self, camera_num):
        try:
            return self.cameras[camera_num].capture_array()
        except Exception as e:
            self.logger.critical(e)

    def send_telemetry(self, telemetry, frame=None):
        self.telemetry = telemetry
        self.frame = frame

    def zmq_server(self, port):
        context = zmq.Context()
        socket_pub = context.socket(zmq.PUB)

        socket_pub.bind(f"tcp://*:{port}")
        self.logger.info(f"ZMQ Server запущен на порту {port}. Ожидание подписчиков...")

        try:
            while True:
                telemetry_raw = json.dumps(self.telemetry).encode('utf-8')
                message = [b'telemetry', telemetry_raw]

                if self.flag_cameras and self.frame is not None:
                    ret, jpg = cv2.imencode(
                        '.jpg',
                        self.frame,
                        [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality]
                    )
                    if ret:
                        message[0] += b'_video'
                        message.append(jpg.tobytes())
                        self.frame = None
                    else:
                        self.logger.warning("JPEG encode failed")

                socket_pub.send_multipart(message)

                time.sleep(0.01)

        except Exception as e:
            self.logger.error(f"Стрим остановлен: {e}")

        finally:
            socket_pub.close()
            context.term()
            self.logger.debug(f"Ожидание нового подключения...")


