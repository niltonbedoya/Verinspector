# Instrucciones de trabajo: Conveyor - Ardbox - VeriSpector 22X

## Regla principal

Este proyecto controla una maquina industrial. Antes de modificar cualquier fichero de
Arduino, PLC o configuracion de maquina, hay que:

1. Analizar primero y explicar el cambio propuesto, su impacto y como se validara.
2. Pedir confirmacion explicita al usuario.
3. Esperar dicha confirmacion antes de escribir, cargar o sustituir codigo.

Una peticion de analisis, revision o explicacion no autoriza cambios. Nunca cargar
programas al Ardbox, PLC Panasonic o PC de 22X sin una autorizacion expresa y un plan
de prueba seguro. Conservar siempre los programas originales y crear versiones nuevas
para las pruebas.

## Documentacion que debe leerse antes de proponer cambios

Revisar la documentacion relevante completa antes de actuar. La lista actual es:

- `Ardbox_Family_User_Guide.pdf`
- `Generic Hybrid Conveyor (heavy-duty) with Auto-Width.pdf`
- `VeriSpectorInstallationManualE new.pdf`
- `VeriSpector_GPIO_ENv20250410.pdf`
- `22X_GPIO_IOtiming_diagram_ENv20251030.pdf`
- `Version 2 ARDUINO MEK.pdf`
- `USB to rs232.jpg` y `USB to rs232 especificaciones.jpg`
- `Originalfp.pdf` y `VerVerisnpectorfp.pdf`
- Los proyectos PLC `CONVEYOR\Original.fp` y `CONVEYOR\VerVerisnpector.fp`
- El codigo Arduino vigente dentro de `ARDUINO BOX\`.

Si llega una nueva version de un manual, tiene prioridad sobre la anterior. No deducir
un protocolo ni una asignacion de pines si puede verificarse en estos documentos.

## Arquitectura conocida

- Conveyor: PLC Panasonic FP0R-C16T.
- Ardbox: Industrial Shields Ardbox Relay HF+ (modelo IS.AB20REL.HF+).
- 22X: software MEK/Marantz VeriSpector ejecutado en el Mac.
- Enlace Mac-Ardbox: convertidor Waveshare USB a RS232/485/TTL, usado por TTL a 5 V.
- Conexion TTL usada: TXD del convertidor a MISO/pin 14 del Ardbox (RX software),
  RXD a SCK/pin 15 (TX software), y GND comun. No conectar VCC.
- Protocolo 22X: 19200 baudios, 8N1, sin control de flujo y mensajes terminados en CR.

## Flujo de trabajo actual de la maquina

1. El operario carga el programa de 22X y pulsa desde el teclado el boton de inicio
   de inspeccion. El Arduino no debe asumir que puede iniciar 22X por si mismo.
2. Cuando una PCB llega a inspeccion, el PLC entrega Y3 al Ardbox por I0.1.
3. El Ardbox solicita una captura a 22X con `DC4 CAP CR`.
4. 22X comunica su estado y el resultado por TTL: `O06`, `O-06`, `B01`, `B02`,
   `O04` u `O05`.
5. Solo un resultado valido `B01` puede activar R1 hacia X6 (PASS) del PLC y permitir
   que la PCB continue.
6. Ante `B02` (NG), la maquina se detiene y se enciende la senal roja. El operario
   reinicia el ciclo desde el boton de teclado de 22X. Todavia debe verificarse con una
   traza real cual es el mensaje TTL exacto que genera esa accion y cuando se libera
   la PCB. No suponer que equivale a `B01`.
7. Ante `O04`, `O05`, ausencia de respuesta o mensaje desconocido, no liberar la PCB.
   Señalizar la incidencia y solicitar criterio al usuario antes de definir un reinicio.

## Criterios obligatorios para cambios de Arduino

- Mantener el programa actual intacto; las alternativas se guardan en una carpeta o
  fichero nuevo con un nombre claro.
- No usar esperas bloqueantes ni `String` dinamico en el ciclo de produccion.
- Leer tramas por CR y tolerar LF adicional sin depender de tiempos de espera.
- Enviar una sola orden CAP por solicitud Y3; evitar reintentos automaticos sobre la
  misma PCB sin una decision de proceso documentada.
- Configurar explicitamente todos los pines de salida utilizados.
- Tratar `O05`, tramas incompletas y tiempos excedidos como fallo seguro: nunca PASS.
- No cambiar la duracion del pulso R1/X6 ni la logica de NG sin confirmacion y prueba.

## Criterios obligatorios para cambios de PLC

- Comparar primero el proyecto de trabajo con `Original.fp` y documentar cada red
  modificada.
- No modificar PLC y Arduino en la misma prueba inicial.
- No cambiar entradas/salidas fisicas, temporizadores, seguridades, paros de emergencia
  ni logica de movimiento sin confirmar el cableado y el efecto con el usuario.
- Antes de descargar al PLC: hacer copia exportada con fecha, comprobar que el conveyor
  esta en un estado seguro y acordar un plan de retorno al programa anterior.

## Validacion requerida

Antes de produccion, probar con una PCB de prueba o sin producto y registrar la secuencia
exacta de Y3, CAP, O06, O-06, B01/B02, R1/X6 y balizas. Validar como minimo: arranque de
turno, PCB OK, PCB NG, reinicio con el boton de 22X, 22X no iniciado, error O05,
desconexion del convertidor y reinicio del Ardbox.
