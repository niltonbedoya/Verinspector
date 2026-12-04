#include <Arduino.h>
#line 1 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
/*
  PROTOTIPO - Control de tira SK9822 / APA102 compatible

  Esta es una COPIA DE PRUEBA del programa operativo:
    VeriSpector_22X_Controlado_O05.ino

  No sustituye al programa vigente ni debe cargarse en produccion sin completar
  el plan de prueba de DOCUMENTACION.md.

  Tira LED, conectada solo al inicio DIN/CI:
    Pin 16 (MOSI) -> 330 ohm -> DIN / DATA
    Pin 2          -> 330 ohm -> CI  / CLOCK
    GND Ardbox     -> GND de la fuente de 5 V (un unico punto comun)

  Estados de la tira:
    - Amarillo fijo: inicio, espera o programacion.
    - Verde secuencial: al enviar CAP y despues de B01; continua hasta fallo.
    - Rojo parpadeante: B02, O05, timeout o fallo de comunicacion, 90 s.
      Al terminar esos 90 s queda amarillo, sin liberar ni reintentar la PCB.

  No se usa Y6: es "conveyor libre para recibir PCB", no modo AUTO estable.
*/

#include <SoftwareSerial.h>
#include <string.h>

SoftwareSerial mekSerial(14, 15); // RX: MISO, TX: SCK

const uint8_t PIN_PLC_REQUEST = I0_1;
const uint8_t PIN_PASS = R1;
const uint8_t PIN_GREEN = R4;
const uint8_t PIN_RED = R5;

// SK9822/APA102: no usar el pin 15 como CLOCK, porque es el TX a 22X.
const uint8_t PIN_LED_DATA = 16; // MOSI
const uint8_t PIN_LED_CLOCK = 2;

// Ajustar ANTES de cargar el programa: 60 para una tira 1 m / 60 LED/m,
// o 144 para una tira 1 m / 144 LED/m.
const uint16_t LED_COUNT = 60;

const unsigned long CAP_DELAY_MS = 1000UL;
const unsigned long RESULT_TIMEOUT_MS = 20000UL;
const unsigned long PASS_PULSE_MS = 5000UL;
const unsigned long EXIT_DELAY_MS = 1000UL;
const unsigned long RED_ALERT_MS = 90000UL;

const unsigned long GREEN_STEP_MS = 35UL;
const unsigned long RED_BLINK_MS = 500UL;
const uint8_t GREEN_TAIL_PIXELS = 5;

// Intensidad deliberadamente baja para limitar consumo y deslumbramiento.
const uint8_t COLOR_GREEN = 40;
const uint8_t COLOR_YELLOW_RED = 36;
const uint8_t COLOR_YELLOW_GREEN = 28;
const uint8_t COLOR_RED = 40;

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

enum LedStatus {
  LED_YELLOW,
  LED_GREEN_CHASE,
  LED_RED_ALERT
};

CycleState state = WAIT_FOR_REQUEST;
LedStatus ledStatus = LED_YELLOW;

unsigned long stateStartedAt = 0;
unsigned long ledStatusStartedAt = 0;
unsigned long lastLedFrameAt = 0;
uint16_t greenChaseHead = 0;
bool ledFramePending = true;
bool previousRequest = false;
bool o05DetectedInCycle = false;

char receivedMessage[16];
uint8_t receivedLength = 0;

#line 91 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
bool timeElapsed(unsigned long startedAt, unsigned long duration);
#line 95 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
bool stateTimeElapsed(unsigned long duration);
#line 99 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void setState(CycleState newState);
#line 104 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void writeLedByte(uint8_t value);
#line 113 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void writeLedPixel(uint8_t red, uint8_t green, uint8_t blue);
#line 120 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void writeLedFrame();
#line 161 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void setLedYellow();
#line 166 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void setLedGreenChase();
#line 174 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void startLedRedAlert();
#line 180 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void updateLedStrip();
#line 206 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void outputsOff();
#line 212 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void enterCommunicationError();
#line 221 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void startPass();
#line 229 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void clearPendingMekInput();
#line 237 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void sendCapture();
#line 245 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
bool isInformativeState(const char *message);
#line 253 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void setNgHold();
#line 264 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void handleMekMessage(const char *message);
#line 308 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void processReceivedMessage();
#line 318 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void readMekSerial();
#line 338 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void setup();
#line 356 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
void loop();
#line 91 "D:\\ABAIFolder\\Verinspector\\ARDUINO BOX\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822\\Prototipo_Luces_LED_SK9822.ino"
bool timeElapsed(unsigned long startedAt, unsigned long duration) {
  return (unsigned long)(millis() - startedAt) >= duration;
}

bool stateTimeElapsed(unsigned long duration) {
  return timeElapsed(stateStartedAt, duration);
}

void setState(CycleState newState) {
  state = newState;
  stateStartedAt = millis();
}

void writeLedByte(uint8_t value) {
  for (int8_t bit = 7; bit >= 0; --bit) {
    digitalWrite(PIN_LED_DATA, (value & (1 << bit)) ? HIGH : LOW);
    // SK9822 es una tira con reloj: las pausas por interrupciones son seguras.
    digitalWrite(PIN_LED_CLOCK, HIGH);
    digitalWrite(PIN_LED_CLOCK, LOW);
  }
}

void writeLedPixel(uint8_t red, uint8_t green, uint8_t blue) {
  writeLedByte(0xFF); // Brillo global SK9822 al maximo; RGB limita consumo.
  writeLedByte(blue); // Orden APA102/SK9822: brillo, azul, verde, rojo.
  writeLedByte(green);
  writeLedByte(red);
}

