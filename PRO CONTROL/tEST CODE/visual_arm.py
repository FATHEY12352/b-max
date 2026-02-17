import tkinter as tk
from tkinter import ttk
import serial
import serial.tools.list_ports
import time
import threading

class InMoovGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("InMoov Python Control Station")
        self.root.geometry("500x450")
        self.root.configure(bg="#1e1e1e") # Dark Mode background

        self.ser = None
        self.is_connected = False

        # --- العنوان ---
        tk.Label(root, text="INMOOV SHOULDER CONTROL", font=("Impact", 20), 
                 bg="#1e1e1e", fg="#00ff41").pack(pady=15)

        # --- قسم الاتصال ---
        conn_frame = tk.Frame(root, bg="#1e1e1e")
        conn_frame.pack(pady=10)

        # البحث عن البورتات المتاحة
        ports = [comport.device for comport in serial.tools.list_ports.comports()]
        self.port_var = tk.StringVar()
        if ports: self.port_var.set(ports[0])

        self.combo = ttk.Combobox(conn_frame, textvariable=self.port_var, values=ports, width=15)
        self.combo.pack(side=tk.LEFT, padx=5)

        self.btn_connect = tk.Button(conn_frame, text="CONNECT", command=self.toggle_connection, 
                                     bg="#333", fg="white", font=("Arial", 10, "bold"), width=15)
        self.btn_connect.pack(side=tk.LEFT, padx=5)

        # --- قسم التحكم بالمواتير ---
        self.create_slider_group(1, "Right Shoulder (Pin 23)", "#3498db")
        self.create_slider_group(2, "Left Shoulder (Pin 22)", "#e74c3c")

        # --- حالة النظام ---
        self.status_lbl = tk.Label(root, text="System Disconnected", bg="#1e1e1e", fg="#7f8c8d")
        self.status_lbl.pack(side=tk.BOTTOM, pady=10)

    def create_slider_group(self, motor_id, name, color):
        frame = tk.Frame(self.root, bg="#2c3e50", bd=2, relief=tk.GROOVE)
        frame.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(frame, text=name, bg="#2c3e50", fg="white", font=("Arial", 12, "bold")).pack(pady=5)
        
        # مؤشر القيمة الرقمية
        val_lbl = tk.Label(frame, text="90°", bg="#2c3e50", fg=color, font=("Arial", 14, "bold"))
        val_lbl.pack()

        # السلايدر
        slider = tk.Scale(frame, from_=0, to=180, orient=tk.HORIZONTAL, length=350,
                          bg="#2c3e50", fg="white", highlightthickness=0,
                          command=lambda v, mid=motor_id, lbl=val_lbl: self.send_command(mid, v, lbl))
        slider.set(90)
        slider.pack(pady=10)

    def toggle_connection(self):
        if not self.is_connected:
            try:
                port = self.port_var.get()
                self.ser = serial.Serial(port, 115200, timeout=1)
                time.sleep(2) # انتظار إعادة تشغيل الـ ESP
                self.is_connected = True
                self.btn_connect.config(text="DISCONNECT", bg="#c0392b")
                self.status_lbl.config(text=f"Connected to {port} | Ready", fg="#2ecc71")
            except Exception as e:
                self.status_lbl.config(text=f"Error: {e}", fg="red")
        else:
            if self.ser: self.ser.close()
            self.is_connected = False
            self.btn_connect.config(text="CONNECT", bg="#333")
            self.status_lbl.config(text="Disconnected", fg="#7f8c8d")

    def send_command(self, motor_id, angle, label_widget):
        # تحديث النص على الشاشة
        label_widget.config(text=f"{angle}°")
        
        if self.is_connected and self.ser:
            # إرسال الأمر للـ ESP32
            # الصيغة: "ID Angle"
            cmd = f"{motor_id} {angle}\n"
            try:
                self.ser.write(cmd.encode())
            except:
                self.status_lbl.config(text="Data Send Error", fg="red")

if __name__ == "__main__":
    root = tk.Tk()
    app = InMoovGUI(root)
    root.mainloop()