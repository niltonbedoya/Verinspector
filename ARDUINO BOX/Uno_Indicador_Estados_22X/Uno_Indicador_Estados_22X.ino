/*
  Indicador autonomo SK9822 de 69 LED para Arduino Uno.
  Solo recibe contactos de estado. No controla PLC, PASS, reles ni 22X.

  D11 -> DATA; D2 -> CLOCK; GND comun con fuente de la tira.
  D4 -> contacto seco R3 del Ardbox -> GND del Uno.
  D5 -> contacto seco R6 del Ardbox -> GND del Uno.
  Las entradas usan pull-up interno: cerrado equivale a LOW.
  Nunca aplicar 24 V a D4, D5 ni a los pines del Uno.

  R3 cerrado, R6 abierto: amarillo fijo.
  R3 abierto, R6 cerrado: verde secuencial.
  Ambos abiertos: rojo intermitente 90 s, despues amarillo visual.
  Ambos cerrados: verde y rojo alternos (combinacion no prevista).
  El temporizador de luz no altera ni confirma el estado de maquina.
*/

const uint8_t PIN_DATA = 11;
const uint8_t PIN_CLOCK = 2;
const uint8_t PIN_R3 = 4;
const uint8_t PIN_R6 = 5;
const uint16_t LED_COUNT = 69;
const uint8_t LED_BRIGHTNESS = 20;
const uint8_t LED_LEVEL = 32;
const unsigned long DEBOUNCE_MS = 60UL;
const unsigned long GREEN_STEP_MS = 55UL;
const unsigned long FLASH_MS = 500UL;
const unsigned long RED_DURATION_MS = 90000UL;

// Cada bit vale 1 cuando el contacto correspondiente esta cerrado.
const uint8_t STATE_RED = 0;
const uint8_t STATE_YELLOW = 1;
const uint8_t STATE_GREEN = 2;
const uint8_t STATE_UNKNOWN = 3;
uint8_t candidateState = STATE_RED;
uint8_t stableState = STATE_RED;
unsigned long candidateSince = 0;
unsigned long stateSince = 0;
unsigned long lastFrameAt = 0;
uint8_t greenOffset = 0;
bool phaseOn = true;
bool redExpired = false;

void writeClockedByte(uint8_t value) {
  for (uint8_t mask = 0x80; mask != 0; mask >>= 1) {
    digitalWrite(PIN_CLOCK, LOW);
    digitalWrite(PIN_DATA, (value & mask) ? HIGH : LOW);
    digitalWrite(PIN_CLOCK, HIGH);
  }
}

void pixel(uint8_t red, uint8_t green, uint8_t blue) {
  writeClockedByte(0xE0 | (LED_BRIGHTNESS & 0x1F));
  writeClockedByte(blue);
  writeClockedByte(green);
  writeClockedByte(red);
}

void startFrame() {
  for (uint8_t i = 0; i < 4; ++i) writeClockedByte(0);
}

void endFrame() {
  for (uint8_t i = 0; i < (LED_COUNT + 15U) / 16U; ++i) {
    writeClockedByte(0xFF);
  }
}

void showSolid(uint8_t red, uint8_t green, uint8_t blue) {
  startFrame();
  for (uint16_t i = 0; i < LED_COUNT; ++i) pixel(red, green, blue);
  endFrame();
}

void showGreenChase() {
  startFrame();
  for (uint16_t i = 0; i < LED_COUNT; ++i) {
    if ((i + 14U - greenOffset) % 14U < 7U) pixel(0, LED_LEVEL, 0);
    else pixel(0, 0, 0);
  }
  endFrame();
}

uint8_t readContacts() {
  const bool r3Closed = digitalRead(PIN_R3) == LOW;
  const bool r6Closed = digitalRead(PIN_R6) == LOW;
  return (r3Closed ? 1 : 0) | (r6Closed ? 2 : 0);
}

void beginState(uint8_t nextState, unsigned long now) {
  stableState = nextState;
  stateSince = now;
  lastFrameAt = now;
  phaseOn = true;
  redExpired = false;
  greenOffset = 0;
  if (stableState == STATE_YELLOW) showSolid(96, 24, 0);
  else if (stableState == STATE_GREEN) showGreenChase();
  else showSolid(LED_LEVEL, 0, 0);
}

void setup() {
  pinMode(PIN_R3, INPUT_PULLUP);
  pinMode(PIN_R6, INPUT_PULLUP);
  pinMode(PIN_DATA, OUTPUT);
  pinMode(PIN_CLOCK, OUTPUT);
  digitalWrite(PIN_DATA, LOW);
  digitalWrite(PIN_CLOCK, LOW);

  // Hasta confirmar las entradas se muestra rojo, nunca verde.
  const unsigned long now = millis();
  candidateState = readContacts();
  candidateSince = now;
  beginState(STATE_RED, now);
}

void loop() {
  const unsigned long now = millis();
  const uint8_t current = readContacts();
  if (current != candidateState) {
    candidateState = current;
    candidateSince = now;
  } else if (current != stableState &&
             (unsigned long)(now - candidateSince) >= DEBOUNCE_MS) {
    beginState(current, now);
  }

  if (stableState == STATE_GREEN && (unsigned long)(now - lastFrameAt) >= GREEN_STEP_MS) {
    lastFrameAt = now;
    greenOffset = (greenOffset + 1U) % 14U;
    showGreenChase();
  } else if (stableState == STATE_RED && !redExpired) {
    if ((unsigned long)(now - stateSince) >= RED_DURATION_MS) {
      redExpired = true;
      showSolid(96, 24, 0);
    } else if ((unsigned long)(now - lastFrameAt) >= FLASH_MS) {
      lastFrameAt = now;
      phaseOn = !phaseOn;
      showSolid(phaseOn ? LED_LEVEL : 0, 0, 0);
    }
  } else if (stableState == STATE_UNKNOWN && (unsigned long)(now - lastFrameAt) >= FLASH_MS) {
    lastFrameAt = now;
    phaseOn = !phaseOn;
    if (phaseOn) showSolid(LED_LEVEL, 0, 0);
    else showSolid(0, LED_LEVEL, 0);
  }
}
