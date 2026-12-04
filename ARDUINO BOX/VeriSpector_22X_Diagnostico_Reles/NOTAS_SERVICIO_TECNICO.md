# Notas para el manual de servicio técnico

## Alcance

Estas notas registran las pruebas comunicadas por el usuario para el programa `VeriSpector_22X_Diagnostico_Reles.ino`, sin integrar la tira LED. Son material para el futuro manual de servicio; no sustituyen los procedimientos de seguridad de la máquina.

**Aclaración de la prueba con USB desconectado:** el usuario corrigió una identificación inicial: el indicador que se activó fue **I0.1**, la entrada de solicitud del PLC, no el relé R1. Confirmó que **R1 y X6 permanecieron desactivados durante toda la prueba**.

## Arranque y recuperación de la comunicación con 22X

**El convertidor USB debe estar conectado al Mac antes de iniciar el software 22X.** En la prueba, al desconectar el USB se perdió la comunicación y reconectarlo por sí solo no la recuperó: fue necesario reiniciar 22X con el convertidor conectado.

Si se pierde la comunicación:

1. Detener el conveyor y asegurar la zona. La PCB debe permanecer retenida; no forzar PASS.
2. Cerrar el software 22X. Con los equipos en condiciones seguras y las alimentaciones desconectadas, volver a conectar el USB del convertidor al Mac y comprobar las conexiones antes de energizar.
3. Iniciar 22X con el convertidor ya conectado y seleccionar el puerto correspondiente si fuera necesario. El operario debe iniciar la inspección de la forma habitual en 22X.
4. El programa del Ardbox permanece en `ERROR_HOLD` tras un timeout: reiniciar 22X por sí solo no rearma el Ardbox. Aplicar el procedimiento seguro de reinicio del Ardbox con el conveyor detenido, la PCB controlada y la entrada de solicitud inactiva. No reiniciar con una PCB en posición sin un procedimiento de máquina validado.
5. Antes de volver a producción, verificar con una PCB de prueba la captura automática, el resultado y la retención/liberación esperada.

## Señalización de resultados

| Situación | R1 / PASS | R4 / verde | R5 / rojo |
|---|---|---|---|
| GOOD válido (`B01`) | Activado aproximadamente 5 s | Activado aproximadamente 5 s | Apagado |
| NG (`B02`) | Desactivado; placa retenida | Apagado | Encendido |
| Estado de error, por ejemplo timeout sin respuesta | Desactivado | Encendido | Encendido |

R4 y R5 simultáneos indican **estado de error**, que puede deberse a falta de respuesta u otras tramas incoherentes; no identifica por sí solo la causa. `O05` puede aparecer en una secuencia NG real antes de `B02`; no debe interpretarse por sí solo como prueba de desconexión USB.

## Pruebas registradas

Resultados comunicados por el usuario:

1. Captura automática y GOOD: placa liberada y luz verde.
2. Siguiente captura y NG: placa retenida y luz roja.
3. Inspección manual posterior con GOOD: placa liberada y luz verde.
4. USB del convertidor desconectado: la placa llegó al sensor y se activó el indicador de entrada **I0.1**; no se tomó la foto y, aproximadamente 20 segundos después, verde y rojo se encendieron simultáneamente. El usuario confirmó que **R1 y X6 permanecieron desactivados durante toda la prueba**.

El usuario indicó que, tras desconectar el USB, fue necesario reiniciar el software para recuperar la comunicación. Se debe conservar el programa anterior como respaldo hasta decidir expresamente su retirada.
