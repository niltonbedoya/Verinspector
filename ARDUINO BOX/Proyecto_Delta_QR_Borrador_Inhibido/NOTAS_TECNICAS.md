# Delta — borrador QR inhibido

**NO CARGAR / NO OPERATIVO.** Esta revisión es una base para preparar el
trabajo, no una versión de máquina. No envía `CAP` ni activa R4 o R5; R2 no
se configura ni se acciona. Ninguna variable o tiempo observado autoriza
captura o clasificación. El estado físico seguro de relés y rutas debe
verificarse independientemente del valor lógico LOW.

## Alcance

- Se conserva la lógica del programa original; solo se ha anonimizado su
  comentario de identificación. No se modifica el PLC.
- Se lee I0.1 con la polaridad HIGH del programa original, aún pendiente de
  confirmación en este conveyor y su PLC.
- Se reciben tramas 22X a 19200 baudios sin `String` ni esperas de tiempo
  bloqueantes. Se reconocen CR y LF y se descartan tramas desbordadas.
- `O04`, `O-04`, `B01` y `B02` se registran únicamente como observaciones en
  memoria RAM; no se muestran en el Monitor Serie y no sustituyen al programa
  de captura de trazas. **No verifican identidad de placa ni actúan sobre la
  máquina.**
- El marcador de 5 s es informativo desde la última observación de `O-04`;
  no constituye el inicio validado del temporizador de producción y no
  habilita `CAP`. Falta definir el evento que vinculará QR, programa y PCB.
- R4 y R5 son salidas de clasificación GOOD/NG, **no balizas**. Su cableado,
  polaridad, duración y efecto físico deben comprobarse in situ. Se conserva
  en el original la referencia de 5 s por salida, sin activarlas aquí.

## Pruebas pendientes el jueves

1. Registrar el lector Honeywell y el programa activo en 22X. Capturar las
   tramas TTL para una primera lectura, dos lecturas del mismo modelo y el
   cambio a otro modelo; anotar el orden real respecto a I0.1.
2. Comprobar qué sucede si el QR se lee antes del sensor, no se lee, se
   repite durante la misma placa o llegan dos marcos con el mismo código.
3. Identificar qué información permite asociar de forma inequívoca placa,
   lectura y programa cargado. `O-04` aislado no identifica la PCB; si 22X
   no ofrece esa asociación, estudiar una interfaz adicional con el usuario.
4. Verificar el funcionamiento de R4/R5, su exclusión mutua, I0.1, R2 y el
   nuevo recorrido físico tras retirar el stopper anterior. No presuponer
   que las salidas son iguales a las de otros conveyors del proyecto.
5. Antes de una versión operativa, validar arranque, sensor activo al
   reiniciar, una sola captura por placa, 5 s tras confirmación válida,
   GOOD, NG, ausencia de lectura, desconexión, timeout y resultados tardíos
   o contradictorios; registrar las señales y acordar retorno al original.

La copia se ha diseñado para revisión estática. Que compile no autoriza una
descarga ni prueba las rutas, la seguridad o la conexión del lector al Mac.
