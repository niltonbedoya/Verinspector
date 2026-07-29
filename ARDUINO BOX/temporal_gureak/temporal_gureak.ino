//@AB Electronic 2023 con comando Start
String valor;
#include <SoftwareSerial.h>
SoftwareSerial mySerial(14, 15); // RX (MISO), TX (SCK)

void setup(){
  mySerial.begin(19200);
  pinMode(R1,OUTPUT); //Relé botón de PASS
  pinMode(R4,OUTPUT); // Relé de Baliza Verde
  pinMode(I0_1,INPUT); // Sensor presencia placa
}
 
void loop(){
 byte message[5] = {0x14, 0x43, 0x41, 0x50, 0x0D};
 while (digitalRead(I0_1) == HIGH) { //Leemos del Y3 del PLC whitt
  delay(1000); //delay para evitar falsos disparos
 mySerial.write(message, 5); //Envío comando Start 
  do {  //espera hasta que reciba info del 22X
    delay(100);
  } while (mySerial.available() == 0);
  
  inicio:
  
  do{
   valor = mySerial.readStringUntil('\n'); //Leemos hasta encontrar RC
   valor = valor.substring(valor.length()-4, valor.length()-1); //Cogemos los 3 ultimos caracteres
  }while (valor != "B01" && valor != "B02");
  
  if (valor == "B01") {  //Valor recibido VeriSpector OK
      digitalWrite(R4, HIGH); //Paso a tarjetas buenas
      delay(5000); //1 seg Rele activado
      digitalWrite(R4, LOW); //Tarjeta saliendo
      delay(1000); //1 seg Espera PCB salga completamente
      
      valor = "0";
    } //B01
    
  if (valor == "B02") {
      valor = "0";
      digitalWrite(R5, HIGH); //Tarjeta NG
      delay(5000); //1 seg Rele activado
      digitalWrite(R5, LOW); //Tarjeta saliendo
      delay(1000); //1 seg Espera PCB salga completamente
      goto inicio;
        } //B02
  } //While Principal
  
 } //loop
   

  
