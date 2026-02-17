// --- RP2040 Native PWM Control (No Servo Library) ---
// هذا الكود يستخدم analogWrite للتحكم المباشر
// للتغلب على مشاكل توافق مكتبة Servo مع بعض البنات

#define NUM_SERVOS 20
#define BAUD_RATE 115200

// مصفوفة البنات (Hardware Map)
// اليمين (0-9) على الزوجي | اليسار (10-19) على الفردي
const int servoPins[NUM_SERVOS] = {
  // Right Arm: ID 0 to 9
  0, 2, 4, 6, 8, 10, 12, 14, 16, 18,
  // Left Arm: ID 10 to 19
  1, 3, 5, 7, 9, 11, 13, 15, 17, 19
};

int currentPos[NUM_SERVOS]; // الزاوية الحالية (0-180)
int targetPos[NUM_SERVOS];  // الزاوية المطلوبة

unsigned long lastMoveTime = 0;
const int MOVE_INTERVAL = 15; // سرعة الحركة

void setup() {
  Serial.begin(BAUD_RATE);
  
  // ضبط دقة الـ PWM لـ 12-bit (0-4095) لزيادة النعومة
  analogWriteResolution(12);
  // ضبط تردد الـ PWM لـ 50Hz (التردد القياسي للسيرفو)
  analogWriteFreq(50); 

  for(int i=0; i<NUM_SERVOS; i++) {
    pinMode(servoPins[i], OUTPUT);
    currentPos[i] = 90;
    targetPos[i] = 90;
    
    // تحريك للبداية
    writeServo(servoPins[i], 90);
  }
}

void loop() {
  // 1. قراءة الأوامر (CSV Format: ID,ANGLE)
  while(Serial.available() > 0) {
    String str = Serial.readStringUntil('\n');
    str.trim();
    
    // Handshake
    if(str == "WHO_ARE_YOU") {
      Serial.println("I_AM_MUSCLE");
      continue;
    }
    
    // Command Parsing "ID,ANGLE"
    int commaIndex = str.indexOf(',');
    if(commaIndex > 0) {
      int id = str.substring(0, commaIndex).toInt();
      int angle = str.substring(commaIndex + 1).toInt();
      
      if(id >= 0 && id < NUM_SERVOS) {
        targetPos[id] = constrain(angle, 0, 180);
      }
    }
  }

  // 2. الحركة الناعمة
  if (millis() - lastMoveTime >= MOVE_INTERVAL) {
    for(int i=0; i<NUM_SERVOS; i++) {
      if(currentPos[i] != targetPos[i]) {
        if(currentPos[i] < targetPos[i]) currentPos[i]++;
        else currentPos[i]--;
        
        writeServo(servoPins[i], currentPos[i]);
      }
    }
    lastMoveTime = millis();
  }
}

// دالة خاصة لتحويل الزاوية إلى نبضة PWM يدوية
void writeServo(int pin, int angle) {
  // تحويل الزاوية (0-180) إلى ميكروثانية (500-2500)
  int pulseWidth = map(angle, 0, 180, 500, 2500);
  
  // تحويل الميكروثانية إلى قيمة PWM (0-4095)
  // التردد 50Hz يعني الدورة الكاملة 20000 ميكروثانية
  // المعادلة: (Pulse / 20000) * 4095
  int pwmValue = (pulseWidth * 4095) / 20000;
  
  analogWrite(pin, pwmValue);
}