<div align="center">

# VeriSpector 22X · Conveyor Integration

**Integración de inspección óptica de PCB, conveyor Panasonic y control Ardbox**

<a href="https://industry.panasonic.com/global/en/products/fasys/plc/plc/fp0r"><img src="https://cdn.simpleicons.org/panasonic/004B8D" alt="Panasonic" height="46"></a>&nbsp;&nbsp;&nbsp;
<a href="https://github.com/Industrial-Shields"><img src="https://github.com/Industrial-Shields.png?size=96" alt="Industrial Shields" height="46"></a>&nbsp;&nbsp;&nbsp;
<a href="https://www.arduino.cc/"><img src="https://cdn.simpleicons.org/arduino/00979D" alt="Arduino" height="46"></a>&nbsp;&nbsp;&nbsp;
<a href="https://marantz-electronics.com/"><img src="https://marantz-electronics.com/wp-content/uploads/2015/06/mek-logo.png" alt="MEK Marantz Electronics" height="46"></a>&nbsp;&nbsp;&nbsp;
<a href="https://www.apple.com/mac/"><img src="https://cdn.simpleicons.org/apple/777777" alt="Apple Mac" height="46"></a>

**Panasonic FP0R** · **Industrial Shields Ardbox** · **Arduino Uno** · **MEK VeriSpector 22X** · **Mac**

