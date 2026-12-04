/*
  DELTA - Borrador de integración QR, SIN FUNCION DE PRODUCCION.

  NO CARGAR EN EL ARDBOX NI CONECTAR A LA MAQUINA.
  Este archivo prepara la lectura de I0.1 y de mensajes de 22X, pero NO
  solicita capturas ni activa las salidas de clasificación R4 y R5.

  El lector QR está conectado al Mac, no al Ardbox. Un mensaje O-04 puede
  indicar una carga de programa, pero por sí solo no identifica el QR ni
  demuestra que corresponde a la placa presente. Antes de completar el
  flujo se necesita una señal de identificación asociada a cada placa y
  verificar el comportamiento de 22X con modelos repetidos y diferentes.

  R4 y R5 son las salidas de clasificación de Delta, no balizas. El estado
  LOW del programa no demuestra, sin comprobar el cableado, que una ruta
  física sea segura. R2 no se configura ni se acciona en este borrador.
*/

#include <SoftwareSerial.h>
#include <string.h>

// Misma conexión TTL que el programa Delta existente; verificar in situ.
SoftwareSerial enlace22X(14, 15); // RX: MISO, TX: SCK

const uint8_t PIN_PLACA = I0_1;
const uint8_t PIN_RUTA_GOOD = R4;
const uint8_t PIN_RUTA_NG = R5;
const unsigned long MARGEN_CARGA_MS = 5000UL;

enum EstadoBorrador {
  ESPERA_PLACA,
  PLACA_PRESENTE_SIN_VALIDACION
};

volatile EstadoBorrador estado = ESPERA_PLACA;
bool placaAnterior = false;

// Información observada, no confirmación de lectura ni permiso de proceso.
volatile bool observadoO04 = false;
volatile bool observadoOMenos04 = false;
volatile bool margenDesdeOMenos04Cumplido = false;
volatile bool observadoB01 = false;
volatile bool observadoB02 = false;
volatile unsigned long instanteOMenos04 = 0;

char trama[24];
uint8_t longitudTrama = 0;
bool descartandoTrama = false;

void registrarTrama(const char *mensaje) {
  // Los estados de 22X no incluyen aquí el contenido ni identidad del QR.
  // Incluso una lectura posterior al sensor puede pertenecer a otra placa.
  if (strcmp(mensaje, "O04") == 0) {
    observadoO04 = true;
  } else if (strcmp(mensaje, "O-04") == 0) {
    observadoOMenos04 = true;
    instanteOMenos04 = millis();
    margenDesdeOMenos04Cumplido = false;
  } else if (strcmp(mensaje, "B01") == 0) {
    observadoB01 = true;
  } else if (strcmp(mensaje, "B02") == 0) {
    observadoB02 = true;
  }
  // Mensajes desconocidos no producen ninguna acción de máquina.
}

void leer22X() {
  // Limitar el trabajo por vuelta incluso si llegan datos sin interrupción.
  uint8_t procesados = 0;
  while (enlace22X.available() > 0 && procesados < 32) {
    const char dato = (char)enlace22X.read();
    ++procesados;
    if (dato == '\r' || dato == '\n') {
      if (!descartandoTrama && longitudTrama > 0) {
        trama[longitudTrama] = '\0';
        registrarTrama(trama);
      }
      longitudTrama = 0;
      descartandoTrama = false;
    } else if (!descartandoTrama) {
      if (longitudTrama < sizeof(trama) - 1) {
        trama[longitudTrama++] = dato;
      } else {
        // Descartar la trama completa hasta su terminador; no usar su cola.
        longitudTrama = 0;
        descartandoTrama = true;
      }
    }
  }
}

void setup() {
  // Preseleccionar LOW antes de configurar los pines como salida.
  // Comprobar físicamente el estado real de contactos y rutas antes de usar.
  digitalWrite(PIN_RUTA_GOOD, LOW);
  digitalWrite(PIN_RUTA_NG, LOW);
  pinMode(PIN_RUTA_GOOD, OUTPUT);
  pinMode(PIN_RUTA_NG, OUTPUT);
  pinMode(PIN_PLACA, INPUT);
  enlace22X.begin(19200);
}

void loop() {
  leer22X();

  // HIGH se conserva como hipótesis del programa original, pendiente de
  // confirmar en el sensor y PLC de esta instalación.
  const bool placaPresente = (digitalRead(PIN_PLACA) == HIGH);
  if (placaPresente && !placaAnterior) {
    estado = PLACA_PRESENTE_SIN_VALIDACION;
  } else if (!placaPresente && placaAnterior) {
    estado = ESPERA_PLACA;
  }
  placaAnterior = placaPresente;

  // Referencia temporal informativa exclusivamente: no autoriza captura.
  if (observadoOMenos04 && !margenDesdeOMenos04Cumplido &&
      (unsigned long)(millis() - instanteOMenos04) >= MARGEN_CARGA_MS) {
    margenDesdeOMenos04Cumplido = true;
  }

  // Independientemente de estado, lecturas o temporizador:
  // NO se transmite CAP y NO se activa R4 ni R5 en este borrador.
}