void writeLedFrame() {
  // Trama inicial APA102/SK9822: 32 ceros.
  writeLedByte(0x00);
  writeLedByte(0x00);
  writeLedByte(0x00);
  writeLedByte(0x00);

  const bool redOn = ((millis() / RED_BLINK_MS) % 2U) == 0U;

  for (uint16_t pixel = 0; pixel < LED_COUNT; ++pixel) {
    uint8_t red = 0;
    uint8_t green = 0;
    uint8_t blue = 0;

    if (ledStatus == LED_YELLOW) {
      red = COLOR_YELLOW_RED;
      green = COLOR_YELLOW_GREEN;
    } else if (ledStatus == LED_RED_ALERT) {
      if (redOn) {
        red = COLOR_RED;
      }
    } else {
      // Barrido sin salto visual: avanza de LED 0 a LED_COUNT - 1 y reinicia.
      if (greenChaseHead >= pixel &&
          (greenChaseHead - pixel) < GREEN_TAIL_PIXELS) {
        const uint8_t level = (uint8_t)(GREEN_TAIL_PIXELS -
                                        (greenChaseHead - pixel));
        green = (uint8_t)((uint16_t)COLOR_GREEN * level / GREEN_TAIL_PIXELS);
      }
    }

    writeLedPixel(red, green, blue);
  }

  // Trama final: minimo ceil(numero de LEDs / 16) bytes a uno.
  const uint8_t endFrameBytes = (uint8_t)((LED_COUNT + 15U) / 16U);
  for (uint8_t i = 0; i < endFrameBytes; ++i) {
    writeLedByte(0xFF);
  }
}

void setLedYellow() {
  ledStatus = LED_YELLOW;
  ledFramePending = true;
}

void setLedGreenChase() {
  if (ledStatus != LED_GREEN_CHASE) {
    greenChaseHead = 0;
  }
  ledStatus = LED_GREEN_CHASE;
  ledFramePending = true;
}

void startLedRedAlert() {
  ledStatus = LED_RED_ALERT;
  ledStatusStartedAt = millis();
  ledFramePending = true;
}

void updateLedStrip() {
  if (ledStatus == LED_RED_ALERT &&
      timeElapsed(ledStatusStartedAt, RED_ALERT_MS)) {
    // Este cambio es exclusivamente visual: NG_HOLD/ERROR_HOLD siguen reteniendo
    // la PCB y no se envia ningun CAP adicional.
    setLedYellow();
  }

  const bool greenStepDue = ledStatus == LED_GREEN_CHASE &&
                            timeElapsed(lastLedFrameAt, GREEN_STEP_MS);
  const bool redFrameDue = ledStatus == LED_RED_ALERT &&
                           timeElapsed(lastLedFrameAt, RED_BLINK_MS);
  if (ledFramePending || greenStepDue || redFrameDue) {
    writeLedFrame();
    lastLedFrameAt = millis();
    ledFramePending = false;

    if (ledStatus == LED_GREEN_CHASE) {
      ++greenChaseHead;
      if (greenChaseHead >= (uint16_t)(LED_COUNT + GREEN_TAIL_PIXELS)) {
        greenChaseHead = 0;
      }
    }
  }
}

void outputsOff() {
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, LOW);
}

void enterCommunicationError() {
  // Estado seguro: no se libera la PCB y la incidencia queda señalizada.
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, HIGH);
  startLedRedAlert();
  setState(ERROR_HOLD);
}

void startPass() {
  digitalWrite(PIN_RED, LOW);
  digitalWrite(PIN_PASS, HIGH);
  digitalWrite(PIN_GREEN, HIGH);
  setLedGreenChase();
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
  clearPendingMekInput();
  o05DetectedInCycle = false;
  mekSerial.write(CAP_COMMAND, sizeof(CAP_COMMAND));
  setLedGreenChase();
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
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, HIGH);
  startLedRedAlert();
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
      digitalWrite(PIN_RED, HIGH);
      startLedRedAlert();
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
  mekSerial.begin(19200);

  pinMode(PIN_PLC_REQUEST, INPUT);
  pinMode(PIN_PASS, OUTPUT);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  pinMode(PIN_LED_DATA, OUTPUT);
  pinMode(PIN_LED_CLOCK, OUTPUT);

  digitalWrite(PIN_LED_DATA, LOW);
  digitalWrite(PIN_LED_CLOCK, LOW);
  outputsOff();
  setLedYellow();
  writeLedFrame();
  lastLedFrameAt = millis();
}

void loop() {
  readMekSerial();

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
      if (stateTimeElapsed(CAP_DELAY_MS)) {
        sendCapture();
      }
      break;

    case WAIT_FOR_RESULT:
      if (stateTimeElapsed(RESULT_TIMEOUT_MS)) {
        enterCommunicationError();
      }
      break;

    case PASS_PULSE:
      if (stateTimeElapsed(PASS_PULSE_MS)) {
        digitalWrite(PIN_PASS, LOW);
        digitalWrite(PIN_GREEN, LOW);
        setState(EXIT_DELAY);
      }
      break;

    case EXIT_DELAY:
      if (stateTimeElapsed(EXIT_DELAY_MS)) {
        setState(WAIT_FOR_REQUEST_RELEASE);
      }
      break;

    case WAIT_FOR_REQUEST_RELEASE:
      if (!requestActive) {
        outputsOff();
        // La tira se mantiene verde despues de GOOD, como se ha acordado.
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

  updateLedStrip();
}

