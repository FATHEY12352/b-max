import cv2
import imagezmq
import socket
import numpy as np
from picamera2 import Picamera2
import time

# Настройки
TCP_PORT = 9999
WIDTH, HEIGHT = 640, 480


def start_robot():
    # 1. Инициализация камер (явно указываем 0 и 1 для RPi 5) [1.1]
    try:
        picam0 = Picamera2(camera_num=0)
        picam1 = Picamera2(camera_num=1)

        for pc in [picam0, picam1]:
            config = pc.create_preview_configuration(main={"size": (WIDTH, HEIGHT)})
            pc.configure(config)
            pc.start()
        print("Камеры запущены успешно.")
    except Exception as e:
        print(f"Ошибка камер: {e}")
        return

    # 2. Ожидание хендшейка
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', TCP_PORT))
    server.listen(1)

    print(f"Робот в сети. Ожидание ПК на порту {TCP_PORT}...")

    try:
        while True:
            client_sock, addr = server.accept()
            pc_ip = addr[0]
            print(f"Подключен ПК: {pc_ip}. Запуск стрима...")

            # Создаем отправителя ZMQ на адрес подключившегося ПК [2.1]
            sender = imagezmq.ImageSender(connect_to=f'tcp://{pc_ip}:5555')

            try:
                while True:
                    # Захват кадров с обеих камер
                    frame0 = picam0.capture_array()
                    frame1 = picam1.capture_array()

                    # Склеиваем в одно изображение (1280x480)
                    combined = np.hstack((frame0, frame1))
                    # Picamera2 выдает RGB, конвертируем в BGR для OpenCV
                    combined_bgr = cv2.cvtColor(combined, cv2.COLOR_RGB2BGR)

                    # Отправляем кадр и ждем подтверждения от ПК
                    sender.send_image("robot_stream", combined_bgr)

                    # Небольшая задержка для стабильности (~30 FPS)
                    time.sleep(0.03)

                    # Проверяем, не разорвано ли TCP соединение
                    client_sock.setblocking(False)
                    try:
                        if client_sock.recv(1024) == b"": break
                    except BlockingIOError:
                        pass
            except Exception as stream_err:
                print(f"Стрим остановлен: {stream_err}")
            finally:
                client_sock.close()
                print("Ожидание нового подключения...")

    except KeyboardInterrupt:
        print("\nВыход...")
    finally:
        picam0.stop()
        picam1.stop()
        server.close()


if __name__ == "__main__":
    start_robot()
