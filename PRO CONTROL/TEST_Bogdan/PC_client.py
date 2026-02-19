import tkinter as tk
from PIL import Image, ImageTk
import socket
import threading
import cv2
import zmq
import numpy as np
import time
import json


class RobotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Robot Control Center")

        # Виджет для видео
        self.video_label = tk.Label(root)
        self.video_label.pack()

        # Виджет для телеметрии
        self.telemetry_label = tk.Label(root, text="Телеметрия: ожидания...", font=("Arial", 12))
        self.telemetry_label.pack(pady=5)

        self.status = tk.Label(root, text="Статус: Отключено", fg="red")
        self.status.pack()

        self.btn = tk.Button(root, text="Подключиться", command=self.connect_trigger)
        self.btn.pack(pady=10)

        self.running = False

    def connect_trigger(self):
        if not self.running:
            self.running = True
            self.btn.config(state="disabled")
            threading.Thread(target=self.video_loop, daemon=True).start()

    def video_loop(self):
        # Укажи IP малинки или "localhost" если тестируешь на одном ПК
        robot_host = "raspberry"

        try:
            # 2. ZMQ SUB Setup
            context = zmq.Context()
            socket_sub = context.socket(zmq.SUB)
            # ВАЖНО: На ПК мы делаем BIND, так как робот делает CONNECT
            socket_sub.connect(f"tcp://{robot_host}.local:{5555}")
            socket_sub.setsockopt(zmq.SUBSCRIBE, b'')
            socket_sub.setsockopt(zmq.RCVHWM, 1)
            # Опция, чтобы отбрасывать старые кадры, если сеть тормозит
            socket_sub.setsockopt(zmq.CONFLATE, 1)

            self.status.config(text=f"Подключено к {robot_host}", fg="green")

            while self.running:
                # Используем recv_multipart, так как робот шлет список частей
                message = socket_sub.recv_multipart()

                header = message[0].decode('utf-8')
                telemetry_dict = json.loads(message[1].decode('utf-8'))

                # Формируем одну строку из всех ключей словаря телеметрии
                # Пример: "fps: 60 | temp: 45.4 | status: working"
                tele_line = " | ".join([f"{k}: {v}" for k, v in telemetry_dict.items()])

                # Обновляем текст (старый удаляется автоматически самой библиотекой Tkinter)
                self.telemetry_label.config(text=f"ТЕЛЕМЕТРИЯ: {tele_line}")

                # Проверяем, есть ли видео в этом сообщении
                if '_video' in header and len(message) > 2:
                    jpg_buffer = message[2]

                    if len(jpg_buffer) == 0:
                        continue

                    # Декодируем картинку
                    img_array = np.frombuffer(jpg_buffer, dtype='uint8')
                    image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

                    if image is None:
                        print("Ошибка: imdecode вернул None")
                        continue

                    # img_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

                    # if img_rgb is None:
                    #     continue


                    img_pil = Image.fromarray(image)
                    img_tk = ImageTk.PhotoImage(image=img_pil)

                    # Обновляем Label в главном потоке Tkinter
                    self.video_label.config(image=img_tk)
                    self.video_label.image = img_tk


        except Exception as e:
            print(f"Error: {e}")
            self.status.config(text=f"Ошибка: {e}", fg="red")
            self.running = False
            self.btn.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    app = RobotGUI(root)
    root.mainloop()
