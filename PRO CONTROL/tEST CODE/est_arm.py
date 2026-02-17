import sys
import time

print("--- 1. Starting Script... ---")

# 1. اختبار مكتبة الواجهة (Tkinter)
try:
    import tkinter as tk
    from tkinter import ttk
    print("--- 2. Tkinter Library: OK ---")
except ImportError as e:
    print(f"!!! CRITICAL ERROR: Tkinter not found. {e}")
    input("Press Enter to exit...")
    sys.exit()

# 2. اختبار مكتبة السيريال (PySerial)
try:
    import serial
    import serial.tools.list_ports
    print("--- 3. Pyserial Library: OK ---")
except ImportError as e:
    print(f"!!! CRITICAL ERROR: 'pyserial' not installed.")
    print("Please run: pip install pyserial")
    input("Press Enter to exit...")
    sys.exit()

# 3. اختبار الرياضيات
try:
    import math
    print("--- 4. Math Library: OK ---")
except Exception as e:
    print(f"!!! Error in Math lib: {e}")

print("--- 5. Launching GUI... ---")

# --- بداية الكود الأصلي ---
class VisualArmControl:
    def __init__(self, root):
        self.root = root
        self.root.title("InMoov Test")
        self.root.geometry("400x400")
        
        tk.Label(root, text="System Works!", font=("Arial", 20)).pack(pady=50)
        tk.Label(root, text="If you see this, the code is fine.", fg="green").pack()
        
        # محاولة البحث عن بورتات
        ports = [p.device for p in serial.tools.list_ports.comports()]
        tk.Label(root, text=f"Found Ports: {ports}", fg="blue").pack(pady=20)

if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = VisualArmControl(root)
        print("--- GUI Loop Started ---")
        root.mainloop()
    except Exception as e:
        print(f"!!! CRITICAL GUI ERROR: {e}")
        input("Press Enter to exit...")