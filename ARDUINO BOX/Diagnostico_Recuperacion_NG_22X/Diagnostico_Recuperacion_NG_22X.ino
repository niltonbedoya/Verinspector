/*
  Diagnostico pasivo de la recuperacion NG de VeriSpector 22X.

  No envia CAP y no configura ni acciona rele, baliza o señal del PLC.
  Solo muestra por el Monitor Serie los bytes recibidos desde 22X.

  Conexion TTL a 5 V:
    TXD del adaptador -> MISO / pin 14 del Ardbox
    RXD del adaptador -> SCK  / pin 15 del Ardbox
    GND comun

  Abrir el Monitor Serie a 115200 baudios. Iniciar manualmente en 22X una
  inspeccion NG y, despues, la accion de recuperacion habitual. Copiar todas
  las lineas RX HEX y RX TEXTO.
*/

#include <SoftwareSerial.h>

SoftwareSerial mekSerial(14, 15); // RX: MISO, TX: SCK sin transmisiones.

const unsigned long DEBUG_BAUDS = 115200UL;
const unsigned long MEK_BAUDS = 19200UL;

byte receivedFrame[64];
uint8_t receivedLength = 0;

void printHexByte(byte value) {
  if (value < 0x10) {
    Serial.print('0');
  }
  Serial.print(value, HEX);
}

void showFrame(byte terminator) {
  Serial.print(F("RX HEX: "));
  for (uint8_t index = 0; index < receivedLength; ++index) {
    printHexByte(receivedFrame[index]);
    Serial.print(' ');
  }
  printHexByte(terminator);
  Serial.println();

  Serial.print(F("RX TEXTO: "));
  for (uint8_t index = 0; index < receivedLength; ++index) {
    const byte value = receivedFrame[index];
    if (value >= 0x20 && value <= 0x7E) {
      Serial.write(value);
    } else {
      Serial.print('.');
    }
  }
  Serial.println();
  Serial.println();
}

void readMekSerial() {
  while (mekSerial.available() > 0) {
    const byte received = (byte)mekSerial.read();

    if (received == '\r' || received == '\n') {
      // En CR+LF se muestra solo una trama; tras CR el buffer queda vacio.
      if (receivedLength > 0) {
        showFrame(received);
        receivedLength = 0;
      }
    } else if (receivedLength < sizeof(receivedFrame)) {
      receivedFrame[receivedLength++] = received;
    } else {
      Serial.println(F("RX: trama superior a 64 bytes; captura reiniciada."));
      receivedLength = 0;
    }
  }
}

void setup() {
  Serial.begin(DEBUG_BAUDS);
  mekSerial.begin(MEK_BAUDS);

  Serial.println();
  Serial.println(F("Diagnostico de recuperacion NG preparado."));
  Serial.println(F("Sin CAP y sin salidas de maquina."));
  Serial.println(F("Ejecute NG y despues la recuperacion desde 22X."));
  Serial.println();
}

void loop() {
  readMekSerial();
}
