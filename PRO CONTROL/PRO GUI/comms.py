# --- ملف إدارة الاتصالات (Communication Manager) ---
import serial
import serial.tools.list_ports
import time
import threading
from config import BAUD_RATE, HANDSHAKE_CMD, RESP_MUSCLE, RESP_GUARDIAN

class CommunicationManager:
    def __init__(self, log_func):
        self.ser_muscle = None      # كائن الاتصال مع الـ RP2040 (العضلات)
        self.ser_guardian = None    # كائن الاتصال مع الـ ESP32 (الحارس)
        self.log = log_func         # دالة لتسجيل الأحداث في الواجهة
        self.running = True         # حالة عمل الثريد
        self.sensor_callback = None # دالة لتحديث قراءات السنسورات في الواجهة

    def get_ports(self):
        """ إرجاع قائمة بالمنافذ (COM Ports) المتاحة حالياً """
        return [p.device for p in serial.tools.list_ports.comports()]

    def auto_scan_ports(self):
        """
        تقوم هذه الدالة بفحص جميع المنافذ المتصلة، وترسل رسالة مصافحة
        للمنافذ المفتوحة لتحديد نوع البوردة (موتور أو حماية).
        """
        found_muscle = False
        found_guardian = False
        
        ports = serial.tools.list_ports.comports()
        self.log(f"جاري فحص {len(ports)} منافذ...", "SYS")
        
        for port in ports:
            try:
                # محاولة فتح الاتصال مؤقتاً للفحص
                temp_ser = serial.Serial(port.device, BAUD_RATE, timeout=2)
                time.sleep(2) # انتظار إعادة تشغيل البوردة بعد الاتصال (DTR Reset)
                
                # تفريغ أي بيانات قديمة
                temp_ser.reset_input_buffer()
                
                # إرسال رسالة "من أنت؟"
                temp_ser.write((HANDSHAKE_CMD + "\n").encode())
                
                # قراءة الرد
                response = temp_ser.readline().decode().strip()
                self.log(f"المنفذ {port.device} رد: {response}", "DEBUG")

                if RESP_MUSCLE in response:
                    self.ser_muscle = temp_ser
                    found_muscle = True
                    self.log(f"✅ تم التعرف على وحدة العضلات (RP2040) على {port.device}", "SUCCESS")
                    # لا نغلق الاتصال، نحتفظ به للكائن ser_muscle
                
                elif RESP_GUARDIAN in response:
                    self.ser_guardian = temp_ser
                    found_guardian = True
                    self.log(f"🛡️ تم التعرف على وحدة الحماية (ESP32) على {port.device}", "SUCCESS")
                    # تشغيل ثريد منفصل للاستماع لبيانات السنسورات القادمة من ESP32
                    threading.Thread(target=self._guardian_listener, daemon=True).start()
                
                else:
                    # إذا لم يكن الرد معروفاً، نغلق الاتصال
                    temp_ser.close()
            except Exception as e:
                self.log(f"خطأ في فحص المنفذ {port.device}: {e}", "WARN")
        
        return found_muscle, found_guardian

    def _guardian_listener(self):
        """ دالة تعمل في الخلفية لاستقبال بيانات الحرارة والفولت من الـ ESP32 """
        while self.running and self.ser_guardian:
            try:
                if self.ser_guardian.in_waiting:
                    line = self.ser_guardian.readline().decode().strip()
                    # نتوقع البيانات بصيغة JSON-like: DATA:{"V":12.5,"T":[...]}
                    if line.startswith("DATA:") and self.sensor_callback:
                        # نرسل البيانات (بدون البادئة DATA:) للمعالجة
                        self.sensor_callback(line[5:])
            except:
                pass

    def send_motor_cmd(self, motor_id, angle):
        """ إرسال أمر زاوية للـ RP2040 """
        if self.ser_muscle:
            cmd = f"M{motor_id} {angle}\n"
            try:
                self.ser_muscle.write(cmd.encode())
            except: pass

    def send_power_cmd(self, cmd_str):
        """ إرسال أمر طاقة للـ ESP32 """
        if self.ser_guardian:
            try:
                self.ser_guardian.write((cmd_str + "\n").encode())
            except: pass

    def close(self):
        """ إغلاق جميع الاتصالات """
        self.running = False
        if self.ser_muscle: self.ser_muscle.close()
        if self.ser_guardian: self.ser_guardian.close()