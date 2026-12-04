/*
  Integracion controlada: PLC Panasonic / VeriSpector 22X / Ardbox Relay HF+

  Conexion TTL a 5 V:
    TXD del adaptador USB-TTL -> MISO del Ardbox (pin 14, RX)
    RXD del adaptador USB-TTL -> SCK  del Ardbox (pin 15, TX)
    GND comun

  Conexion de proceso:
    PLC Y3 -> Ardbox I0.1: solicitud de inspeccion.
    Ardbox R1 -> PLC X6: permiso PASS.
    Ardbox R4: baliza verde.
    Ardbox R5: baliza roja.

  Secuencias verificadas de 22X:
    GOOD: O-04, O06, O-06, O04, B01
    NG:   O06, O05, O-05, O-06, O04, B02

  O05 se registra como incidencia de la inspeccion en curso. El resultado
  definitivo B01 o B02 decide el ciclo: si un ciclo contiene O05, B01 no
  puede activar PASS. B02 deja la PCB retenida y permite que una inspeccion
  manual posterior, libre de O05 y terminada en B01, la libere.
*/

#include <SoftwareSerial.h>
#include <string.h>

SoftwareSerial mekSerial(14, 15); // RX: MISO, TX: SCK

const uint8_t PIN_PLC_REQUEST = I0_1;
const uint8_t PIN_PASS = R1;
const uint8_t PIN_GREEN = R4;
const uint8_t PIN_RED = R5;
const uint8_t PIN_BUZZER = R2; // Contacto normalmente abierto del buzzer

const unsigned long CAP_DELAY_MS = 1000UL;
const unsigned long RESULT_TIMEOUT_MS = 20000UL;
const unsigned long PASS_PULSE_MS = 5000UL;
const unsigned long EXIT_DELAY_MS = 1000UL;

const byte CAP_COMMAND[] = { 0x14, 'C', 'A', 'P', 0x0D };

enum CycleState {
  WAIT_FOR_REQUEST,
  WAIT_TO_SEND_CAP,
  WAIT_FOR_RESULT,
  PASS_PULSE,
  EXIT_DELAY,
  WAIT_FOR_REQUEST_RELEASE,
  NG_HOLD,
  ERROR_HOLD
};

CycleState state = WAIT_FOR_REQUEST;
unsigned long stateStartedAt = 0;
bool previousRequest = false;
bool o05DetectedInCycle = false;

// Aviso sonoro independiente de la logica PASS y no bloqueante.
enum BuzzerState { BUZZER_OFF, BUZZER_FIRST, BUZZER_PAUSE, BUZZER_SECOND };
BuzzerState buzzerState = BUZZER_OFF;
unsigned long buzzerStartedAt = 0;

void startNgBuzzer() {
  // Una sola secuencia al entrar en NG; los B02 repetidos no la reinician.
  digitalWrite(PIN_BUZZER, HIGH);
  buzzerStartedAt = millis();
  buzzerState = BUZZER_FIRST;
}

void updateNgBuzzer() {
  const unsigned long now = millis();
  switch (buzzerState) {
    case BUZZER_FIRST:
      if ((unsigned long)(now - buzzerStartedAt) >= 500UL) {
        digitalWrite(PIN_BUZZER, LOW);
        buzzerStartedAt = now;
        buzzerState = BUZZER_PAUSE;
      }
      break;
    case BUZZER_PAUSE:
      if ((unsigned long)(now - buzzerStartedAt) >= 1000UL) {
        digitalWrite(PIN_BUZZER, HIGH);
        buzzerStartedAt = now;
        buzzerState = BUZZER_SECOND;
      }
      break;
    case BUZZER_SECOND:
      if ((unsigned long)(now - buzzerStartedAt) >= 500UL) {
        digitalWrite(PIN_BUZZER, LOW);
        buzzerState = BUZZER_OFF;
      }
      break;
    case BUZZER_OFF:
      break;
  }
}
char receivedMessage[16];
uint8_t receivedLength = 0;

// Indicacion visual independiente: nunca modifica los estados de proceso.
const uint8_t LED_DATA = 16, LED_CLOCK = 2;
const uint16_t LED_COUNT = 69;
const uint8_t LED_LEVEL = 32, LED_BRIGHTNESS = 20;
const unsigned long LED_RED_DURATION = 90000UL;
enum LedMode { LED_YELLOW, LED_GREEN, LED_RED };
LedMode ledMode = LED_YELLOW;
unsigned long ledRedStarted = 0, ledLastFrame = 0;
uint8_t ledOffset = 0;
bool ledRedOn = true, ledNeedsFrame = true;

