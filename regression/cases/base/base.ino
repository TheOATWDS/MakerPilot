#define TX_PIN 1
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
