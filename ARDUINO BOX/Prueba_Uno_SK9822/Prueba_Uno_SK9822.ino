/*
  Prueba autonoma de tira SK9822 de 69 LED con Arduino Uno.
  No conecta ni controla el Ardbox, el PLC, reles ni el software 22X.

  DATA: D11 (MOSI). CLOCK: D2. GND comun con la fuente LED.
  La tira se alimenta por su fuente externa; no por el pin 5V del Uno.

  El ciclo se repite automaticamente:
    amarillo fijo 4 s; verde secuencial 8 s; rojo intermitente 90 s.
  Son estados simulados, no indican el resultado de una PCB.
*/

const uint8_t PIN_LED_DATA = 11; // D11 / MOSI del Arduino Uno
const uint8_t PIN_LED_CLOCK = 2; // D2 del Arduino Uno
const uint16_t LED_COUNT = 69;

const uint8_t LED_GLOBAL_BRIGHTNESS = 20; // Range: 1..31
const uint8_t LED_COMPONENT_LEVEL = 32;   // Range: 0..255

const uint8_t GREEN_ON_LEDS = 7;
const uint8_t GREEN_OFF_LEDS = 7;
const uint8_t GREEN_PATTERN_LENGTH = GREEN_ON_LEDS + GREEN_OFF_LEDS;
const unsigned long YELLOW_DURATION_MS = 4000UL;
const unsigned long GREEN_DURATION_MS = 8000UL;
const unsigned long RED_DURATION_MS = 90000UL;
const unsigned long GREEN_STEP_MS = 55UL;
const unsigned long RED_FLASH_MS = 500UL;

enum TestStage {
  STAGE_IDLE_YELLOW,
  STAGE_CAP_AND_GOOD_GREEN,
  STAGE_NG_RED
};

TestStage stage = STAGE_IDLE_YELLOW;
unsigned long stageStartedAt = 0;
unsigned long lastGreenStepAt = 0;
unsigned long lastRedFlashAt = 0;
uint16_t greenHead = 0;
bool redIsOn = true;

void writeClockedByte(uint8_t value) {
  for (uint8_t bitMask = 0x80; bitMask != 0; bitMask >>= 1) {
    digitalWrite(PIN_LED_CLOCK, LOW);
    digitalWrite(PIN_LED_DATA, (value & bitMask) ? HIGH : LOW);
    digitalWrite(PIN_LED_CLOCK, HIGH);
  }
}

void sendStartFrame() {
  for (uint8_t i = 0; i < 4; ++i) {
    writeClockedByte(0x00);
  }
}

void sendPixel(uint8_t red, uint8_t green, uint8_t blue) {
  writeClockedByte(0xE0 | (LED_GLOBAL_BRIGHTNESS & 0x1F));
  writeClockedByte(blue);
  writeClockedByte(green);
  writeClockedByte(red);
}

void sendEndFrame() {
  const uint8_t endBytes = (LED_COUNT + 15U) / 16U;
  for (uint8_t i = 0; i < endBytes; ++i) {
    writeClockedByte(0xFF);
  }
}

void showSolid(uint8_t red, uint8_t green, uint8_t blue) {
  sendStartFrame();
  for (uint16_t i = 0; i < LED_COUNT; ++i) {
    sendPixel(red, green, blue);
  }
  sendEndFrame();
}

void showGreenChase(uint16_t offset) {
  sendStartFrame();

  for (uint16_t i = 0; i < LED_COUNT; ++i) {
    const uint8_t position =
      (i + GREEN_PATTERN_LENGTH -
       (offset % GREEN_PATTERN_LENGTH)) % GREEN_PATTERN_LENGTH;

    if (position < GREEN_ON_LEDS) {
      sendPixel(0, LED_COMPONENT_LEVEL, 0);
    } else {
      sendPixel(0, 0, 0);
    }
  }

  sendEndFrame();
}

void setStage(TestStage nextStage, unsigned long now) {
  stage = nextStage;
  stageStartedAt = now;

  if (stage == STAGE_IDLE_YELLOW) {
    showSolid(96, 24, 0);
  } else if (stage == STAGE_CAP_AND_GOOD_GREEN) {
    greenHead = 0;
    lastGreenStepAt = now;
    showGreenChase(greenHead);
  } else {
    redIsOn = true;
    lastRedFlashAt = now;
    showSolid(LED_COMPONENT_LEVEL, 0, 0);
  }
}

void setup() {
  pinMode(PIN_LED_DATA, OUTPUT);
  pinMode(PIN_LED_CLOCK, OUTPUT);
  digitalWrite(PIN_LED_DATA, LOW);
  digitalWrite(PIN_LED_CLOCK, LOW);

  setStage(STAGE_IDLE_YELLOW, millis());
}

void loop() {
  const unsigned long now = millis();

  if (stage == STAGE_IDLE_YELLOW) {
    if (now - stageStartedAt >= YELLOW_DURATION_MS) {
      setStage(STAGE_CAP_AND_GOOD_GREEN, now);
    }
    return;
  }

  if (stage == STAGE_CAP_AND_GOOD_GREEN) {
    if (now - lastGreenStepAt >= GREEN_STEP_MS) {
      lastGreenStepAt = now;
      ++greenHead;
      if (greenHead >= GREEN_PATTERN_LENGTH) {
        greenHead = 0;
      }
      showGreenChase(greenHead);
    }

    if (now - stageStartedAt >= GREEN_DURATION_MS) {
      setStage(STAGE_NG_RED, now);
    }
    return;
  }

  if (now - lastRedFlashAt >= RED_FLASH_MS) {
    lastRedFlashAt = now;
    redIsOn = !redIsOn;
    if (redIsOn) {
      showSolid(LED_COMPONENT_LEVEL, 0, 0);
    } else {
      showSolid(0, 0, 0);
    }
  }

  if (now - stageStartedAt >= RED_DURATION_MS) {
    setStage(STAGE_IDLE_YELLOW, now);
  }
}
