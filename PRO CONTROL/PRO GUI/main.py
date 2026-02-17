# --- الملف الرئيسي الشامل لنظام BAYMAX OS V3.0 (STABLE) ---
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import serial
import serial.tools.list_ports
import time
import threading
import datetime
import json
import os

# ==========================================
#               CONFIG SECTION
# ==========================================
COLORS = {
    "BG_MAIN": "#0b0d12", 
    "BG_PANEL": "#161b22", 
    "BG_CARD": "#21262d",
    "TEXT_MAIN": "#f0f6fc", 
    "TEXT_DIM": "#8b949e", 
    "ACCENT": "#58a6ff",
    "ACCENT_DIM": "#1f6feb", 
    "DANGER": "#da3633", 
    "SUCCESS": "#238636", 
    "WARNING": "#d29922", 
    "HEAT_COL": "#ff7b72"
}

BAUD_RATE = 115200
HANDSHAKE_CMD = "WHO_ARE_YOU"
RESP_MUSCLE = "I_AM_MUSCLE"
RESP_GUARDIAN = "I_AM_GUARDIAN"
TEMP_WARNING_LIMIT = 50.0

# خريطة المواتير (IDs 1-9 يمين | IDs 10-18 يسار)
MOTORS = {
    # Right Arm
    1: "R-Omoplate", 2: "R-Shoulder", 3: "R-Bicep", 4: "R-Elbow", 5: "R-Wrist",
    6: "R-Thumb", 7: "R-Index", 8: "R-Middle", 9: "R-Ring/Pinky",
    # Left Arm
    10: "L-Omoplate", 11: "L-Shoulder", 12: "L-Bicep", 13: "L-Elbow", 14: "L-Wrist",
    15: "L-Thumb", 16: "L-Index", 17: "L-Middle", 18: "L-Ring/Pinky"
}

# ==========================================
#           AI CORE
# ==========================================
class BaymaxAI:
    def __init__(self):
        self.state = "OFFLINE"
    
    def init_core(self):
        time.sleep(0.5)
        self.state = "LISTENING"
        return "Baymax AI Core: Online & Listening..."

# ==========================================
#          COMMUNICATION MANAGER
# ==========================================
class CommunicationManager:
    def __init__(self, log_func):
        self.ser_muscle = None
        self.ser_guardian = None
        self.log = log_func
        self.running = True
        self.sensor_callback = None
        self.perf_callback = None
        self._lock = threading.Lock()

    def get_available_ports(self):
        return [p.device for p in serial.tools.list_ports.comports()]

    def connect_port(self, port, target_type):
        try:
            self.log(f"Connecting to {port}...", "SYS")
            
            # إغلاق القديم بشكل صحيح (تم إصلاح السطور التي سببت الخطأ)
            if target_type == "MUSCLE" and self.ser_muscle: 
                try:
                    self.ser_muscle.close()
                except Exception:
                    pass
            if target_type == "GUARDIAN" and self.ser_guardian: 
                try:
                    self.ser_guardian.close()
                except Exception:
                    pass

            ser = serial.Serial(port, BAUD_RATE, timeout=1)
            time.sleep(2.0) # انتظار البوردة
            
            # محاولة المصافحة
            ser.reset_input_buffer()
            ser.write(f"{HANDSHAKE_CMD}\n".encode())
            time.sleep(0.2)
            
            response = ""
            if ser.in_waiting:
                response = ser.read_all().decode('utf-8', errors='ignore').strip()
            
            self.log(f"Response: '{response}'", "DEBUG")

            if target_type == "MUSCLE":
                self.ser_muscle = ser
                self.log(f"✅ MUSCLE LINKED: {port}", "SUCCESS")
                threading.Thread(target=self._muscle_listener, daemon=True).start()
                return True
            elif target_type == "GUARDIAN":
                self.ser_guardian = ser
                threading.Thread(target=self._guardian_listener, daemon=True).start()
                self.log(f"🛡️ GUARDIAN LINKED: {port}", "SUCCESS")
                return True
            return False

        except Exception as e:
            self.log(f"Connection Failed: {str(e)}", "ERROR")
            return False

    def _muscle_listener(self):
        while self.running and self.ser_muscle:
            try:
                if self.ser_muscle.in_waiting:
                    line = self.ser_muscle.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("RP_STATS:") and self.perf_callback:
                        self.perf_callback(line)
            except Exception:
                break

    def _guardian_listener(self):
        while self.running and self.ser_guardian:
            try:
                if self.ser_guardian.in_waiting:
                    line = self.ser_guardian.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("DATA:") and self.sensor_callback:
                        self.sensor_callback(line[5:])
            except Exception:
                break

    def send_motor_cmd(self, motor_id, angle):
        if self.ser_muscle and self.ser_muscle.is_open:
            with self._lock:
                try: 
                    # الصيغة المتوافقة مع الكود الجديد: ID,ANGLE
                    cmd = f"{motor_id},{angle}\n"
                    self.ser_muscle.write(cmd.encode())
                    self.ser_muscle.flush()
                except Exception:
                    pass

    def send_power_cmd(self, cmd_str):
        if self.ser_guardian and self.ser_guardian.is_open:
            with self._lock:
                try: 
                    self.ser_guardian.write((cmd_str + "\n").encode())
                    self.ser_guardian.flush()
                except Exception:
                    pass

