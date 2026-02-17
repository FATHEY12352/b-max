import tkinter as tk
from tkinter import ttk
import serial
import serial.tools.list_ports
import time
import threading

#FATHEY & BUGDN & DACH CO FUIDER IS ROBOGANG  #
class InMoovGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("InMoov Control Station - ESP32")
        self.root.geometry("900x600")
        self.root.configure(bg="#121212")  # Dark mode

        self.ser = None
        self.is_connected = False

        # --- GLOBAL STYLE ---
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook", background="#121212", borderwidth=0)
        style.configure("TNotebook.Tab", background="#333333", foreground="white",
                        padding=[10, 5])
        style.map("TNotebook.Tab", background=[("selected", "#00acc1")])

        # ===== HEADER =====
        header = tk.Frame(root, bg="#121212")
        header.pack(fill=tk.X, pady=10)

        tk.Label(
            header,
            text="INMOOV ESP32 CONTROL STATION",
            font=("Impact", 24),
            bg="#121212",
            fg="#00ff41"
        ).pack(side=tk.LEFT, padx=20)

        # Hand selector
        hand_frame = tk.Frame(header, bg="#121212")
        hand_frame.pack(side=tk.RIGHT, padx=20)

        tk.Label(hand_frame, text="Hand Mode:", bg="#121212", fg="#bdc3c7",
                 font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=5)

        self.hand_var = tk.StringVar(value="both")
        for text, val in [("Right", "right"), ("Left", "left"), ("Both", "both")]:
            tk.Radiobutton(
                hand_frame,
                text=text,
                variable=self.hand_var,
                value=val,
                bg="#121212",
                fg="#ecf0f1",
                selectcolor="#2c3e50",
                activebackground="#121212",
                activeforeground="#ecf0f1",
                font=("Arial", 9)
            ).pack(side=tk.LEFT, padx=2)

        # ===== CONNECTION BAR =====
        conn_frame = tk.Frame(root, bg="#1e1e1e")
        conn_frame.pack(fill=tk.X, pady=5, padx=10)

        # Ports
        ports = [comport.device for comport in serial.tools.list_ports.comports()]
        self.port_var = tk.StringVar()
        if ports:
            self.port_var.set(ports[0])

        tk.Label(conn_frame, text="Serial Port:", bg="#1e1e1e",
                 fg="#ecf0f1").pack(side=tk.LEFT, padx=5)

        self.combo = ttk.Combobox(
            conn_frame,
            textvariable=self.port_var,
            values=ports,
            width=15
        )
        self.combo.pack(side=tk.LEFT, padx=5)

        self.btn_connect = tk.Button(
            conn_frame,
            text="CONNECT",
            command=self.toggle_connection,
            bg="#27ae60",
            fg="white",
            font=("Arial", 10, "bold"),
            width=12
        )
        self.btn_connect.pack(side=tk.LEFT, padx=5)

        self.btn_all_test = tk.Button(
            conn_frame,
            text="ALL TEST",
            command=self.all_test,
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
            width=10
        )
        self.btn_all_test.pack(side=tk.LEFT, padx=5)

        self.btn_stop_all = tk.Button(
            conn_frame,
            text="STOP ALL",
            command=self.stop_all,
            bg="#c0392b",
            fg="white",
            font=("Arial", 10, "bold"),
            width=10
        )
        self.btn_stop_all.pack(side=tk.LEFT, padx=5)

        self.status_lbl = tk.Label(
            conn_frame,
            text="System Disconnected",
            bg="#1e1e1e",
            fg="#7f8c8d",
            font=("Arial", 9, "italic")
        )
        self.status_lbl.pack(side=tk.RIGHT, padx=10)

        # ===== NOTEBOOK (TABS) =====
        notebook = ttk.Notebook(root)
        notebook.pack(expand=True, fill="both", pady=10, padx=10)

        self.tab_shoulders = tk.Frame(notebook, bg="#121212")
        self.tab_elbows = tk.Frame(notebook, bg="#121212")
        self.tab_torso = tk.Frame(notebook, bg="#121212")
        self.tab_fingers = tk.Frame(notebook, bg="#121212")
        self.tab_extra = tk.Frame(notebook, bg="#121212")

        notebook.add(self.tab_shoulders, text="Shoulders")
        notebook.add(self.tab_elbows, text="Elbows")
        notebook.add(self.tab_torso, text="Torso")
        notebook.add(self.tab_fingers, text="Fingers")
        notebook.add(self.tab_extra, text="Extra & Sensors")

        # ===== SHOULDERS TAB (IDs 1,2) =====
        self.create_joint_slider(self.tab_shoulders, 1, "Right Shoulder (ID 1)", "#3498db")
        self.create_joint_slider(self.tab_shoulders, 2, "Left Shoulder (ID 2)", "#e74c3c")

        # ===== ELBOWS TAB (IDs 3,4) =====
        self.create_joint_slider(self.tab_elbows, 3, "Right Elbow (ID 3)", "#9b59b6")
        self.create_joint_slider(self.tab_elbows, 4, "Left Elbow (ID 4)", "#f1c40f")

        # ===== TORSO TAB (IDs 5,6) =====
        self.create_joint_slider(self.tab_torso, 5, "Right Torso Lift (ID 5)", "#1abc9c")
        self.create_joint_slider(self.tab_torso, 6, "Left Torso Lift (ID 6)", "#e67e22")

        # ===== FINGERS TAB (IDs 7,8) =====
        self.create_joint_slider(self.tab_fingers, 7, "Right Fingers Group (ID 7)", "#16a085")
        self.create_joint_slider(self.tab_fingers, 8, "Left Fingers Group (ID 8)", "#c0392b")

        # ===== EXTRA TAB (IDs 9,10) + LOG =====
        self.create_joint_slider(self.tab_extra, 9, "Right Wrist / Extra (ID 9)", "#2ecc71")
        self.create_joint_slider(self.tab_extra, 10, "Left Wrist / Extra (ID 10)", "#e84393")

        # Log area
        log_frame = tk.Frame(self.tab_extra, bg="#121212")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10, padx=10)

        tk.Label(log_frame, text="System Logs", bg="#121212",
                 fg="#ecf0f1", font=("Arial", 11, "bold")).pack(anchor="w")

        self.log_text = tk.Text(
            log_frame,
            bg="#1e1e1e",
            fg="#bdc3c7",
            height=8,
            font=("Consolas", 9)
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=5)

        self.log("GUI started. Ready to connect.")

    # ================== UI HELPERS ==================

    def create_joint_slider(self, parent, motor_id, name, color):
        frame = tk.Frame(parent, bg="#1e1e1e", bd=2, relief=tk.GROOVE)
        frame.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(
            frame,
            text=name,
            bg="#1e1e1e",
            fg="white",
            font=("Arial", 12, "bold")
        ).pack(pady=5)

        val_lbl = tk.Label(
            frame,
            text="90°",
            bg="#1e1e1e",
            fg=color,
            font=("Arial", 14, "bold")
        )
        val_lbl.pack()

        slider = tk.Scale(
            frame,
            from_=0,
            to=180,
            orient=tk.HORIZONTAL,
            length=550,
            bg="#1e1e1e",
            fg="white",
            troughcolor="#2c3e50",
            highlightthickness=0,
            command=lambda v, mid=motor_id, lbl=val_lbl: self.on_slider_change(mid, v, lbl)
        )
        slider.set(90)
        slider.pack(pady=10)

    def log(self, msg):
        self.log_text.insert(tk.END, f"{time.strftime('%H:%M:%S')} | {msg}\n")
        self.log_text.see(tk.END)

    # ================== CONNECTION ==================

    def toggle_connection(self):
        if not self.is_connected:
            try:
                port = self.port_var.get()
                self.ser = serial.Serial(port, 115200, timeout=1)
                time.sleep(2)  # انتظار boot ESP32
                self.is_connected = True
                self.btn_connect.config(text="DISCONNECT", bg="#c0392b")
                self.status_lbl.config(text=f"Connected to {port} | Ready", fg="#2ecc71")
                self.log(f"Connected to {port}")
            except Exception as e:
                self.status_lbl.config(text=f"Error: {e}", fg="red")
                self.log(f"Connection error: {e}")
        else:
            try:
                if self.ser:
                    self.ser.close()
            except:
                pass
            self.is_connected = False
            self.btn_connect.config(text="CONNECT", bg="#27ae60")
            self.status_lbl.config(text="Disconnected", fg="#7f8c8d")
            self.log("Disconnected from serial.")

    # ================== COMMAND SENDING ==================

    def on_slider_change(self, motor_id, angle_str, label_widget):
        angle = int(float(angle_str))
        label_widget.config(text=f"{angle}°")
        self.send_command(motor_id, angle)

    def send_command(self, motor_id, angle):
        if not (0 <= angle <= 180):
            return

        # hand mode logic (لو حابب تستخدم IDs مشتركة في المستقبل)
        cmd_ids = []
        if self.hand_var.get() == "right":
            # IDs الفردية = يمين (1,3,5,7,9)
            if motor_id % 2 == 1:
                cmd_ids.append(motor_id)
        elif self.hand_var.get() == "left":
            # IDs الزوجية = شمال (2,4,6,8,10)
            if motor_id % 2 == 0:
                cmd_ids.append(motor_id)
        else:  # both
            cmd_ids.append(motor_id)

        if self.is_connected and self.ser:
            for mid in cmd_ids:
                cmd = f"{mid} {angle}\n"
                try:
                    self.ser.write(cmd.encode())
                    self.log(f"TX: {cmd.strip()}")
                except Exception as e:
                    self.status_lbl.config(text="Data Send Error", fg="red")
                    self.log(f"Send error: {e}")

    # ================== GLOBAL ACTIONS ==================

    def all_test(self):
        if not (self.is_connected and self.ser):
            self.log("Cannot run ALL TEST: not connected.")
            return

        self.log("Running ALL TEST (0 → 90 → 180 → 90)...")
        threading.Thread(target=self._all_test_thread, daemon=True).start()

    def _all_test_thread(self):
        try:
            # 0°
            for i in range(1, 11):
                self.ser.write(f"{i} 0\n".encode())
                time.sleep(0.02)
            time.sleep(1.5)
            # 90°
            for i in range(1, 11):
                self.ser.write(f"{i} 90\n".encode())
                time.sleep(0.02)
            time.sleep(1.5)
            # 180°
            for i in range(1, 11):
                self.ser.write(f"{i} 180\n".encode())
                time.sleep(0.02)
            time.sleep(1.5)
            # back to 90°
            for i in range(1, 11):
                self.ser.write(f"{i} 90\n".encode())
                time.sleep(0.02)

            self.log("ALL TEST done.")
        except Exception as e:
            self.log(f"ALL TEST error: {e}")

    def stop_all(self):
        if not (self.is_connected and self.ser):
            self.log("Cannot STOP ALL: not connected.")
            return

        self.log("STOP ALL sent (all to 90°).")
        try:
            for i in range(1, 11):
                self.ser.write(f"{i} 90\n".encode())
                time.sleep(0.01)
        except Exception as e:
            self.log(f"STOP ALL error: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = InMoovGUI(root)
    root.mainloop()
