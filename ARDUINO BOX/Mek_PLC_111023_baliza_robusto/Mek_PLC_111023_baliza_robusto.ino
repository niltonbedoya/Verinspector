/*
  Integracion PLC Panasonic / VeriSpector 22X
  Version robusta (borrador separado del programa de produccion).

  Conexion TTL a 5 V:
    Adaptador USB-TTL TXD -> Ardbox MISO (pin 14, RX)
    Adaptador USB-TTL RXD -> Ardbox SCK  (pin 15, TX)
    GND comun

  Protocolo 22X: 19200, 8N1, sin control de flujo, mensajes acabados en CR.
  El PLC entrega la solicitud de inspeccion por Y3 -> I0_1.

  Politica conservadora de esta version:
    - Solo B01 libera la placa (R1 -> X6 PASS).
    - B02 mantiene la luz roja y permite esperar un B01 posterior, igual que
      el programa original. No vuelve a enviar CAP automaticamente.
    - O04 y O05 se consideran incidencias y nunca liberan la placa.
    - Para salir de una incidencia se requiere que la solicitud del PLC baje
      y vuelva a subir; asi no se repite CAP sobre una misma placa.
*/

#include <SoftwareSerial.h>
#include <string.h>

SoftwareSerial mekSerial(14, 15); // RX (MISO), TX (SCK)

const uint8_t PIN_PLC_REQUEST = I0_1; // Y3 del PLC
const uint8_t PIN_PASS         = R1;  // contacto hacia X6 del PLC
const uint8_t PIN_GREEN        = R4;
const uint8_t PIN_RED          = R5;

const unsigned long CAP_DELAY_MS        = 1000UL;  // conserva el retardo actual
const unsigned long CAP_ACCEPT_MS       = 3000UL;  // espera de O06 tras CAP
const unsigned long INSPECTION_LIMIT_MS = 18000UL; // 22X indica hasta 15 s
const unsigned long PASS_PULSE_MS       = 5000UL;  // valor del programa actual
const unsigned long EXIT_DELAY_MS       = 1000UL;

const byte CAP_COMMAND[] = { 0x14, 'C', 'A', 'P', 0x0D };

enum CycleState {
  WAIT_FOR_REQUEST,
  CAP_DELAY,
  WAIT_FOR_RUN,
  INSPECTING,
  WAIT_FOR_RESULT,
  NG_HOLD,
  PASS_PULSE,
  EXIT_DELAY,
  ERROR_HOLD,
  WAIT_FOR_REQUEST_RELEASE
};

CycleState state = WAIT_FOR_REQUEST;
unsigned long stateStartedAt = 0;
bool previousRequest = false;

char rxMessage[12];
uint8_t rxLength = 0;

bool elapsed(unsigned long duration) {
  return (unsigned long)(millis() - stateStartedAt) >= duration;
}

void setState(CycleState newState) {
  state = newState;
  stateStartedAt = millis();
}

void allOutputsOff() {
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, LOW);
}

void enterError() {
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, HIGH);
  setState(ERROR_HOLD);
}

void startPass() {
  digitalWrite(PIN_RED, LOW);
  digitalWrite(PIN_PASS, HIGH);
  digitalWrite(PIN_GREEN, HIGH);
  setState(PASS_PULSE);
}

void sendCapture() {
  mekSerial.write(CAP_COMMAND, sizeof(CAP_COMMAND));
  setState(WAIT_FOR_RUN);
}

void handleMekMessage(const char *message) {
  // O05 siempre tiene prioridad: no se envia PASS ante un error de 22X.
  if (strcmp(message, "O05") == 0) {
    enterError();
    return;
  }

  switch (state) {
    case WAIT_FOR_RUN:
      if (strcmp(message, "O06") == 0) {
        setState(INSPECTING);
      } else if (strcmp(message, "O04") == 0) {
        // CAP no se pudo iniciar o el operador dejo 22X preparado/cancelado.
        enterError();
      }
      break;

    case INSPECTING:
      if (strcmp(message, "O-06") == 0) {
        setState(WAIT_FOR_RESULT);
      } else if (strcmp(message, "O04") == 0) {
        enterError();
      }
      break;

    case WAIT_FOR_RESULT:
      if (strcmp(message, "B01") == 0) {
        startPass();
      } else if (strcmp(message, "B02") == 0) {
        digitalWrite(PIN_RED, HIGH);
        digitalWrite(PIN_GREEN, LOW);
        setState(NG_HOLD);
      } else if (strcmp(message, "O04") == 0) {
        // El proceso termino sin clasificacion util.
        enterError();
      }
      break;

    case NG_HOLD:
      // Compatibilidad con el flujo actual: el operador puede resolver el
      // rechazo y 22X enviar B01 sin una nueva orden CAP desde el PLC.
      if (strcmp(message, "B01") == 0) {
        startPass();
      } else if (strcmp(message, "B02") == 0) {
        digitalWrite(PIN_RED, HIGH);
      }
      break;

    default:
      break;
  }
}

void readMekSerial() {
  while (mekSerial.available() > 0) {
    char received = (char)mekSerial.read();

    if (received == '\r') {
      if (rxLength > 0) {
        rxMessage[rxLength] = '\0';
        handleMekMessage(rxMessage);
        rxLength = 0;
      }
    } else if (received != '\n' && received >= 0x20) {
      // Se descarta una trama anormalmente larga para evitar desbordamientos.
      if (rxLength < sizeof(rxMessage) - 1) {
        rxMessage[rxLength++] = received;
      } else {
        rxLength = 0;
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
  allOutputsOff();

  // Si el Ardbox se reinicia durante una solicitud Y3 activa, se trata como
  // una solicitud nueva en la primera vuelta, igual que el programa actual.
  previousRequest = false;
}

void loop() {
  readMekSerial();

  const bool requestActive = (digitalRead(PIN_PLC_REQUEST) == HIGH);
  const bool requestRisingEdge = requestActive && !previousRequest;
  previousRequest = requestActive;

  switch (state) {
    case WAIT_FOR_REQUEST:
      if (requestRisingEdge) {
        setState(CAP_DELAY);
      }
      break;

    case CAP_DELAY:
      if (elapsed(CAP_DELAY_MS)) {
        sendCapture();
      }
      break;

    case WAIT_FOR_RUN:
      if (elapsed(CAP_ACCEPT_MS)) {
        enterError();
      }
      break;

    case INSPECTING:
      if (elapsed(INSPECTION_LIMIT_MS)) {
        enterError();
      }
      break;

    case PASS_PULSE:
      if (elapsed(PASS_PULSE_MS)) {
        digitalWrite(PIN_PASS, LOW);
        digitalWrite(PIN_GREEN, LOW);
        setState(EXIT_DELAY);
      }
      break;

    case EXIT_DELAY:
      if (elapsed(EXIT_DELAY_MS)) {
        setState(WAIT_FOR_REQUEST_RELEASE);
      }
      break;

    case ERROR_HOLD:
      // No se rearma mientras Y3 siga activo: evita CAP duplicados.
      if (!requestActive) {
        allOutputsOff();
        setState(WAIT_FOR_REQUEST);
      }
      break;

    case WAIT_FOR_REQUEST_RELEASE:
      if (!requestActive) {
        allOutputsOff();
        setState(WAIT_FOR_REQUEST);
      }
      break;

    case WAIT_FOR_RESULT:
    case NG_HOLD:
      // Los mensajes de 22X se procesan en readMekSerial(). No hay espera
      // bloqueante porque la clasificacion puede requerir al operador.
      break;
  }
}
