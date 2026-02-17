# --- ملف تسجيل وتشغيل الحركات (Motion Sequencer) ---
import time
import threading
import json
import os
from config import MOTORS

class Sequencer:
    def __init__(self, comms_manager, log_func):
        self.comms = comms_manager
        self.log = log_func
        self.frames = []        # قائمة لتخزين اللقطات (Frames)
        self.recording = False
        self.playing = False
        
    def start_rec(self):
        """ بدء وضع التسجيل (تصفير القائمة) """
        self.frames = []
        self.recording = True
        return "🔴 بدأ التسجيل..."

    def snap_frame(self, current_state_dict):
        """ التقاط الوضع الحالي للمواتير وتخزينه كـ Frame """
        if not self.recording: return "خطأ: لم يبدأ التسجيل"
        # نحفظ نسخة عميقة من القاموس (Deep Copy)
        frame = current_state_dict.copy()
        self.frames.append(frame)
        return f"📸 تم التقاط الإطار رقم {len(self.frames)}"

    def stop_rec(self):
        """ إيقاف التسجيل """
        self.recording = False
        return f"⏹ توقف التسجيل. الإطارات: {len(self.frames)}"

    def save_to_file(self, filename="motion_data.json"):
        """ حفظ التسلسل المسجل في ملف JSON """
        try:
            with open(filename, 'w') as f:
                json.dump(self.frames, f)
            self.log(f"تم حفظ الحركات في {filename}", "SYS")
        except Exception as e:
            self.log(f"خطأ في الحفظ: {e}", "ERROR")

    def load_from_file(self, filename="motion_data.json"):
        """ تحميل تسلسل من ملف """
        if not os.path.exists(filename): 
            self.log("ملف الحركات غير موجود!", "WARN")
            return
        try:
            with open(filename, 'r') as f:
                self.frames = json.load(f)
            self.log(f"تم تحميل {len(self.frames)} إطار من {filename}", "SYS")
        except Exception as e:
            self.log(f"خطأ في التحميل: {e}", "ERROR")

    def play(self, update_ui_callback=None):
        """ تشغيل الحركات المسجلة في ثريد منفصل """
        if not self.frames:
            self.log("لا توجد حركات مسجلة للتشغيل!", "WARN")
            return "No Data"
            
        self.is_playing = True
        self.log(f"▶ تشغيل التسلسل ({len(self.frames)} إطارات)...", "PLAY")
        
        def _run():
            # 1. العودة لوضع البداية (Home) أولاً
            self.log("العودة لوضع البداية...", "PLAY")
            for mid in range(20): # أو حسب عدد المواتير الفعلي
                self.comms.send_motor_cmd(mid, 90)
                if update_ui_callback: 
                    try: update_ui_callback(mid, 90)
                    except: pass
            time.sleep(1.5) # وقت للوصول للبداية

            # 2. تشغيل الفريمات
            for frame_idx, frame in enumerate(self.frames):
                if not self.is_playing: break
                
                self.log(f"تشغيل الإطار {frame_idx + 1}/{len(self.frames)}", "PLAY")
                
                # إرسال كل الزوايا في الفريم الحالي
                for mid_str, angle in frame.items():
                    mid = int(mid_str) # JSON يحول المفاتيح لنصوص، نعيدها لأرقام
                    self.comms.send_motor_cmd(mid, angle)
                    if update_ui_callback:
                         try: update_ui_callback(mid, angle)
                         except: pass
                
                # الانتظار بين الفريمات (سرعة الحركة)
                time.sleep(0.8)
            
            self.is_playing = False
            self.log("انتهى العرض.", "PLAY")

        threading.Thread(target=_run, daemon=True).start()
        return "جاري العرض..."