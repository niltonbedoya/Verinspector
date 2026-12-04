# Conveyor y señalización SK9822 — versión de prueba

Esta variante combina la lógica de `VeriSpector_22X_Controlado_O05` con la tira SK9822 de 69 LED. No sustituye el programa operativo hasta completar las pruebas en máquina.

| Situación | Indicación en la tira |
|---|---|
| Arranque o espera inicial | Amarillo fijo |
| Envío de CAP o resultado GOOD válido | Verde secuencial: 7 encendidos y 7 apagados, paso de 55 ms |
| O05, NG o error de comunicación | Rojo intermitente, alternando cada 500 ms |
| 90 segundos desde la última activación del rojo | Amarillo fijo, sin modificar el bloqueo de la placa |

La luz verde continúa después de GOOD hasta un nuevo evento. Tras NG, una recuperación con B01 aceptado activa verde. El temporizador de iluminación no activa PASS, no rearma el PLC ni elimina `NG_HOLD` o `ERROR_HOLD`.

## Conexiones y configuración

Las conexiones y componentes se describen en `../Prototipo_Luces_LED_SK9822/DOCUMENTACION.md` y `../Prototipo_Luces_LED_SK9822/montaje_placa_corregido_v2.md`. La tira usa DATA pin 16 y CLOCK pin 2; 22X conserva RX 14 y TX 15. Verificar el selector del pin 2 y su disponibilidad antes de conectar. Usar alimentación externa de 5 V con GND común conforme a la documentación del prototipo.

Placa de compilación: **Ardbox Relay HF+ w/ HW RS-232**. La compilación no valida el cableado ni la compatibilidad temporal en máquina.

## Prueba antes de producción

Con el conveyor en estado seguro y una PCB de prueba, verificar amarillo al arranque; CAP y verde; GOOD con pulso R1 de 5 s; NG sin PASS con rojo durante 90 s; y recuperación manual GOOD. Comprobar también timeout, trama inesperada, desconexión de 22X y que no se pierden mensajes a 19200 baudios mientras la animación está activa. Registrar las señales y conservar el programa original para restaurarlo. No modificar el PLC durante esta primera prueba.
