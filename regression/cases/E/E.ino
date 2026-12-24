#define TX_PIN 1
#define RX_PIN 2
#define LED_PIN 4
#define BUTTON_PIN 5
#define PERIOD_MS 1000u

void setup() {
  Serial1.begin(115200, SERIAL_8N1, RX_PIN, TX_PIN);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
}

void loop() {
  static uint32_t lastPing = millis() - PERIOD_MS;
  const uint32_t now = millis();
  if (uint32_t(now - lastPing) >= PERIOD_MS) {
    lastPing = now;
    Serial1.println("PING");
    delay(1000);
  }
  static int raw = HIGH, stable = HIGH;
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
}
