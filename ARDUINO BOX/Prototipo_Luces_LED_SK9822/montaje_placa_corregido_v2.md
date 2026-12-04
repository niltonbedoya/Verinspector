# Montaje de la placa: imagen corregida v2

Archivo: `montaje_placa_corregido_v2.png`.

Esta imagen sustituye a la ilustración anterior que mezclaba +5 V y GND.
Es una guía de conexiones y distribución orientativa; no una plantilla exacta
de agujeros ni de dimensiones de los componentes.

## Conexiones revisadas

- Pin 16 Ardbox -> resistencia de 330 Ω -> DIN del inicio de la tira.
- Desde DIN, después de los 330 Ω -> resistencia de 10 kΩ -> GND.
- Pin 2 Ardbox -> resistencia de 330 Ω -> CIN/CLOCK del inicio de la tira.
- Desde CIN, después de los 330 Ω -> resistencia de 10 kΩ -> GND.
- GND fuente, GND Ardbox, GND de ambos extremos de la tira, negativo del
  condensador y las dos resistencias de 10 kΩ comparten el conductor negro.
- +5 V fuente -> fusible -> positivo del condensador y +5 V de ambos extremos.
- No hay uniones directas entre los cables rojos y negros ni cruces de cables.
- Las referencias R1 a R4 en esta ilustración identifican resistencias, no
  bornes de relé de la Ardbox.
- El condensador aparece con un terminal en cada extremo para explicar la
  polaridad. Si el componente real tiene las dos patas juntas, mandan las
  marcas de polaridad: (+) al rojo protegido por fusible y (-) al negro.
- Los valores de las resistencias son los escritos en las etiquetas. Se han
  retirado las bandas de color ilustradas para evitar confusión.

## Generación

Herramienta: ImageGen integrada, con la fotografía original de la placa como
referencia. Revisión de la topología antes de la edición final y comprobación
visual del resultado final. No es una validación del montaje físico.

La primera generación situó DATA y CLOCK a ambos lados de una barra GND y
conectó esa barra por el borde derecho a la alimentación, evitando cruces.
El positivo tiene una barra independiente, con todas sus derivaciones después
del fusible.

Prompt exacto de la edición final:

Use case: precise-object-edit, scientific-educational. Edit ONLY the four resistor bodies in the attached corrected perfboard wiring image. Remove ALL colored resistor bands from all four resistor bodies; make each body plain pale beige with no stripes. Keep existing external labels "R1 · 330 Ω", "R2 · 330 Ω", "R3 · 10 kΩ", "R4 · 10 kΩ" unchanged and clearly readable. This prevents an inaccurate artistic color code from being used to select parts. Preserve EVERYTHING else exactly: all wires and solder nodes, no crossings, all connector endpoints, fuse in series before all +5 V branches, capacitor negative top black wire and positive bottom red wire, all Spanish text and board layout, dimensions and framing. Do not move or redraw any connection. The image is an illustrative connection guide, not a new circuit design. No additional components, marks, bands or wires.

