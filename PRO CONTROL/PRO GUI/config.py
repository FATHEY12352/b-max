# --- إعدادات التصميم والألوان (نظام Baymax) ---
COLORS = {
    "BG_MAIN": "#0b0d12",       # خلفية داكنة جداً
    "BG_PANEL": "#161b22",      # خلفية الألواح
    "BG_CARD": "#21262d",       # خلفية الكروت الداخلية
    "TEXT_MAIN": "#f0f6fc",     # نص أبيض
    "TEXT_DIM": "#8b949e",      # نص رمادي
    "ACCENT": "#58a6ff",        # أزرق سماوي (لون التفعيل)
    "DANGER": "#da3633",        # أحمر للطوارئ
    "SUCCESS": "#238636",       # أخضر للاتصال
    "WARNING": "#d29922",       # أصفر للتحذيرات
    "GAUGE_LOW": "#238636",
    "GAUGE_MID": "#d29922",
    "GAUGE_HIGH": "#da3633"
}

# --- إعدادات الاتصال ---
BAUD_RATE = 115200
HANDSHAKE_CMD = "WHO_ARE_YOU"  # رسالة الفحص
RESP_MUSCLE = "I_AM_MUSCLE"    # الرد المتوقع من الـ RP2040
RESP_GUARDIAN = "I_AM_GUARDIAN" # الرد المتوقع من الـ ESP32

# --- تعريف المواتير (Mapping) ---
# مفاتيح القاموس هي أرقام الـ ID التي ترسل للـ RP2040
MOTORS = {
    # --- الذراع اليمنى (0-9) ---
    0: "R-Shoulder Rot",
    1: "R-Shoulder Lift",
    2: "R-Bicep",
    3: "R-Elbow",
    4: "R-Wrist",
    5: "R-Thumb",
    6: "R-Index",
    7: "R-Middle",
    8: "R-Ring",
    9: "R-Pinky",
    
    # --- الذراع اليسرى (10-19) ---
    10: "L-Shoulder Rot",
    11: "L-Shoulder Lift",
    12: "L-Bicep",
    13: "L-Elbow",
    14: "L-Wrist",
    15: "L-Thumb",
    16: "L-Index",
    17: "L-Middle",
    18: "L-Ring",
    19: "L-Pinky"
}