# ==========================================
#           MOTION SEQUENCER
# ==========================================
class Sequencer:
    def __init__(self, comms_manager, log_func):
        self.comms = comms_manager
        self.log = log_func
        self.frames = []
        self.recording = False
        self.playing = False
        
    def start_rec(self):
        self.frames = []
        self.recording = True
        return "🔴 Recording Mode: Active."

    def snap_frame(self, current_motor_states):
        if not self.recording: return "ERROR: Start recording first!"
        self.frames.append(current_motor_states.copy())
        return f"📸 Frame {len(self.frames)} Captured."

    def stop_rec(self):
        self.recording = False
        return f"⏹ Recording Stopped. Frames: {len(self.frames)}"

    def save_json(self, filename="baymax_motion.json"):
        if not self.frames: return "Nothing to save."
        try:
            with open(filename, 'w') as f:
                json.dump(self.frames, f)
            return f"✅ Saved to {filename}"
        except Exception as e: return f"❌ Save Failed: {e}"

    def play(self, ui_callback):
        if not self.frames: return "No data."
        if self.playing: return "Busy."
        
        self.playing = True
        def _run():
            self.log("Starting Playback...", "PLAY")
            # Home Position (90)
            for mid in MOTORS.keys():
                self.comms.send_motor_cmd(mid, 90)
                ui_callback(mid, 90)
            time.sleep(2.0)

            for frame in self.frames:
                if not self.playing: break
                for mid_str, angle in frame.items():
                    mid = int(mid_str)
                    self.comms.send_motor_cmd(mid, angle)
                    ui_callback(mid, angle)
                time.sleep(3.0) # تأخير للحركات البطيئة
            
            self.playing = False
            self.log("Playback Finished.", "PLAY")
            
        threading.Thread(target=_run, daemon=True).start()
        return "▶ Playing..."

