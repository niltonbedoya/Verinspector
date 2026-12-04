# Prototipo: tira LED de estado SK9822

## Alcance y seguridad

Este directorio contiene una **variante de prueba**. No sustituye el programa
operativo de `VeriSpector_22X_Controlado_O05`. No modifica PLC, salidas de
movimiento, la orden CAP, el pulso R1/X6 ni los criterios de PASS.

No cargar el prototipo en la Ardbox hasta completar el plan de prueba de este
documento con el conveyor en estado seguro y una PCB de prueba o sin producto.

## Comportamiento acordado

| Situacion | Tira LED de 1 m |
|---|---|
| Arranque, espera o programacion | Amarillo fijo |
| Se envia `DC4 CAP CR` a 22X | Verde secuencial de izquierda a derecha |
| GOOD (`B01`) | Mantiene verde secuencial |
| NG (`B02`), `O05`, timeout o mensaje desconocido | Rojo parpadeante durante 90 s |
| Transcurren 90 s sin recuperacion | Amarillo fijo |
| `B01` valido de recuperacion desde `NG_HOLD` | Verde secuencial |

El temporizador de 90 s es **solo visual**. Nunca activa R1/X6, no libera la
PCB, no borra el estado `NG_HOLD`/`ERROR_HOLD` y no reintenta CAP.

`Y6` no interviene: se ha confirmado que indica conveyor libre para recibir
otra PCB y se desactiva durante una inspeccion; no representa AUTO estable.

## Cableado de la tira SK9822 / APA102 compatible

La tira debe ser de **5 V, DATA y CLOCK separados**. Conectar DATA y CLOCK
unicamente al extremo marcado como entrada (`DIN`/`DI`, `CIN`/`CI`, flechas
hacia el interior de la tira). La alimentacion de 5 V y GND se inyecta en los
dos extremos de la tira.

```text
Ardbox pin 16 (MOSI) -- 330 ohm --+-- DIN / DATA de la tira
                                  |
                                10 k ohm
                                  |
GND comun ------------------------+

Ardbox pin 2 --------- 330 ohm --+-- CIN / CLOCK de la tira
                                  |
                                10 k ohm
                                  |
GND comun ------------------------+

Fuente 5 V (+) ---- fusible 5 A ----+---- +5 V inicio de tira
                                    |
                                    +---- +5 V final de tira

Fuente 5 V (-) ---------------------+---- GND inicio de tira
                                    |
                                    +---- GND final de tira
                                    |
                                    +---- GND de Ardbox (un unico punto)

Condensador electrolitico 1000 uF / >=10 V:
entre +5 V y GND, cerca de la entrada de la tira.
```

No conectar la alimentacion de 5 V al PLC, a una salida de relé de la Ardbox,
ni al VCC del conversor TTL. DATA y CLOCK no se conectan al extremo final de
la tira.

## Configuracion antes de compilar

En `Prototipo_Luces_LED_SK9822.ino`, ajustar `LED_COUNT` al numero real de
LEDs de la tira: `60` para 1 m / 60 LED por metro o `144` para 1 m / 144 LED
por metro. El programa arranca con brillo bajo para limitar consumo y facilitar
la prueba inicial.

Los pines de comunicaciones existentes no cambian:

| Funcion | Pin Ardbox |
|---|---:|
| PLC Y3, solicitud de inspeccion | I0.1 |
| PASS al PLC X6 | R1 |
| RX desde 22X TTL | 14 (MISO) |
| TX hacia 22X TTL | 15 (SCK) |
| DATA tira LED | 16 (MOSI) |
| CLOCK tira LED | 2 |

Verificar que el selector físico de la Ardbox expone el **pin 2** y que no se
usa como `I0.0` en el montaje actual.

## Plan de prueba seguro

1. Con alimentación desconectada, revisar continuidad, polaridad, resistencias
   de 330 ohm, pull-down de 10 k y condensador. Confirmar que DATA/CLOCK van al
   extremo de entrada de la tira.
2. Alimentar solamente la fuente de 5 V y la Ardbox, sin PLC/22X. Verificar
   que la tira arranca en amarillo y que no se calientan cables, tira o fuente.
3. Con conveyor seguro y sin PCB, cargar este archivo como **programa de
   prueba**, conservando el programa operativo original. Verificar que R1 no
   se activa al arrancar.
4. Registrar la secuencia `Y3 -> CAP -> O06/O-06 -> B01`: la tira debe pasar a
   verde al enviar CAP, R1 debe conservar exactamente su pulso de 5 s y la tira
   debe continuar verde cuando termine el ciclo.
5. Registrar `Y3 -> CAP -> O05/O-05 -> O-06 -> O04 -> B02`: R1 nunca debe
   activarse; rojo durante 90 s y amarillo después, manteniendo la PCB retenida.
6. Validar recuperación manual con el mensaje TTL real: un `B01` aceptado por
   el programa debe devolver verde y aplicar el pulso R1 ya existente.
7. Probar 22X no iniciado, timeout de 20 s, mensaje desconocido y desconexión
   del conversor. En todos ellos: sin PASS, rojo 90 s y después amarillo.
8. Si hay cualquier discrepancia, restaurar inmediatamente el programa
   operativo sin tocar PLC ni cableado de seguridad.

## Limitaciones conocidas

- La recuperación desde `ERROR_HOLD` se mantiene tal como estaba definida en
  el programa operativo: requiere procedimiento de máquina; la tira no añade
  ninguna liberación.
- La prueba debe observar que los refrescos de la tira no degradan la recepción
  TTL a 19200 baudios. SK9822 lleva reloj y el código no deshabilita
  interrupciones, pero esta comprobación es obligatoria antes de producción.
