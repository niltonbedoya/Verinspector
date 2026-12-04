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
const uint8_t PIN_STATUS_YELLOW = R3;
const uint8_t PIN_STATUS_GREEN = R6;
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

// R3/R6 son contactos dedicados a informar al Uno; no controlan PASS.
// Amarillo: R3 cerrado. Verde: R6 cerrado. Rojo: ambos abiertos.
// Abrir primero ambos evita ordenar simultaneamente dos estados.
void indicateYellow() {
  digitalWrite(PIN_STATUS_GREEN, LOW);
  digitalWrite(PIN_STATUS_YELLOW, HIGH);
}
void indicateGreen() {
  digitalWrite(PIN_STATUS_YELLOW, LOW);
  digitalWrite(PIN_STATUS_GREEN, HIGH);
}
void indicateRed() {
  digitalWrite(PIN_STATUS_YELLOW, LOW);
  digitalWrite(PIN_STATUS_GREEN, LOW);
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
  indicateRed();
  // R1 permanece desactivado; R4 y R5 juntos indican fallo de proceso.
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, HIGH);
  digitalWrite(PIN_RED, HIGH);
  setState(ERROR_HOLD);
}

void startPass() {
  indicateGreen();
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
  indicateGreen();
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
  indicateRed();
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
      indicateRed();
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
  // Al arrancar los dos contactos de estado quedan abiertos inicialmente.
  digitalWrite(PIN_STATUS_YELLOW, LOW);
  digitalWrite(PIN_STATUS_GREEN, LOW);
  pinMode(PIN_STATUS_YELLOW, OUTPUT);
  pinMode(PIN_STATUS_GREEN, OUTPUT);
  // Asegura que el contacto del buzzer arranque abierto.
  digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_BUZZER, OUTPUT);
  mekSerial.begin(19200);

  pinMode(PIN_PLC_REQUEST, INPUT);
  pinMode(PIN_PASS, OUTPUT);
  pinMode(PIN_GREEN, OUTPUT);
  pinMode(PIN_RED, OUTPUT);
  outputsOff();
  indicateYellow();
}

void loop() {
  readMekSerial();
  updateNgBuzzer();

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
