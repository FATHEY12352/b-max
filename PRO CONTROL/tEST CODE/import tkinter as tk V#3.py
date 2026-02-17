import tkinter as tk
from tkinter import ttk
import serial
import serial.tools.list_ports
import time
import threading
import queue
import re


# =========================
# IDs 1..18 (تقدر تغير أسماء المفاصل هنا فقط)
# =========================
RIGHT_JOINTS = [
    (1,  "R-Omoplate"),
    (2,  "R-Shoulder"),
    (3,  "R-Bicep"),
    (4,  "R-Elbow"),
    (5,  "R-Wrist"),
    (6,  "R-Fingers Group"),
    (7,  "R-Thumb"),
    (8,  "R-Index"),
    (9,  "R-Middle"),
]

LEFT_JOINTS = [
    (10, "L-Omoplate"),
    (11, "L-Shoulder"),
    (12, "L-Bicep"),
    (13, "L-Elbow"),
    (14, "L-Wrist"),
    (15, "L-Fingers Group"),
    (16, "L-Thumb"),
    (17, "L-Index"),
    (18, "L-Middle"),
]

# PERF line from RP2040:
# PERF|loops:12345|active:3|heap:198432
PERF_REGEX = re.compile(r"PERF\|loops:(\d+)\|active:(\d+)\|heap:(\d+)")
ACK_REGEX = re.compile(r"ACK\|(\d+)\|(\d+)")


class InMoovGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("InMoov Control Station (RP2040 - 18 Servos)")
        self.root.geometry("1150x720")
        self.root.configure(bg="#1e1e1e")

        self.ser = None
        self.is_connected = False
        self.stop_reader = threading.Event()
        self.rx_queue = queue.Queue()

        # Debounce: منع flood من نفس القيمة
        self._last_sent = {}

        # ===== Header =====
        tk.Label(
            root, text="INMOOV 18-SERVO CONTROL (RP2040)",
            font=("Impact", 22),
            bg="#1e1e1e", fg="#00ff41"
        ).pack(pady=10)

        # ===== Connection row =====
        conn = tk.Frame(root, bg="#1e1e1e")
        conn.pack(pady=4)

        self.port_var = tk.StringVar()
        self.combo = ttk.Combobox(conn, textvariable=self.port_var, width=20, values=[])
        self.combo.pack(side=tk.LEFT, padx=5)

        tk.Button(
            conn, text="REFRESH", command=self.refresh_ports,
            bg="#444", fg="white", width=10, font=("Arial", 10, "bold")
        ).pack(side=tk.LEFT, padx=5)

        self.btn_connect = tk.Button(
            conn, text="CONNECT", command=self.toggle_connection,
            bg="#2ecc71", fg="white", width=12, font=("Arial", 10, "bold")
        )
        self.btn_connect.pack(side=tk.LEFT, padx=5)

        tk.Button(
            conn, text="CENTER ALL", command=self.center_all,
            bg="#2980b9", fg="white", width=12, font=("Arial", 10, "bold")
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            conn, text="STOP (90°)", command=self.stop_all,
            bg="#c0392b", fg="white", width=12, font=("Arial", 10, "bold")
        ).pack(side=tk.LEFT, padx=5)

        self.status_lbl = tk.Label(root, text="Disconnected", bg="#1e1e1e", fg="#7f8c8d")
        self.status_lbl.pack(pady=4)

        # ===== Telemetry =====
        tel = tk.Frame(root, bg="#111")
        tel.pack(fill=tk.X, padx=15, pady=8)

        tk.Label(tel, text="TELEMETRY", bg="#111", fg="#00ff41",
                 font=("Arial", 11, "bold")).pack(side=tk.LEFT, padx=10)

        self.lbl_loops = tk.Label(tel, text="Loops/s: -", bg="#111", fg="#ecf0f1", font=("Consolas", 11))
        self.lbl_loops.pack(side=tk.LEFT, padx=20)

        self.lbl_active = tk.Label(tel, text="Active: -", bg="#111", fg="#ecf0f1", font=("Consolas", 11))
        self.lbl_active.pack(side=tk.LEFT, padx=20)

        self.lbl_heap = tk.Label(tel, text="Heap: -", bg="#111", fg="#ecf0f1", font=("Consolas", 11))
        self.lbl_heap.pack(side=tk.LEFT, padx=20)

        # ===== Main area (Right/Left) =====
        main = tk.Frame(root, bg="#1e1e1e")
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.right_panel = tk.Frame(main, bg="#2c3e50", bd=2, relief=tk.GROOVE)
        self.right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.left_panel = tk.Frame(main, bg="#2c3e50", bd=2, relief=tk.GROOVE)
        self.left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        tk.Label(self.right_panel, text="RIGHT ARM (IDs 1..9)", bg="#2c3e50", fg="white",
                 font=("Arial", 12, "bold")).pack(pady=8)
        tk.Label(self.left_panel, text="LEFT ARM (IDs 10..18)", bg="#2c3e50", fg="white",
                 font=("Arial", 12, "bold")).pack(pady=8)

        self.sliders = {}  # servo_id -> Scale
        for sid, name in RIGHT_JOINTS:
            self.create_slider(self.right_panel, sid, name, "#3498db")

        for sid, name in LEFT_JOINTS:
            self.create_slider(self.left_panel, sid, name, "#e74c3c")

        # ===== Logs =====
        log_frame = tk.Frame(root, bg="#1e1e1e")
        log_frame.pack(fill=tk.BOTH, expand=False, padx=12, pady=8)

        tk.Label(log_frame, text="LOGS", bg="#1e1e1e", fg="#bdc3c7",
                 font=("Arial", 10, "bold")).pack(anchor="w")

        self.log_text = tk.Text(
            log_frame, height=9,
            bg="#000", fg="#00ff41", insertbackground="#00ff41",
            font=("Consolas", 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        # init
        self.refresh_ports()
        self.root.after(50, self.process_rx_queue)

    # -------------------------
    # UI slider
    # -------------------------
    def create_slider(self, parent, servo_id, label, color):
        row = tk.Frame(parent, bg="#2c3e50")
        row.pack(fill=tk.X, padx=12, pady=6)

        tk.Label(row, text=label, bg="#2c3e50", fg="white", width=16, anchor="w",
                 font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)

        val_lbl = tk.Label(row, text="90°", bg="#2c3e50", fg=color, width=5,
                           font=("Arial", 10, "bold"))
        val_lbl.pack(side=tk.LEFT, padx=5)

        s = tk.Scale(
            row, from_=0, to=180, orient=tk.HORIZONTAL, length=420,
            bg="#2c3e50", fg="white", highlightthickness=0, troughcolor="#111",
            command=lambda v, sid=servo_id, lbl=val_lbl: self.on_slider_change(sid, v, lbl)
        )
        s.set(90)
        s.pack(side=tk.LEFT, padx=5)

        self.sliders[servo_id] = s

    # -------------------------
    # Serial ports
    # -------------------------
    def refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.combo["values"] = ports
        if ports and not self.port_var.get():
            self.port_var.set(ports[0])
        self.log(f"[SYS] Ports: {ports}")

    def toggle_connection(self):
        if not self.is_connected:
            self.connect()
        else:
            self.disconnect()

    def connect(self):
        try:
            port = self.port_var.get().strip()
            if not port:
                self.status_lbl.config(text="No port selected", fg="red")
                return

            self.ser = serial.Serial(port, 115200, timeout=0.1)
            time.sleep(1.2)

            self.is_connected = True
            self.btn_connect.config(text="DISCONNECT", bg="#c0392b")
            self.status_lbl.config(text=f"Connected: {port}", fg="#2ecc71")
            self.log(f"[SYS] Connected to {port}")

            self.stop_reader.clear()
            threading.Thread(target=self.serial_reader, daemon=True).start()

        except Exception as e:
            self.status_lbl.config(text=f"Connect error: {e}", fg="red")
            self.log(f"[ERR] Connect: {e}")

    def disconnect(self):
        try:
            self.stop_reader.set()
            if self.ser:
                try:
                    self.ser.close()
                except:
                    pass
            self.ser = None
        finally:
            self.is_connected = False
            self.btn_connect.config(text="CONNECT", bg="#2ecc71")
            self.status_lbl.config(text="Disconnected", fg="#7f8c8d")
            self.log("[SYS] Disconnected")

    # -------------------------
    # Serial reader thread
    # -------------------------
    def serial_reader(self):
        while not self.stop_reader.is_set():
            try:
                if self.ser and self.ser.in_waiting:
                    line = self.ser.readline().decode(errors="ignore").strip()
                    if line:
                        self.rx_queue.put(line)
                else:
                    time.sleep(0.02)
            except Exception as e:
                self.rx_queue.put(f"[ERR] Serial read: {e}")
                time.sleep(0.2)

    def process_rx_queue(self):
        while not self.rx_queue.empty():
            line = self.rx_queue.get()

            m = PERF_REGEX.match(line)
            if m:
                loops, active, heap = m.group(1), m.group(2), m.group(3)
                self.lbl_loops.config(text=f"Loops/s: {loops}")
                self.lbl_active.config(text=f"Active: {active}")
                self.lbl_heap.config(text=f"Heap: {heap}")
                continue

            a = ACK_REGEX.match(line)
            if a:
                sid, ang = a.group(1), a.group(2)
                # اختياري: اكتب ACK في اللوج
                self.log(f"[ACK] Servo {sid} -> {ang}")
                continue

            # أي سطر آخر
            self.log(f"[RX] {line}")

        self.root.after(50, self.process_rx_queue)

    # -------------------------
    # Commands
    # -------------------------
    def on_slider_change(self, servo_id, angle_str, label_widget):
        angle = int(float(angle_str))
        label_widget.config(text=f"{angle}°")
        self.send_command(servo_id, angle)

    def send_command(self, servo_id, angle):
        if not (self.is_connected and self.ser):
            return

        # debounce: امنع إرسال نفس القيمة لنفس السيرفو
        if self._last_sent.get(servo_id) == angle:
            return
        self._last_sent[servo_id] = angle

        cmd = f"{servo_id} {angle}\n"
        try:
            self.ser.write(cmd.encode())
        except Exception as e:
            self.log(f"[ERR] Send: {e}")

    # -------------------------
    # Global buttons
    # -------------------------
    def center_all(self):
        # يودي الكل لـ 90
        if not (self.is_connected and self.ser):
            self.log("[SYS] Not connected")
            return
        self.log("[SYS] Center all (90)")
        for sid in range(1, 19):
            self.send_command(sid, 90)
        # update sliders visually
        for sid, s in self.sliders.items():
            s.set(90)

    def stop_all(self):
        # نفس center، بس زرار سريع
        self.center_all()

    # -------------------------
    # Logging
    # -------------------------
    def log(self, msg):
        ts = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{ts}] {msg}\n")
        self.log_text.see(tk.END)


if __name__ == "__main__":
    root = tk.Tk()
    app = InMoovGUI(root)
    root.mainloop()