void ledByte(uint8_t value) {
  for (uint8_t mask = 0x80; mask; mask >>= 1) {
    digitalWrite(LED_CLOCK, LOW);
    digitalWrite(LED_DATA, (value & mask) ? HIGH : LOW);
    digitalWrite(LED_CLOCK, HIGH);
  }
}
void ledPixel(uint8_t r, uint8_t g, uint8_t b) {
  // Diagnostico: se transmiten tramas, pero todos los componentes son cero.
  // No usar esta variante como señalizacion visual de produccion.
  ledByte(0xE0 | LED_BRIGHTNESS); ledByte(0); ledByte(0); ledByte(0);
}
void ledShow() {
  for (uint8_t i = 0; i < 4; ++i) ledByte(0);
  for (uint16_t i = 0; i < LED_COUNT; ++i) {
    if (ledMode == LED_YELLOW) ledPixel(96, 24, 0);
    else if (ledMode == LED_RED) ledPixel(ledRedOn ? LED_LEVEL : 0, 0, 0);
    else if ((i + 14 - ledOffset) % 14 < 7) ledPixel(0, LED_LEVEL, 0);
    else ledPixel(0, 0, 0);
  }
  for (uint8_t i = 0; i < (LED_COUNT + 15U) / 16U; ++i) ledByte(0xFF);
}
void setLedMode(uint8_t mode) {
  ledMode = (LedMode)mode;
  ledLastFrame = millis();
  ledNeedsFrame = true;
  if (mode == LED_RED) { ledRedStarted = millis(); ledRedOn = true; }
  if (mode == LED_GREEN) ledOffset = 0;
}
void updateLeds() {
  unsigned long now = millis();
  if (ledMode == LED_RED && now - ledRedStarted >= LED_RED_DURATION) {
    setLedMode(LED_YELLOW);
  } else if (ledMode == LED_RED && now - ledLastFrame >= 500UL) {
    ledLastFrame = now; ledRedOn = !ledRedOn; ledNeedsFrame = true;
  } else if (ledMode == LED_GREEN && now - ledLastFrame >= 55UL) {
    ledLastFrame = now; ledOffset = (ledOffset + 1) % 14; ledNeedsFrame = true;
  }
  if (ledNeedsFrame) { ledNeedsFrame = false; ledShow(); }
}
bool timeElapsed(unsigned long duration) {
  return (unsigned long)(millis() - stateStartedAt) >= duration;
}

void setState(CycleState newState) {
  state = newState;
  stateStartedAt = millis();
}

void outputsOff() {
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, LOW);
}

void enterCommunicationError() {
  setLedMode(LED_RED);
  // R1 permanece desactivado; R4 y R5 juntos indican fallo de proceso.
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, HIGH);
  digitalWrite(PIN_RED, HIGH);
  setState(ERROR_HOLD);
}

void startPass() {
  setLedMode(LED_GREEN);
  digitalWrite(PIN_RED, LOW);
  digitalWrite(PIN_PASS, HIGH);
  digitalWrite(PIN_GREEN, HIGH);
  setState(PASS_PULSE);
}

void clearPendingMekInput() {
  // Evita que un estado anterior a CAP se asocie con una PCB nueva.
  while (mekSerial.available() > 0) {
    mekSerial.read();
  }
  receivedLength = 0;
}

void sendCapture() {
  setLedMode(LED_GREEN);
  clearPendingMekInput();
  o05DetectedInCycle = false;
  mekSerial.write(CAP_COMMAND, sizeof(CAP_COMMAND));
  setState(WAIT_FOR_RESULT);
}

bool isInformativeState(const char *message) {
  return strcmp(message, "O-04") == 0 ||
         strcmp(message, "O06") == 0 ||
         strcmp(message, "O-06") == 0 ||
         strcmp(message, "O04") == 0 ||
         strcmp(message, "O-05") == 0;
}

void setNgHold() {
  setLedMode(LED_RED);
  if (state != NG_HOLD) {
    startNgBuzzer();
  }
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, HIGH);
  // B02 es el cierre definitivo del ciclo NG. Una nueva inspeccion manual
  // debe evaluarse por separado, sin heredar la incidencia O05 anterior.
  o05DetectedInCycle = false;
  setState(NG_HOLD);
}