# ==========================================
#           MAIN DASHBOARD (GUI)
# ==========================================
class BaymaxDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("BAYMAX OS V3.0 | FINAL CONTROL")
        self.root.geometry("1300x850")
        self.root.configure(bg=COLORS["BG_MAIN"])
        
        self.motor_states = {i: 90 for i in range(1, 19)} 
        self.sliders = {}   
        self.temp_bars = {} 
        self.current_arm = "RIGHT"
        self.log_text = None
        
        self.comms = CommunicationManager(self.log_msg)
        self.comms.sensor_callback = self.process_sensor_data
        self.comms.perf_callback = self.process_perf_data
        
        self.seq = Sequencer(self.comms, self.log_msg)
        self.ai = BaymaxAI()

        self.setup_styles()
        self.setup_ui()
        
        self.log_msg("System Ready. Please Connect Ports.", "SYS")
        self.refresh_ports()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("TFrame", background=COLORS["BG_PANEL"])
        style.configure("TLabel", background=COLORS["BG_PANEL"], foreground=COLORS["TEXT_MAIN"])
        style.configure("TButton", background=COLORS["ACCENT_DIM"], foreground="white", font=("Arial", 10, "bold"))
        style.map("TButton", background=[("active", COLORS["ACCENT"])])
        style.configure("Horizontal.TScale", background=COLORS["BG_PANEL"], troughcolor="#333", sliderlength=15, borderwidth=0)
        style.configure("Vertical.TScale", background=COLORS["BG_CARD"], troughcolor="#111", sliderlength=15, borderwidth=0)
        style.configure("Card.TFrame", background=COLORS["BG_CARD"], relief="flat")

    def setup_ui(self):
        # 1. Header
        header = tk.Frame(self.root, bg=COLORS["BG_PANEL"], pady=10)
        header.pack(fill=tk.X)

        tk.Label(header, text="●—●", font=("Arial", 28, "bold"), fg="white", bg=COLORS["BG_PANEL"]).pack(side=tk.LEFT, padx=20)
        tk.Label(header, text="BAYMAX", font=("Impact", 22), fg=COLORS["ACCENT"], bg=COLORS["BG_PANEL"]).pack(side=tk.LEFT)

        # Conn Panel
        conn_box = tk.Frame(header, bg=COLORS["BG_PANEL"])
        conn_box.pack(side=tk.RIGHT, padx=20)

        # Muscle
        tk.Label(conn_box, text="MUSCLE (RP2040):", fg="white", bg=COLORS["BG_PANEL"]).pack(side=tk.LEFT)
        self.cb_muscle = ttk.Combobox(conn_box, width=10, state="readonly")
        self.cb_muscle.pack(side=tk.LEFT, padx=5)
        tk.Button(conn_box, text="LINK", bg=COLORS["ACCENT_DIM"], fg="white", width=6, command=self.conn_muscle_threaded).pack(side=tk.LEFT, padx=2)
        self.lbl_stat_m = tk.Label(conn_box, text="●", fg="gray", bg=COLORS["BG_PANEL"], font=("Arial", 14))
        self.lbl_stat_m.pack(side=tk.LEFT, padx=10)

        # Guardian
        tk.Label(conn_box, text="GUARDIAN (ESP32):", fg="white", bg=COLORS["BG_PANEL"]).pack(side=tk.LEFT)
        self.cb_guardian = ttk.Combobox(conn_box, width=10, state="readonly")
        self.cb_guardian.pack(side=tk.LEFT, padx=5)
        tk.Button(conn_box, text="LINK", bg=COLORS["ACCENT_DIM"], fg="white", width=6, command=self.conn_guardian_threaded).pack(side=tk.LEFT, padx=2)
        self.lbl_stat_g = tk.Label(conn_box, text="●", fg="gray", bg=COLORS["BG_PANEL"], font=("Arial", 14))
        self.lbl_stat_g.pack(side=tk.LEFT, padx=5)
        
        # Fixed definition to avoid undefined variable
        tk.Button(header, text="🔄 REFRESH", bg="#333", fg="white", command=self.refresh_ports).pack(side=tk.RIGHT, padx=20)

        # 2. Body
        body = tk.Frame(self.root, bg=COLORS["BG_MAIN"])
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left: Arm Sliders
        left_p = tk.Frame(body, bg=COLORS["BG_PANEL"], width=450)
        left_p.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        sw_f = tk.Frame(left_p, bg=COLORS["BG_PANEL"], pady=10)
        sw_f.pack(fill=tk.X)
        self.btn_r = tk.Button(sw_f, text="RIGHT ARM (IDs 1-9)", bg=COLORS["ACCENT"], command=lambda: self.set_active_arm("RIGHT"))
        self.btn_r.pack(side=tk.LEFT, expand=True, padx=5, fill=tk.X)
        self.btn_l = tk.Button(sw_f, text="LEFT ARM (IDs 10-18)", bg="#444", fg="white", command=lambda: self.set_active_arm("LEFT"))
        self.btn_l.pack(side=tk.LEFT, expand=True, padx=5, fill=tk.X)
        
        self.motor_container = tk.Frame(left_p, bg=COLORS["BG_PANEL"])
        self.motor_container.pack(fill=tk.BOTH, expand=True)

        # Middle: Fingers & Actions
        mid_p = tk.Frame(body, bg=COLORS["BG_MAIN"], width=400)
        mid_p.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        hand_card = tk.LabelFrame(mid_p, text=" FINGERS CONTROL ", bg=COLORS["BG_CARD"], fg=COLORS["ACCENT"])
        hand_card.pack(fill=tk.X, pady=5)
        self.finger_container = tk.Frame(hand_card, bg=COLORS["BG_CARD"])
        self.finger_container.pack(pady=10)

        seq_card = tk.LabelFrame(mid_p, text=" STUDIO ", bg=COLORS["BG_PANEL"], fg="white")
        seq_card.pack(fill=tk.BOTH, expand=True, pady=10)
        tk.Button(seq_card, text="● START REC", bg="#333", fg="red", command=lambda: self.log_msg(self.seq.start_rec(), "REC")).pack(fill=tk.X, padx=20, pady=5)
        tk.Button(seq_card, text="[+] SNAP", command=self.snap_and_log).pack(fill=tk.X, padx=20, pady=5)
        tk.Button(seq_card, text="💾 SAVE", command=lambda: self.log_msg(self.seq.save_json(), "SYS")).pack(fill=tk.X, padx=20, pady=5)
        tk.Button(seq_card, text="▶ PLAY", bg=COLORS["SUCCESS"], fg="white", command=self.play_and_log).pack(fill=tk.X, padx=20, pady=10)

        # Right: Sensors
        right_p = tk.Frame(body, bg=COLORS["BG_PANEL"], width=300)
        right_p.pack(side=tk.LEFT, fill=tk.Y, padx=5)
        tk.Label(right_p, text="TELEMETRY", bg=COLORS["BG_PANEL"], fg=COLORS["ACCENT"]).pack(pady=5)
        self.create_gauge(right_p, "Battery", "bat", "V")
        self.create_gauge(right_p, "RP2040 Load", "rp_load", "LPS", 500000)
        self.create_gauge(right_p, "RP2040 RAM", "rp_mem", "KB", 260000)
        
        ai_f = tk.Frame(right_p, bg=COLORS["BG_CARD"], pady=10)
        ai_f.pack(fill=tk.X, padx=10, pady=20)
        self.lbl_ai = tk.Label(ai_f, text="AI OFFLINE", bg=COLORS["BG_CARD"], fg="#555", font=("Arial", 10, "bold"))
        self.lbl_ai.pack()
        tk.Button(ai_f, text="ACTIVATE AI", command=self.act_ai).pack(pady=5)

        # 3. Log
        self.log_text = scrolledtext.ScrolledText(self.root, height=10, bg="black", fg="#00ff00", font=("Consolas", 9))
        self.log_text.pack(side=tk.BOTTOM, fill=tk.X)

        self.render_sliders("RIGHT")

    # --- Helpers ---
    def create_gauge(self, parent, label, key, unit, max_val=100):
        f = tk.Frame(parent, bg=COLORS["BG_PANEL"], pady=5); f.pack(fill=tk.X, padx=15)
        tk.Label(f, text=label, bg=COLORS["BG_PANEL"], fg="white", font=("Arial", 8)).pack(anchor="w")
        pb = ttk.Progressbar(f, length=100, mode='determinate', maximum=max_val)
        pb.pack(fill=tk.X)
        lbl = tk.Label(f, text=f"-- {unit}", bg=COLORS["BG_PANEL"], fg=COLORS["TEXT_DIM"], font=("Arial", 8)); lbl.pack(anchor="e")
        self.temp_bars[key] = (pb, lbl, unit, max_val)

    def render_sliders(self, side):
        for w in self.motor_container.winfo_children(): w.destroy()
        self.sliders.clear() 
        start = 1 if side == "RIGHT" else 10 
        tk.Label(self.motor_container, text=f"{side} ARM JOINTS", bg=COLORS["BG_PANEL"], fg=COLORS["TEXT_DIM"], font=("Arial", 9, "bold")).pack(pady=10)
        for i in range(5):
            mid = start + i
            if mid in MOTORS: self.create_slider(self.motor_container, MOTORS[mid], mid)
        self.render_fingers(side)

    def render_fingers(self, side):
        for w in self.finger_container.winfo_children(): w.destroy()
        start = 6 if side == "RIGHT" else 15
        for i in range(4):
            mid = start + i
            if mid in MOTORS:
                f = tk.Frame(self.finger_container, bg=COLORS["BG_CARD"], padx=5); f.pack(side=tk.LEFT)
                tk.Label(f, text=MOTORS[mid].split("-")[1], bg=COLORS["BG_CARD"], fg="#888", font=("Arial", 7)).pack()
                s = tk.Scale(f, from_=180, to=0, orient=tk.VERTICAL, length=120, bg=COLORS["BG_CARD"], fg="white", highlightthickness=0, command=lambda v, m=mid: self.on_slide(v, m))
                s.set(self.motor_states[mid]); s.pack()
                self.sliders[mid] = s

    def create_slider(self, parent, label, mid):
        f = tk.Frame(parent, bg=COLORS["BG_PANEL"], pady=3)
        f.pack(fill=tk.X, padx=15)
        tk.Label(f, text=f"ID {mid}: {label}", width=15, anchor="w", bg=COLORS["BG_PANEL"], fg="white").pack(side=tk.LEFT)
        s = tk.Scale(f, from_=0, to=180, orient=tk.HORIZONTAL, bg=COLORS["BG_PANEL"], fg=COLORS["ACCENT"], highlightthickness=0, command=lambda v, m=mid: self.on_slide(v, m))
        s.set(self.motor_states[mid]); s.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.sliders[mid] = s

    def refresh_ports(self):
        ports = self.comms.get_available_ports()
        self.cb_muscle['values'] = ports
        self.cb_guardian['values'] = ports
        self.log_msg(f"Available Ports: {ports}", "SYS")

    def conn_muscle_threaded(self):
        p = self.cb_muscle.get()
        if not p: return
        self.lbl_stat_m.config(text="●", fg="orange")
        def _task():
            res = self.comms.connect_port(p, "MUSCLE")
            color = COLORS["SUCCESS"] if res else COLORS["DANGER"]
            self.root.after(0, lambda: self.lbl_stat_m.config(fg=color))
        threading.Thread(target=_task, daemon=True).start()

    def conn_guardian_threaded(self):
        p = self.cb_guardian.get()
        if not p: return
        self.lbl_stat_g.config(text="●", fg="orange")
        def _task():
            res = self.comms.connect_port(p, "GUARDIAN")
            color = COLORS["SUCCESS"] if res else COLORS["DANGER"]
            self.root.after(0, lambda: self.lbl_stat_g.config(fg=color))
        threading.Thread(target=_task, daemon=True).start()

    def on_slide(self, val, mid):
        angle = int(float(val))
        if mid in self.motor_states:
            self.motor_states[mid] = angle
            self.comms.send_motor_cmd(mid, angle)

    def process_sensor_data(self, data_json):
        try:
            d = json.loads(data_json)
            self.root.after(0, lambda: self._update_gauges(d))
        except Exception:
            pass

    def process_perf_data(self, raw_str):
        try:
            val = raw_str.split(":")[1]
            lps, mem = val.split(",")
            self.root.after(0, lambda: self._update_perf_ui(int(lps), int(mem)))
        except Exception:
            pass

    def _update_gauges(self, d):
        if "bat" in d:
            v = d["bat"]
            self.temp_bars["bat"][0]['value'] = (v/14.0)*100
            self.temp_bars["bat"][1].config(text=f"{v} V")

    def _update_perf_ui(self, lps, mem):
        if "rp_load" in self.temp_bars:
             self.temp_bars["rp_load"][0]['value'] = lps
             self.temp_bars["rp_load"][1].config(text=f"{lps} Hz")
        if "rp_mem" in self.temp_bars:
             self.temp_bars["rp_mem"][0]['value'] = mem
             self.temp_bars["rp_mem"][1].config(text=f"{mem//1024} KB")

    def set_active_arm(self, side):
        self.current_arm = side
        self.btn_r.config(bg=COLORS["ACCENT"] if side == "RIGHT" else "#444", fg="black" if side == "RIGHT" else "white")
        self.btn_l.config(bg=COLORS["ACCENT"] if side == "LEFT" else "#444", fg="black" if side == "LEFT" else "white")
        self.render_sliders(side)

    def snap_and_log(self):
        self.log_msg(self.seq.snap_frame(self.motor_states), "REC")

    def play_and_log(self):
        msg = self.seq.play(self._update_slider_ui_safe)
        self.log_msg(msg, "PLAY")

    def _update_slider_ui_safe(self, mid, angle):
        self.root.after(0, lambda: self._do_update_slider(mid, angle))

    def _do_update_slider(self, mid, angle):
        if mid in self.sliders:
            self.sliders[mid].set(angle)
            self.motor_states[mid] = angle

    def act_ai(self):
        self.log_msg(self.ai.init_core(), "AI")
        self.lbl_ai.config(text="LISTENING", fg=COLORS["SUCCESS"])

    def log_msg(self, msg, tag="INFO"):
        self.root.after(0, lambda: self._do_log(msg, tag))

    def _do_log(self, msg, tag):
        if self.log_text:
            ts = datetime.datetime.now().strftime("%H:%M:%S")
            self.log_text.insert(tk.END, f"[{ts}] [{tag}] {msg}\n")
            self.log_text.see(tk.END)
            if tag in ["ERROR", "ALARM"]:
                line_count = int(self.log_text.index('end-1c').split('.')[0])
                self.log_text.tag_add("err", f"{line_count}.0", f"{line_count}.end")
                self.log_text.tag_config("err", foreground=COLORS["DANGER"])

if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style()
    style.theme_use('clam')
    app = BaymaxDashboard(root)
    root.mainloop()