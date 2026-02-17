import tkinter as tk
from tkinter import ttk
import math
import serial
import serial.tools.list_ports
import time

class VisualArmControl:
    def __init__(self, root):
        self.root = root
        self.root.title("InMoov Visual Interface")
        self.root.geometry("600x600")
        self.root.configure(bg="#121212")

        # --- إعدادات الاتصال ---
        self.ser = None
        self.port_var = tk.StringVar()
        self.setup_connection_ui()

        # --- إعدادات الرسم (Canvas) ---
        self.canvas = tk.Canvas(root, width=500, height=500, bg="#121212", highlightthickness=0)
        self.canvas.pack(pady=20)

        # --- مقاييس الرسم ---
        self.center_x = 250  # نقطة ارتكاز الكتف (X)
        self.center_y = 350  # نقطة ارتكاز الكتف (Y)
        self.arm_length = 200 # طول الذراع على الشاشة

        # الزوايا المبدئية
        self.current_angle = 90 

        # رسم المكونات الأولية
        self.draw_shoulder_joint()
        self.arm_line = self.canvas.create_line(0, 0, 0, 0, fill="#00ff41", width=8, capstyle=tk.ROUND)
        self.hand_grip = self.canvas.create_oval(0, 0, 0, 0, fill="#e74c3c", outline="white", width=2)
        
        # تحديث الرسم للوضع الابتدائي
        self.update_arm_visual(self.current_angle)

        # --- التفاعل مع الماوس ---
        # عند الضغط والسحب، ننفذ دالة الحساب
        self.canvas.bind("<B1-Motion>", self.drag_arm)
        self.canvas.bind("<Button-1>", self.drag_arm) # للنقر المباشر

        # تسمية توضيحية
        self.lbl_info = tk.Label(root, text="Click & Drag the Red Ball", font=("Arial", 12), bg="#121212", fg="#7f8c8d")
        self.lbl_info.pack()

    def setup_connection_ui(self):
        frame = tk.Frame(self.root, bg="#1e1e1e")
        frame.pack(fill=tk.X, p=5)
        
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if ports: self.port_var.set(ports[0])
        
        ttk.Combobox(frame, textvariable=self.port_var, values=ports).pack(side=tk.LEFT, padx=10)
        tk.Button(frame, text="CONNECT", command=self.connect, bg="#2980b9", fg="white").pack(side=tk.LEFT)

    def connect(self):
        try:
            if self.ser: self.ser.close()
            self.ser = serial.Serial(self.port_var.get(), 115200, timeout=0.1)
            time.sleep(2) # انتظار الـ ESP
            self.lbl_info.config(text="Connected! System Ready.", fg="#2ecc71")
        except Exception as e:
            self.lbl_info.config(text=f"Error: {e}", fg="red")

    def draw_shoulder_joint(self):
        # رسم دائرة ثابتة تمثل مفصل الكتف
        r = 20
        self.canvas.create_oval(self.center_x-r, self.center_y-r, 
                                self.center_x+r, self.center_y+r, 
                                fill="#333", outline="#555", width=3)

    def update_arm_visual(self, angle_deg):
        # تحويل الزاوية من درجات إلى راديان للحساب
        # في بايثون وتكينتر: 0 درجة عادة يمين، 90 فوق (لكن الـ Y مقلوب).
        # سنضبط المعادلة لتوافق السيرفو: 0 (يمين/أسفل) -> 180 (يسار/أعلى)
        
        # تصحيح الزاوية لتتناسب مع شاشة الكمبيوتر (عكس عقارب الساعة)
        angle_rad = math.radians(angle_deg)
        
        # حساب إحداثيات طرف الذراع (X, Y)
        # X = Center + Cos(angle) * Length
        # Y = Center - Sin(angle) * Length (الطرح لأن Y يبدأ من فوق في الشاشة)
        end_x = self.center_x + self.arm_length * math.cos(angle_rad)
        end_y = self.center_y - self.arm_length * math.sin(angle_rad)

        # تحديث الخط
        self.canvas.coords(self.arm_line, self.center_x, self.center_y, end_x, end_y)
        
        # تحديث كرة التحكم (المقبض)
        r = 15
        self.canvas.coords(self.hand_grip, end_x-r, end_y-r, end_x+r, end_y+r)

    def drag_arm(self, event):
        # 1. حساب الفرق بين الماوس والمركز
        dx = event.x - self.center_x
        dy = self.center_y - event.y # عكسنا الـ Y عشان