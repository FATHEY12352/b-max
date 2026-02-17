#include <Arduino.h>

// --- 1. تعريفات الهاردوير ---

// أ. تحكم الملتيبليكسر (Multiplexer Control)
// S0-S3 لاختيار القناة، SIG للقراءة
const int MUX_S0 = 1;
const int MUX_S1 = 2;
const int MUX_S2 = 42;
const int MUX_S3 = 41;
const int MUX_SIG = 4; // مدخل الأنالوج (GPIO 4)

// ب. موسفيتات الطاقة (Power Zones)
// P-Channel Logic: (LOW = ON, HIGH = OFF)
const int PWR_PINS[6] = {10, 11, 12, 13, 14, 21};

// ج. حساس البطارية (Voltage Divider)
const int BATTERY_PIN = 6; // GPIO 6
const float VOLT_FACTOR = 4.0; // معامل تقسيم الجهد

// --- 2. إعدادات الأمان ---
const float MAX_TEMP_LIMIT = 75.0; // درجة الحرارة القصوى

// متغيرات
unsigned long lastTelemetryTime = 0;
bool powerState[6] = {0, 0, 0, 0, 1, 0}; // نبدأ بتشغيل الـ RP2040 فقط (رقم 4)

void setup() {
  Serial.begin(115200);

  // إعداد الملتيبليكسر
  pinMode(MUX_S0, OUTPUT); pinMode(MUX_S1, OUTPUT);
  pinMode(MUX_S2, OUTPUT); pinMode(MUX_S3, OUTPUT);
  pinMode(MUX_SIG, INPUT);

  // إعداد الموسفيتات
  for (int i = 0; i < 6; i++) {
    pinMode(PWR_PINS[i], OUTPUT);
    // تفعيل الحالة الابتدائية
    digitalWrite(PWR_PINS[i], powerState[i] ? LOW : HIGH);
  }

  Serial.println("BAYMAX GUARDIAN ONLINE");
}

void loop() {
  // 1. استقبال الأوامر والمصافحة
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "WHO_ARE_YOU") {
      Serial.println("I_AM_GUARDIAN");
    }
    // أوامر الطاقة: PWR:<Zone>:<State>
    else if (cmd.startsWith("PWR:")) {
      processPowerCommand(cmd);
    }
  }

  // 2. دورة المراقبة وإرسال البيانات (كل 500 مللي ثانية)
  if (millis() - lastTelemetryTime > 500) {
    checkSensorsAndSend();
    lastTelemetryTime = millis();
  }
}

// دالة قراءة قناة واحدة من الملتيبليكسر
int readMuxChannel(int channel) {
  digitalWrite(MUX_S0, bitRead(channel, 0));
  digitalWrite(MUX_S1, bitRead(channel, 1));
  digitalWrite(MUX_S2, bitRead(channel, 2));
  digitalWrite(MUX_S3, bitRead(channel, 3));
  delayMicroseconds(50); // استقرار
  return analogRead(MUX_SIG);
}

void checkSensorsAndSend() {
  // أ. قراءة البطارية
  int rawBat = analogRead(BATTERY_PIN);
  float batVolt = (rawBat / 4095.0) * 3.3 * VOLT_FACTOR;

  // ب. قراءة حرارة المعالج
  float cpuTemp = temperatureRead();

  // ج. قراءة سنسورات الحرارة (16 سنسور) وإرسالها كـ JSON
  Serial.print("DATA:{");
  Serial.print("\"V\":"); Serial.print(batVolt, 1);
  Serial.print(",\"C\":"); Serial.print(cpuTemp, 0);
  Serial.print(",\"M\":"); Serial.print(ESP.getFreeHeap()); 
  Serial.print(",\"T\":[");

  bool overheat = false;
  int hotSensorIndex = -1;

  for (int i = 0; i < 16; i++) {
    int rawTemp = readMuxChannel(i);
    // تحويل تقريبي للحرارة (يحتاج معايرة NTC)
    float tempC = map(rawTemp, 0, 4095, 0, 100); 

    Serial.print(tempC, 0); 
    if (i < 15) Serial.print(",");

    // فحص الأمان
    if (tempC > MAX_TEMP_LIMIT) {
      overheat = true;
      hotSensorIndex = i;
    }
  }
  Serial.println("]}"); // نهاية الرسالة

  // د. التصرف في حالة الخطر
  if (overheat) {
    emergencyShutdown(hotSensorIndex);
  }
}

void emergencyShutdown(int sensorIdx) {
  // قطع الكهرباء عن كل المواتير (ما عدا الـ RP2040)
  for (int i = 0; i < 6; i++) {
    if (i != 4) { // 4 هو اندكس الـ RP2040 (Zone 5)
      digitalWrite(PWR_PINS[i], HIGH); // HIGH = OFF
      powerState[i] = 0;
    }
  }
  Serial.print("!!! ALERT: OVERHEAT SENSOR ");
  Serial.print(sensorIdx);
  Serial.println(" POWER CUT !!!");
}

void processPowerCommand(String cmd) {
    // PWR:0:1 -> تشغيل زون 0
    int firstColon = cmd.indexOf(':');
    int secondColon = cmd.lastIndexOf(':');
    
    if (firstColon > 0 && secondColon > firstColon) {
      int zone = cmd.substring(firstColon + 1, secondColon).toInt();
      int state = cmd.substring(secondColon + 1).toInt();
      
      if (zone >= 0 && zone < 6) {
        digitalWrite(PWR_PINS[zone], state == 1 ? LOW : HIGH);
        powerState[zone] = state;
        // إرسال تأكيد
        Serial.print("ACK:Z"); Serial.print(zone);
        Serial.print("="); Serial.println(state);
      }
    }
    else if (cmd.indexOf("KILL_ALL") > 0) {
        for(int i=0; i<6; i++) {
             digitalWrite(PWR_PINS[i], HIGH); 
             powerState[i] = 0;
        }
        Serial.println("ACK: KILLED");
    }
    else if (cmd.indexOf("ALL:1") > 0) {
        for(int i=0; i<6; i++) {
             digitalWrite(PWR_PINS[i], LOW); 
             powerState[i] = 1;
        }
        Serial.println("ACK: ALL ON");
    }
}