![Estado](https://img.shields.io/badge/estado-prototipo%20en%20validación-orange)
![PLC](https://img.shields.io/badge/PLC-Panasonic%20FP0R--C16T-004B8D)
![Arduino](https://img.shields.io/badge/Arduino-IDE%201.8.19-00979D?logo=arduino&logoColor=white)
![Comunicaciones](https://img.shields.io/badge/22X-TTL%205%20V%20%7C%2019200%208N1-555555)

</div>

> [!IMPORTANT]
> **Máquina industrial:** los archivos de este repositorio incluyen versiones operativas, pruebas y prototipos. No descargar ni cargar programas, cambiar cableado o poner una versión en producción sin verificar el equipo, conservar un respaldo y acordar un plan de prueba seguro. Véase [AGENTS.md](AGENTS.md).

## Objetivo

Integrar un conveyor controlado por PLC Panasonic con el sistema de inspección óptica MEK VeriSpector 22X. Un Ardbox intercambia solicitudes y resultados con 22X, activa las señales de estado y comunica el permiso PASS al PLC. Un Arduino Uno independiente se está evaluando para controlar una tira LED SK9822 sin cargar al Ardbox con esa tarea.

## Equipos y herramientas

| Equipo o software | Función |
|---|---|
| **Panasonic FP0R-C16T** | Control del conveyor, sensores, tope y salida del buzzer Y4. |
| **Industrial Shields Ardbox Relay HF+** | Interfaz entre PLC y 22X; relés de PASS, baliza y aviso NG. |
| **MEK / Marantz VeriSpector 22X** | Inspección óptica y clasificación GOOD/NG, ejecutado en el Mac. |
| **Waveshare USB–RS232/RS485/TTL** | Enlace utilizado en modo **TTL de 5 V**, no mediante los bornes RS-232. |
| **Arduino Uno R3 + SK9822** | Prototipo de señalización visual independiente; integración completa pendiente de prueba. |
| **Arduino IDE 1.8.19** | Compilación y carga de los programas del Ardbox y del Uno. |
| **Panasonic FPWIN GR7s** | Visualización y edición de los proyectos del PLC. |

Las marcas y logotipos pertenecen a sus respectivos propietarios; su uso identifica los equipos utilizados y no implica patrocinio.

## Arquitectura

```mermaid
flowchart LR
    PLC["Conveyor · PLC Panasonic"] -->|"Y3 → I0.1 · solicitud"| ARD["Ardbox Relay HF+"]
    ARD -->|"R1 → X6 · PASS"| PLC
    ARD <-->|"TTL 5 V · 19200 8N1"| USB["Waveshare USB–TTL"]
    USB <-->|USB| MAC["Mac · MEK 22X"]
    ARD -->|"R2 · aviso NG"| BUZ["Buzzer del conveyor"]
    ARD -->|"R4 / R5"| BAL["Baliza verde / roja"]
    ARD -. "R3 / R6 · contactos secos, prototipo" .-> UNO["Arduino Uno"]
    UNO -. "DATA / CLOCK · prototipo" .-> LED["Tira SK9822 · 69 LED"]
```

El buzzer existente está asociado a **Y4 del PLC**. La conexión de R2 en paralelo es la utilizada para el aviso NG; el control y las alarmas originales del PLC deben mantenerse. El Uno solo recibe estados de indicación: no controla el PASS ni envía comandos a 22X.

## Programas: qué está probado y qué no

| Carpeta | Estado y uso |
|---|---|
| [`VeriSpector_22X_Buzzer_NG`](<ARDUINO BOX/VeriSpector_22X_Buzzer_NG/>) | **Referencia funcional comunicada por el usuario**, sin tira LED. Incluye captura, PASS, NG, indicación de error y aviso NG por R2. Conservar como respaldo. |
| [`VeriSpector_22X_Diagnostico_Reles`](<ARDUINO BOX/VeriSpector_22X_Diagnostico_Reles/>) | Versión anterior sin buzzer NG. En error activa R4 y R5 juntos. Incluye las [notas para servicio técnico](<ARDUINO BOX/VeriSpector_22X_Diagnostico_Reles/NOTAS_SERVICIO_TECNICO.md>). |
| [`Prueba_Uno_SK9822`](<ARDUINO BOX/Prueba_Uno_SK9822/>) | Secuencia de 69 LED autónoma para Uno. **El usuario confirmó la secuencia por separado**; no controla el conveyor. |
| [`Ardbox_Buzzer_Estados_Uno`](<ARDUINO BOX/Ardbox_Buzzer_Estados_Uno/>) + [`Uno_Indicador_Estados_22X`](<ARDUINO BOX/Uno_Indicador_Estados_22X/>) | **Prototipo de dos controladores:** compilado, pero la comunicación por R3/R6 y el funcionamiento conjunto todavía deben validarse en máquina. |
| [`VeriSpector_22X_Buzzer_Luces`](<ARDUINO BOX/VeriSpector_22X_Buzzer_Luces/>) | Variante con la tira conectada directamente al Ardbox. Durante las pruebas se reprodujo un fallo de comunicación; **no usar como versión validada**. |
| `Diagnostico_LED_*` y [`Prototipo_Luces_LED_SK9822`](<ARDUINO BOX/Prototipo_Luces_LED_SK9822/>) | Pruebas de aislamiento y documentación del montaje. No son versiones de producción. |
| [`Mek_PLC_111023_baliza Original`](<ARDUINO BOX/Mek_PLC_111023_baliza Original/>) | Copia del programa Arduino original, conservada como referencia. |
| [`Mek_PLC_28022024_Delta`](<ARDUINO BOX/Mek_PLC_28022024_Delta/>) | Programa original del **Proyecto Delta**, conservado como referencia; el nombre del cliente se ha sustituido en la identificación. |
| [`Proyecto_Delta_QR_Borrador_Inhibido`](<ARDUINO BOX/Proyecto_Delta_QR_Borrador_Inhibido/>) | Borrador QR del Proyecto Delta: **no operativo y no cargar**. CAP y salidas de clasificación están inhibidos hasta verificar las señales y el cableado. |

Los proyectos originales y de trabajo del PLC están en [`CONVEYOR/`](CONVEYOR/). Su presencia en el repositorio **no confirma** qué versión está actualmente cargada en la máquina.

## Secuencia de proceso

1. El operario prepara el programa en 22X y conecta el convertidor antes de iniciar el software.
2. Al llegar una PCB a la posición de inspección, el PLC entrega la solicitud a `I0.1` del Ardbox.
3. El Ardbox intenta enviar `DC4 CAP CR`. En la prueba actual, la primera captura se solicitó automáticamente.
4. `B01` aceptado activa **R1 → X6** durante aproximadamente 5 s; `B02` mantiene la PCB retenida, activa la señal roja y genera dos avisos por R2: **0,5 s / pausa 1 s / 0,5 s**.
5. Se probó la recuperación de una PCB NG mediante una inspección manual posterior con resultado GOOD. La asociación de resultados y la recuperación tras situaciones anómalas requieren la validación del proceso completo.
6. Ante timeout o error de proceso, la versión con diagnóstico activa **R4 y R5 juntos** y mantiene R1 desactivado. El bloqueo requiere un procedimiento de recuperación seguro.

> [!NOTE]
> Las trazas reales incluyeron `O04` antes de `B01` y `O05`/`O-05` antes de `B02`. No debe deducirse un PASS de esos estados. Algunas indicaciones históricas de `AGENTS.md` necesitan contrastarse con estas trazas y con el código probado antes de cambiar el protocolo.

## Conexiones principales

### Mac ↔ Ardbox

| Convertidor Waveshare, modo TTL 5 V | Ardbox |
|---|---|
| TXD | MISO / pin 14 — RX por software |
| RXD | SCK / pin 15 — TX por software |
| GND | GND común |
| VCC | Sin conectar |

Configuración: **19200 baudios, 8N1, sin control de flujo**, mensajes terminados en CR. En la instalación probada, si se desconecta el USB puede ser necesario cerrar y volver a iniciar 22X con el convertidor ya conectado; el estado `ERROR_HOLD` del Ardbox también necesita un procedimiento de rearme seguro.

### Prototipo Ardbox ↔ Uno

R3 y R6 se han previsto como **contactos secos**, sin conectar 24 V a las entradas del Uno. El programa del Uno usa `INPUT_PULLUP`:

| R3 | R6 | Entrada Uno | Indicación |
|---|---|---|---|
| Cerrado | Abierto | D4 activo / D5 inactivo | Amarillo fijo |
| Abierto | Cerrado | D4 inactivo / D5 activo | Verde secuencial desde CAP |
| Abierto | Abierto | Ambos inactivos | Rojo intermitente 90 s; después amarillo visual |
| Cerrado | Cerrado | Ambos activos | Verde y rojo alternos: combinación no prevista |

Cada contacto une su entrada del Uno a **GND del Uno** al cerrar. La tira usa **D11 DATA** y **D2 CLOCK**, con fuente de 5 V y GND de referencia común al Uno. Verificar los contactos, alimentación, protecciones, masa y montaje antes de energizar. **El verde no confirma GOOD y el amarillo tras 90 s no indica recuperación.**

## Puesta en marcha y validación

1. Revisar la documentación del equipo y comprobar la versión cargada en cada controlador. Conservar una copia de retorno.
2. Para el Ardbox, seleccionar en Arduino IDE **Ardbox Relay HF+ w/ HW RS-232**, con configuración física verificada. Para el Uno, seleccionar **Arduino Uno**.
3. Con la máquina en condiciones seguras, validar arranque con Y3 inactiva, captura GOOD, PCB NG, aviso sonoro y recuperación manual.
4. Probar timeout y desconexión del convertidor: verificar que R1 y X6 permanezcan desactivados y registrar la indicación de error.
5. Para el prototipo Uno, probar primero R3/R6 sin conectarlos al Uno, después cada combinación de contactos y finalmente la secuencia completa sin producto o con PCB de prueba.
6. Registrar las señales y verificar que la tira no afecte a la comunicación. No modificar simultáneamente PLC y Arduino en la primera prueba.

## Documentación del proyecto

- [Herramientas y configuración](tools.txt)
- [Notas para el manual de servicio técnico](<ARDUINO BOX/VeriSpector_22X_Diagnostico_Reles/NOTAS_SERVICIO_TECNICO.md>)
- [Guía del Ardbox](<Ardbox_Family_User_Guide.pdf>)
- [Manual del conveyor](<Generic Hybrid Conveyor (heavy-duty) with Auto-Width.pdf>)
- [Esquema de conexiones Arduino / PLC](<Version 2 ARDUINO MEK.pdf>)
- [GPIO de VeriSpector](<VeriSpector_GPIO_ENv20250410.pdf>) y [temporización 22X](<22X_GPIO_IOtiming_diagram_ENv20251030.pdf>)
- [Listado PLC original](<Originalfp.pdf>) y [listado VeriSpector](<VerVerisnpectorfp.pdf>)

Las fotografías, manuales y resultados de pruebas documentan la instalación, pero no sustituyen la comprobación física de la máquina concreta.
