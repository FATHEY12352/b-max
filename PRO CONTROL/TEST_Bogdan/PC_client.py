import tkinter as tk
from PIL import Image, ImageTk
import imagezmq
import socket
import threading
import cv2


class RobotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Humanoid Robot Vision")

        # Область для видео
        self.video_label = tk.Label(root)
        self.video_label.pack(pady=10)

        self.status = tk.Label(root, text="Статус: Отключено", fg="red")
        self.status.pack()

        self.btn = tk.Button(root, text="Подключиться к роботу", command=self.connect)
        self.btn.pack(pady=10)

        self.image_hub = None
        self.running = False

    def connect(self):
        if not self.running:
            self.running = True
            threading.Thread(target=self.video_loop, daemon=True).start()

    def video_loop(self):
        robot_host = "raspberry"  # Имя вашего робота
        try:
            # 1. Хендшейк (сообщаем роботу свой IP)
            self.tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_sock.connect((robot_host, 9999))

            # 2. Создаем хаб для приема видео [2.3]
            self.image_hub = imagezmq.ImageHub()
            self.status.config(text=f"Статус: Подключено к {robot_host}", fg="green")

            while self.running:
                # Получаем кадр и СРАЗУ отправляем ответ роботу (Reply)
                name, image = self.image_hub.recv_image()
                self.image_hub.send_reply(b'OK')

                # Подготовка кадра для Tkinter
                img_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                # Уменьшаем для красоты в окне
                img_resized = cv2.resize(img_rgb, (960, 360))

                img_pil = Image.fromarray(img_resized)
                img_tk = ImageTk.PhotoImage(image=img_pil)

                # Обновляем интерфейс
                self.video_label.config(image=img_tk)
                self.video_label.image = img_tk
        except Exception as e:
            self.status.config(text=f"Ошибка: {e}", fg="red")
            self.running = False


if __name__ == "__main__":
    root = tk.Tk()
    app = RobotGUI(root)
    root.mainloop()
