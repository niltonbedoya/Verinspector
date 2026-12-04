//@AB Electronic 2024 DELTA
String valor;
String comienzo;
#include <SoftwareSerial.h>
SoftwareSerial mySerial(14, 15); // RX (MISO), TX (SCK)

void setup(){
  mySerial.begin(19200);
  pinMode(R2,OUTPUT); //Liberar stopper antes Verispector
  pinMode(R4,OUTPUT); // Relé de OK
  pinMode(R5,OUTPUT); // Relé de NOK
  pinMode(I0_1,INPUT); // Sensor presencia placa
}
 
void loop(){
 byte message[5] = {0x14, 0x43, 0x41, 0x50, 0x0D};
 do {  //espera hasta que reciba info del 22X
    delay(100);
  } while (mySerial.available() == 0);
 do{
   comienzo = mySerial.readStringUntil('\n'); //Leemos hasta encontrar un RC
   comienzo = comienzo.substring(comienzo.length()-5, comienzo.length()-1); //Cogemos los 4 ultimos caracteres
  }while (comienzo != "O-04");
 digitalWrite(R2, HIGH); //Activación señal paso a inspeccion
 delay(5000);
 digitalWrite(R2, LOW); //DesActivación señal paso a inspeccion
 while (digitalRead(I0_1) == HIGH) { //Esperamos sensor
 delay(1000); //delay para evitar falsos disparos
 mySerial.write(message, 5); //Envío comando Start 
 
  inicio:
  
  do{
   valor = mySerial.readStringUntil('\n'); //Leemos hasta encontrar RC
   valor = valor.substring(valor.length()-4, valor.length()-1); //Cogemos los 3 ultimos caracteres
  }while (valor != "B01" && valor != "B02");
  
  if (valor == "B01") {  //Valor recibido VeriSpector OK
      digitalWrite(R4, HIGH); //Activación paso OK
      delay(5000); //1 seg Rele activado
      digitalWrite(R4, LOW); 
      valor = "0";
    } //B01
    
  if (valor == "B02") {
      valor = "0";
      digitalWrite(R5, HIGH); //Activación paso a NOK
      delay(5000); //1 seg Rele activado
      digitalWrite(R5, LOW); 
        } //B02
  } //While Principal
 
 } //loop
   

  