void handleMekMessage(const char *message) {
  if (isInformativeState(message)) {
    return;
  }

  if (strcmp(message, "O05") == 0) {
    if (state == WAIT_FOR_RESULT || state == NG_HOLD) {
      // O05 no concede PASS. Se espera B01/B02 para cerrar este intento.
      o05DetectedInCycle = true;
      setLedMode(LED_RED);
      digitalWrite(PIN_RED, HIGH);
    }
    return;
  }

  if (state == WAIT_FOR_RESULT) {
    if (strcmp(message, "B01") == 0) {
      if (o05DetectedInCycle) {
        // Un B01 posterior a O05 no se considera una liberacion segura.
        enterCommunicationError();
      } else {
        startPass();
      }
    } else if (strcmp(message, "B02") == 0) {
      setNgHold();
    } else {
      enterCommunicationError();
    }
  } else if (state == NG_HOLD) {
    if (strcmp(message, "B01") == 0) {
      if (o05DetectedInCycle) {
        enterCommunicationError();
      } else {
        startPass();
      }
    } else if (strcmp(message, "B02") == 0) {
      setNgHold();
    } else {
      enterCommunicationError();
    }
  }
  // Fuera de una inspeccion activa, los mensajes no pueden accionar R1.
}

void processReceivedMessage() {
  if (receivedLength == 0) {
    return;
  }

  receivedMessage[receivedLength] = '\0';
  handleMekMessage(receivedMessage);
  receivedLength = 0;
}

void readMekSerial() {
  while (mekSerial.available() > 0) {
    const char received = (char)mekSerial.read();

    if (received == '\r' || received == '\n') {
      // CR+LF se procesa una sola vez porque despues de CR no queda texto.
      processReceivedMessage();
    } else if ((unsigned char)received >= 0x20) {
      if (receivedLength < sizeof(receivedMessage) - 1) {
        receivedMessage[receivedLength++] = received;
      } else {
        receivedLength = 0;
        if (state == WAIT_FOR_RESULT || state == NG_HOLD) {
          enterCommunicationError();
        }
      }
    }
  }
}

void setup() {
  // Asegura que el contacto del buzzer arranque abierto.
  digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(LED_DATA, OUTPUT);
  pinMode(LED_CLOCK, OUTPUT);
  digitalWrite(LED_DATA, LOW);
  digitalWrite(LED_CLOCK, LOW);
  mekSerial.begin(19200);

  pinMode(PIN_PLC_REQUEST, INPUT);
  pinMode(PIN_PASS, OUTPUT);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  outputsOff();
}

void loop() {
  readMekSerial();
  updateNgBuzzer();
  updateLeds();

  const bool requestActive = (digitalRead(PIN_PLC_REQUEST) == HIGH);
  const bool requestRisingEdge = requestActive && !previousRequest;
  previousRequest = requestActive;

  switch (state) {
    case WAIT_FOR_REQUEST:
      if (requestRisingEdge) {
        setState(WAIT_TO_SEND_CAP);
      }
      break;

    case WAIT_TO_SEND_CAP:
      if (timeElapsed(CAP_DELAY_MS)) {
        sendCapture();
      }
      break;

    case WAIT_FOR_RESULT:
      if (timeElapsed(RESULT_TIMEOUT_MS)) {
        enterCommunicationError();
      }
      break;

    case PASS_PULSE:
      if (timeElapsed(PASS_PULSE_MS)) {
        digitalWrite(PIN_PASS, LOW);
        digitalWrite(PIN_GREEN, LOW);
        setState(EXIT_DELAY);
      }
      break;

    case EXIT_DELAY:
      if (timeElapsed(EXIT_DELAY_MS)) {
        setState(WAIT_FOR_REQUEST_RELEASE);
      }
      break;

    case WAIT_FOR_REQUEST_RELEASE:
      if (!requestActive) {
        outputsOff();
        setState(WAIT_FOR_REQUEST);
      }
      break;

    case NG_HOLD:
      // Se espera una clasificacion posterior emitida por 22X.
      break;

    case ERROR_HOLD:
      // Recuperacion manual definida por el procedimiento de maquina.
      break;
  }
}
