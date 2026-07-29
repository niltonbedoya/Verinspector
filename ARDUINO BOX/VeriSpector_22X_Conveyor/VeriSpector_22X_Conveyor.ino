/*
  VeriSpector 22X - Interface de inspeccion para conveyor

  Funcion:
  El PLC Panasonic solicita la inspeccion de una PCB mediante la salida Y3.
  El Ardbox solicita una captura a VeriSpector 22X y solo activa la senal PASS
  cuando recibe un resultado OK.

  Puesta en marcha del equipo:
  1. Cargar el programa de inspeccion en VeriSpector 22X.
  2. El operario pulsa el boton Start en el teclado de VeriSpector 22X.
  3. El conveyor puede entregar PCBs para su inspeccion.

  Conexion TTL a 5 V entre el Mac y el Ardbox:
    Adaptador USB-TTL TXD -> Ardbox MISO, pin 14 (recepcion)
    Adaptador USB-TTL RXD -> Ardbox SCK,  pin 15 (transmision)
    Adaptador USB-TTL GND -> Ardbox GND
    No conectar el pin VCC del adaptador.

  Comunicacion con VeriSpector 22X:
    19200 baudios, 8 datos, sin paridad, 1 bit de parada y sin control de flujo.
    Los mensajes terminan con retorno de carro (CR, 0x0D).
*/

#include <SoftwareSerial.h>
#include <string.h>

// Puerto TTL conectado al adaptador USB-TTL del Mac.
SoftwareSerial mekSerial(14, 15); // RX: MISO, TX: SCK

// Señales fisicas del Ardbox.
const uint8_t PIN_PLC_REQUEST = I0_1; // Entrada desde Y3 del PLC.
const uint8_t PIN_PASS        = R1;   // Rele que entrega PASS a X6 del PLC.
const uint8_t PIN_GREEN       = R4;   // Baliza verde: PCB aceptada.
const uint8_t PIN_RED         = R5;   // Baliza roja: PCB rechazada o incidencia.

// Tiempos de proceso. Ajustar solamente tras una prueba acordada en maquina.
const unsigned long CAP_DELAY_MS        = 1000UL;
const unsigned long CAP_ACCEPT_MS       = 3000UL;
const unsigned long INSPECTION_LIMIT_MS = 18000UL;
const unsigned long PASS_PULSE_MS       = 5000UL;
const unsigned long EXIT_DELAY_MS       = 1000UL;

// Comando 22X: DC4 + "CAP" + CR. Solicita capturar la PCB presente.
const byte CAP_COMMAND[] = { 0x14, 'C', 'A', 'P', 0x0D };

/*
  Estados del ciclo:
  - Espera de PCB: no hay solicitud del PLC.
  - Espera de inicio: se ha detectado Y3 y se aplica un retardo corto.
  - Espera de ejecucion: se ha enviado CAP y se espera O06 de 22X.
  - Inspeccion: 22X esta capturando y evaluando la PCB.
  - Espera de resultado: se espera B01 (OK) o B02 (NG).
  - NG: el conveyor permanece detenido. El operario reinicia el ciclo desde 22X.
  - PASS: se mantiene el rele R1 para que el PLC permita avanzar la PCB.
  - Incidencia: 22X no ha respondido correctamente. No se entrega PASS.
*/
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

// Los mensajes definidos por 22X son cortos. El limite evita usar memoria dinamica.
char rxMessage[12];
uint8_t rxLength = 0;

bool elapsed(unsigned long duration) {
  return (unsigned long)(millis() - stateStartedAt) >= duration;
}

void setState(CycleState newState) {
  state = newState;
  stateStartedAt = millis();
}

void turnOffOutputs() {
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, LOW);
}

// Una incidencia mantiene la PCB retenida y enciende la baliza roja.
void enterErrorState() {
  digitalWrite(PIN_PASS, LOW);
  digitalWrite(PIN_GREEN, LOW);
  digitalWrite(PIN_RED, HIGH);
  setState(ERROR_HOLD);
}

// B01 es el unico mensaje que autoriza la senal PASS hacia el PLC.
void startPassPulse() {
  digitalWrite(PIN_RED, LOW);
  digitalWrite(PIN_PASS, HIGH);
  digitalWrite(PIN_GREEN, HIGH);
  setState(PASS_PULSE);
}

void sendCaptureCommand() {
  mekSerial.write(CAP_COMMAND, sizeof(CAP_COMMAND));
  setState(WAIT_FOR_RUN);
}

