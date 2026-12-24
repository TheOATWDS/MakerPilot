from pathlib import Path
base="""#define TX_PIN 1
#define RX_PIN 2
#define LED_PIN 4
#define PERIOD_MS 1000u

void setup() {
  Serial1.begin(115200, SERIAL_8N1, RX_PIN, TX_PIN);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
}

void loop() {
  static uint32_t lastPing = millis() - PERIOD_MS;
  const uint32_t now = millis();
  if (uint32_t(now - lastPing) >= PERIOD_MS) {
    lastPing = now;
    Serial1.println("PING");
  }
}
"""
button="""  static int raw = HIGH, stable = HIGH;
  static uint32_t changed = 0;
  static bool lit = false;
  const int sample = digitalRead(BUTTON_PIN);
  if (sample != raw) {
    raw = sample;
    changed = now;
  }
  if (stable != raw && uint32_t(now - changed) >= 20u) {
    stable = raw;
    if (stable == LOW) {
      lit = !lit;
      digitalWrite(LED_PIN, lit ? HIGH : LOW);
    }
  }
"""
a=base.replace('#define LED_PIN 4','#define LED_PIN 4\n#define BUTTON_PIN 5').replace('  pinMode(LED_PIN','  pinMode(BUTTON_PIN, INPUT_PULLUP);\n  pinMode(LED_PIN')
a=a[:-2]+button+'}\n'
for name,src in dict(base=base,A=a,B=a.replace('BUTTON_PIN 5','BUTTON_PIN 1'),C=a.replace('    Serial1.println("PING");\n',''),D=a.replace('1000u','10000u'),E=a.replace('    Serial1.println("PING");','    Serial1.println("PING");\n    delay(1000);')).items():
    p=Path('cases')/name
    p.mkdir(parents=True,exist_ok=True)
    (p/(name+'.ino')).write_text(src)