/*
  Trata los mensajes recibidos de 22X.

  O06  : 22X ha aceptado la captura y esta trabajando.
  O-06 : ha terminado la captura; 22X clasifica el resultado.
  B01  : PCB correcta; se permite avanzar.
  B02  : PCB rechazada; se detiene el conveyor.
  O04  : 22X esta preparado o se ha cancelado el ciclo actual.
  O05  : aviso o error de 22X.
*/
void handleMekMessage(const char *message) {
  // Un error tiene prioridad en cualquier fase y nunca puede generar PASS.
  if (strcmp(message, "O05") == 0) {
    enterErrorState();
    return;
  }

  switch (state) {
    case WAIT_FOR_RUN:
      if (strcmp(message, "O06") == 0) {
        setState(INSPECTING);
      } else if (strcmp(message, "O04") == 0) {
        // La captura no ha comenzado; comprobar 22X antes de volver a intentar.
        enterErrorState();
      }
      break;

    case INSPECTING:
      if (strcmp(message, "O-06") == 0) {
        setState(WAIT_FOR_RESULT);
      } else if (strcmp(message, "O04") == 0) {
        // El ciclo ha terminado sin una clasificacion valida.
        enterErrorState();
      }
      break;

    case WAIT_FOR_RESULT:
      if (strcmp(message, "B01") == 0) {
        startPassPulse();
      } else if (strcmp(message, "B02") == 0) {
        digitalWrite(PIN_GREEN, LOW);
        digitalWrite(PIN_RED, HIGH);
        setState(NG_HOLD);
      } else if (strcmp(message, "O04") == 0) {
        // No se ha recibido una clasificacion OK o NG.
        enterErrorState();
      }
      break;

    case NG_HOLD:
      /*
        Tras un NG, el operario actua desde el teclado de 22X para reiniciar
        el ciclo. El Ardbox no envia una segunda orden CAP por si mismo y
        mantiene el conveyor detenido hasta recibir B01.
      */
      if (strcmp(message, "B01") == 0) {
        startPassPulse();
      } else if (strcmp(message, "B02") == 0) {
        digitalWrite(PIN_RED, HIGH);
      }
      break;

    default:
      // Los estados de espera no requieren accion ante mensajes de estado.
      break;
  }
}

/*
  Lee caracteres sin detener el programa. Cada mensaje se procesa al recibir CR.
  Se ignora LF para admitir terminales que envian CR+LF durante pruebas.
*/
void readMekSerial() {
  while (mekSerial.available() > 0) {
    const char received = (char)mekSerial.read();

    if (received == '\r') {
      if (rxLength > 0) {
        rxMessage[rxLength] = '\0';
        handleMekMessage(rxMessage);
        rxLength = 0;
      }
    } else if (received != '\n' && received >= 0x20) {
      if (rxLength < sizeof(rxMessage) - 1) {
        rxMessage[rxLength++] = received;
      } else {
        // Una trama demasiado larga no se interpreta como orden de proceso.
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
  turnOffOutputs();

  /*
    Si el Ardbox se enciende con Y3 ya activo, la primera lectura se trata
    como una solicitud de inspeccion para no dejar una PCB sin atender.
  */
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
        sendCaptureCommand();
      }
      break;

    case WAIT_FOR_RUN:
      if (elapsed(CAP_ACCEPT_MS)) {
        // 22X no ha confirmado el inicio de la captura.
        enterErrorState();
      }
      break;

    case INSPECTING:
      if (elapsed(INSPECTION_LIMIT_MS)) {
        // El tiempo maximo documentado de inspeccion se ha excedido.
        enterErrorState();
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
      /*
        La baliza roja permanece encendida. El ciclo solo se rearma cuando
        Y3 deja de estar activo; asi no se repite una captura sobre la misma PCB.
      */
      if (!requestActive) {
        turnOffOutputs();
        setState(WAIT_FOR_REQUEST);
      }
      break;

    case WAIT_FOR_REQUEST_RELEASE:
      // Espera el final de Y3 antes de admitir la siguiente PCB.
      if (!requestActive) {
        turnOffOutputs();
        setState(WAIT_FOR_REQUEST);
      }
      break;

    case WAIT_FOR_RESULT:
    case NG_HOLD:
      /*
        No se usa un tiempo limite en esta fase: la clasificacion y la accion
        del operario en 22X pueden requerir tiempo. Los mensajes se atienden
        continuamente en readMekSerial().
      */
      break;
  }
}
