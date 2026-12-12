# Validación CAD — Robot recogepelotas ESP32-S3

Fecha: 2026-12-12T16:09:50

## Resumen

- Comprobaciones: **100**
- Fallos críticos: **0**
- Avisos no críticos: **0**
- Pendientes de verificación física: **10**
- Estado: **LISTO**

## Poses

| Pose | q1 (°) | q2 (°) | q3 (°) | Distancia (mm) | Pelota (x, y, z) |
|---|---:|---:|---:|---:|---|
| RECOGIDA | 49.54 | -139.35 | 64.81 | 159.8 | 208.9, 0.0, 27.5 |
| TRANSPORTE | 115.77 | -132.74 | 16.97 | 184.4 | 185.0, 0.0, 250.0 |
| HUECO_INFERIOR | 120.15 | -88.38 | -31.78 | 329.9 | 145.0, 0.0, 430.0 |
| HUECO_SUPERIOR | 97.50 | -36.09 | -61.42 | 437.4 | 145.0, 0.0, 540.0 |

## Plegado

| Variante | Dimensiones (mm) | Mayor (mm) | Límite (mm) | Déficit (mm) | Cumple |
|---|---|---:|---:|---:|---|
| chasis guardado | 244.0 x 214.0 x 132.0 | 244.0 | 250 | 0.0 | sí |
| brazo montado | 258.2 x 262.5 x 257.3 | 262.5 | 250 | 12.5 | no (informativo) |
| brazo montado con pinza | 258.2 x 262.5 x 257.3 | 262.5 | 250 | 12.5 | no (informativo) |

## Cámara

- Base: **30.0 × 52.4 × 2.4 mm** sobre la bandeja.
- Pivote: **(85.0, 0.0, 89.7) mm**.
- Inclinación nominal: **26.64°** hacia abajo (estimación de diseño; pendiente calibrar con la lente).
- Envolvente completa: **34.6 × 52.6 × 39.9 mm**; altura máxima 103.1 mm.
- Volumen reservado para la cámara: **12.0 × 30.0 × 30.0 mm** (sección transversal del módulo CAM).
- Servo provisional: **23.0 × 12.0 × 29.0 mm** (envolvente del MG90S; el SG90 real está pendiente).

## Conjunto completo

- Modo: **carton**; pose: **TRANSPORTE** (q1=115.77°, q2=-132.74°, q3=16.97°).
- Inclinación de cámara: **26.64°**.
- Envolvente: **313.6 × 214.0 × 335.0 mm**; volumen 1296500 mm³.

| Módulo | Dimensiones (mm) |
|---|---|
| chasis | 244.0 × 214.0 × 132.0 |
| brazo desmontado | 208.2 × 216.4 × 165.3 |
| camara | 34.6 × 52.6 × 39.9 |

## Pendientes de verificación física

| Categoría | Detalle |
|---|---|
| Cámara | FOV real, orientación y posición de la lente del módulo OV3660: no constan en cad/params.py; medir en prueba física antes de fijar la pose de visión. |
| Cámara | Envolvente real del SG90: se usa provisionalmente la del MG90S (PINZA.servo_largo/ancho/alto); sustituir por la medida real. |
| Cámara | Sujeción del módulo OV3660 (taladros, conector FFC y separación al soporte): pendiente de la pieza real. |
| Cámara | Enlace servo-cámara y topes de inclinación: definir y calibrar en banco; el CAD solo reserva el volumen. |
| Cámara | Verificar que la cámara no invade el barrido del brazo con q1 < 20° o giros de torreta fuera de las poses de misión; limitar en firmware. |
| Cámara | Taladrar la bandeja usando la base como plantilla para los dos tornillos M3; la bandeja del CAD no incluye esos agujeros. |
| Cámara | Definir el montaje del pasador de giro en la placa (fijo o con alojamiento) y su retención axial; el CAD los muestra coincidentes. |
| Conjunto | Verificar en banco que el brazo y la pinza no interfieren con el soporte de cámara al girar la torreta ±90° en todas las poses. |
| Conjunto | Comprobar el apriete del acople rápido y el juego radial de 0,2 mm con las piezas impresas. |
| Conjunto | Confirmar que los dos tornillos M3 del soporte de cámara no tocan la electrónica de la bandeja. |

## Hallazgos

- **Configuración de guardado aprobada (opción 1)**: chasis sin
  brazo, 244,0 × 214,0 × 132,0 mm. El collar del acople añade
  7 mm sobre los 125 mm anteriores; sigue cumpliendo el cubo de
  250 mm.
- **Brazo de 2 × 230 mm conservado**: se guarda como módulo
  separado. Montado mide 258,2 × 258,5 × 257,3 mm; es un dato
  informativo, no la configuración de guardado.
- **Acople rápido**: brida Ø36 mm dentro de collar Ø44 mm, eje
  Ø7,6 mm, pasador Ø3,2 mm y juego radial 0,2 mm. Se deriva de
  cotas ya existentes (disco del hombro, horquilla, tornillo de
  motor y holgura de encastre).
- **Soporte de cámara**: base de 30 × 52,3 mm sobre la bandeja,
  pivote a 89,7 mm y placa de 30 × 30 mm. La altura máxima queda
  en 103.1 mm, por debajo de los 132 mm del
  chasis. No se inventaron FOV ni cotas del OV3660: figuran en
  pendientes.
- **49 comprobaciones de colisión**: volumen máximo 0.0 mm³.

No se modificaron las cotas del Plan v4: 2 × 230 mm, hombro a
110 mm, huecos a 430/540 mm, DS3225, MG90S, servo de 35 kg·cm,
PCA9685 a 6 V y riel de 8-10 A.

## Colisiones

| Contexto | Detalle | Resultado | Volumen (mm³) |
|---|---|---|---:|
| HUECO_INFERIOR | chasis contra pórtico | sin interferencia | 0.0 |
| HUECO_INFERIOR | brazo contra pórtico | sin interferencia | 0.0 |
| HUECO_INFERIOR | pinza contra placa en el hueco (centro X=145 mm) | sin interferencia | 0.0 |
| HUECO_INFERIOR | brazo contra chasis | sin interferencia | 0.0 |
| HUECO_INFERIOR | pinza contra chasis | sin interferencia | 0.0 |
| HUECO_SUPERIOR | chasis contra pórtico | sin interferencia | 0.0 |
| HUECO_SUPERIOR | brazo contra pórtico | sin interferencia | 0.0 |
| HUECO_SUPERIOR | pinza contra placa en el hueco (centro X=145 mm) | sin interferencia | 0.0 |
| HUECO_SUPERIOR | brazo contra chasis | sin interferencia | 0.0 |
| HUECO_SUPERIOR | pinza contra chasis | sin interferencia | 0.0 |
| Chasis | rueda izquierda contra pared lateral | sin interferencia | 0.0 |
| Chasis | rueda izquierda contra soporte de motor | sin interferencia | 0.0 |
| Chasis | rueda derecha contra pared lateral | sin interferencia | 0.0 |
| Chasis | rueda derecha contra soporte de motor | sin interferencia | 0.0 |
| Chasis | torreta contra bandeja de electrónica | sin interferencia | 0.0 |
| Chasis | batería/protoboard contra motor izquierdo | sin interferencia | 0.0 |
| Chasis | batería/protoboard contra motor derecho | sin interferencia | 0.0 |
| Plegado | brazo plegado contra chasis (montaje informativo) | sin interferencia | 0.0 |
| Plegado | brazo plegado con pinza contra chasis (montaje informativo) | sin interferencia | 0.0 |
| Cámara | soporte de cámara contra chasis | sin interferencia | 0.0 |
| Cámara | cámara inclinada contra chasis | sin interferencia | 0.0 |
| Cámara | cámara inclinada contra soporte | sin interferencia | 0.0 |
| Cámara | cámara contra brazo en RECOGIDA | sin interferencia | 0.0 |
| Cámara | soporte contra brazo en RECOGIDA | sin interferencia | 0.0 |
| Cámara | cámara contra pinza en RECOGIDA | sin interferencia | 0.0 |
| Cámara | cámara contra brazo en TRANSPORTE | sin interferencia | 0.0 |
| Cámara | soporte contra brazo en TRANSPORTE | sin interferencia | 0.0 |
| Cámara | cámara contra pinza en TRANSPORTE | sin interferencia | 0.0 |
| Cámara | cámara contra brazo en HUECO_INFERIOR | sin interferencia | 0.0 |
| Cámara | soporte contra brazo en HUECO_INFERIOR | sin interferencia | 0.0 |
| Cámara | cámara contra pinza en HUECO_INFERIOR | sin interferencia | 0.0 |
| Cámara | cámara contra brazo en HUECO_SUPERIOR | sin interferencia | 0.0 |
| Cámara | soporte contra brazo en HUECO_SUPERIOR | sin interferencia | 0.0 |
| Cámara | cámara contra pinza en HUECO_SUPERIOR | sin interferencia | 0.0 |
| Cámara | cámara contra pórtico en HUECO_INFERIOR | sin interferencia | 0.0 |
| Cámara | cámara contra pórtico en HUECO_SUPERIOR | sin interferencia | 0.0 |
| Conjunto | brida del acople dentro del collar | sin interferencia | 0.0 |
| Conjunto | brazo contra chasis en RECOGIDA | sin interferencia | 0.0 |
| Conjunto | pinza contra chasis en RECOGIDA | sin interferencia | 0.0 |
| Conjunto | pinza contra cámara en RECOGIDA | sin interferencia | 0.0 |
| Conjunto | brazo contra chasis en TRANSPORTE | sin interferencia | 0.0 |
| Conjunto | pinza contra chasis en TRANSPORTE | sin interferencia | 0.0 |
| Conjunto | pinza contra cámara en TRANSPORTE | sin interferencia | 0.0 |
| Conjunto | brazo contra chasis en HUECO_INFERIOR | sin interferencia | 0.0 |
| Conjunto | pinza contra chasis en HUECO_INFERIOR | sin interferencia | 0.0 |
| Conjunto | pinza contra cámara en HUECO_INFERIOR | sin interferencia | 0.0 |
| Conjunto | brazo contra chasis en HUECO_SUPERIOR | sin interferencia | 0.0 |
| Conjunto | pinza contra chasis en HUECO_SUPERIOR | sin interferencia | 0.0 |
| Conjunto | pinza contra cámara en HUECO_SUPERIOR | sin interferencia | 0.0 |

## Comprobaciones

| Categoría | Comprobación | Resultado | Detalle |
|---|---|---|---|
| Parámetros | Holgura en el hueco inferior | OK | 21.5 mm por lado (Ø100 vs Ø57); mínimo exigido 4.0 mm |
| Parámetros | Holgura en el hueco superior | OK | 6.5 mm por lado (Ø70 vs Ø57); mínimo exigido 4.0 mm |
| Parámetros | Alcance hueco_inferior | OK | 329.8 mm de 460 mm (margen 130.2 mm) |
| Parámetros | Alcance hueco_superior | OK | 437.4 mm de 460 mm (margen 22.6 mm) |
| Parámetros | Altura de recogida | OK | centro a 27.5 mm frente a radio 28.5 mm (desviación 1.0 mm) |
| Parámetros | Chasis dentro de 250 mm | OK | configuración de guardado: chasis sin brazo; mayor dimensión 244 mm de 250 mm (244 x 214 x 132); el brazo montado se reporta aparte |
| Parámetros | Acople rápido del brazo | OK | brida Ø36 mm, collar Ø44 mm, eje Ø7.6 mm, juego 0.2 mm; el brazo se guarda separado |
| Parámetros | Pinza dentro del hueco Ø70 | OK | holgura radial 2.5 mm con radio exterior 32.5 mm; mínimo 2.0 mm |
| Parámetros | Apertura de la pinza | OK | agarre 59 mm entre pelota 57 mm y apertura completa 75 mm |
| Parámetros | Separación entre huecos | OK | 25.0 mm de material entre bordes; mínimo 20.0 mm |
| Parámetros | Margen de placa inferior | OK | 30.0 mm hasta el borde; mínimo 20.0 mm |
| Parámetros | Margen de placa superior | OK | 25.0 mm hasta el borde; mínimo 20.0 mm |
| Parámetros | Margen de par en el codo | OK | 25.0 kg·cm para 6.2 kg·cm estáticos (relación 4.03; mínimo 2.0) |
| Parámetros | Margen de par en el hombro | OK | 35.0 kg·cm para 16.6 kg·cm estáticos (relación 2.11; mínimo 2.0) |
| Cinemática | Alcance RECOGIDA | OK | 159.8 mm de 460 mm (margen 300.2 mm) |
| Cinemática | Límites RECOGIDA | OK | q1=49.5° en (-15.0, 150.0), q2=-139.3° en (-145.0, 0.0), q3=64.8° en (-90.0, 90.0) |
| Cinemática | Orientación de pinza RECOGIDA | OK | ángulo de herramienta -25.0000° frente a -25.00° (error 0.00e+00°) |
| Cinemática | Alcance TRANSPORTE | OK | 184.4 mm de 460 mm (margen 275.6 mm) |
| Cinemática | Límites TRANSPORTE | OK | q1=115.8° en (-15.0, 150.0), q2=-132.7° en (-145.0, 0.0), q3=17.0° en (-90.0, 90.0) |
| Cinemática | Orientación de pinza TRANSPORTE | OK | ángulo de herramienta 0.0000° frente a 0.00° (error 2.84e-14°) |
| Cinemática | Alcance HUECO_INFERIOR | OK | 329.9 mm de 460 mm (margen 130.1 mm) |
| Cinemática | Límites HUECO_INFERIOR | OK | q1=120.2° en (-15.0, 150.0), q2=-88.4° en (-145.0, 0.0), q3=-31.8° en (-90.0, 90.0) |
| Cinemática | Orientación de pinza HUECO_INFERIOR | OK | ángulo de herramienta -0.0000° frente a 0.00° (error 0.00e+00°) |
| Cinemática | Alcance HUECO_SUPERIOR | OK | 437.4 mm de 460 mm (margen 22.6 mm) |
| Cinemática | Límites HUECO_SUPERIOR | OK | q1=97.5° en (-15.0, 150.0), q2=-36.1° en (-145.0, 0.0), q3=-61.4° en (-90.0, 90.0) |
| Cinemática | Orientación de pinza HUECO_SUPERIOR | OK | ángulo de herramienta 0.0000° frente a 0.00° (error 0.00e+00°) |
| Geometría | Pelota sobre el suelo | OK | centro a 27.5 mm; radio 28.5 mm; penetración 1.0 mm (tolerancia 1.5 mm) |
| Pinza | Apertura de agarre | OK | 59.0 mm para Ø57.0 mm con almohadillas de 1.0 mm |
| Pinza | Recorrido de apertura | OK | de 59.0 a 75.0 mm |
| Pinza | Apertura de liberación | OK | 63.0 mm frente a Ø57.0 mm |
| Pinza | Despeje radial en el hueco Ø70 | OK | 2.5 mm con radio exterior 32.5 mm; mínimo 2.0 mm |
| Pinza | Radio cóncavo de la mordaza | OK | 1.5 mm de holgura entre radio cóncavo 30.0 mm y pelota Ø57.0 mm |
| Pinza | Agarre estático (estimación) | OK | rozamiento 0.73 kg frente a peso 0.05 kg (relación 14.7; mínimo 2.0). Estimación, no medición |
| Pinza | Envolvente radial 3D en Ø70 | OK | radio 3D 32.88 mm (32,5 mm de radio y 5.0 mm de media altura); holgura 2.12 mm |
| Colisiones | HUECO_INFERIOR: chasis contra pórtico | OK | sin interferencia |
| Colisiones | HUECO_INFERIOR: brazo contra pórtico | OK | sin interferencia |
| Colisiones | HUECO_INFERIOR: pinza contra placa en el hueco (centro X=145 mm) | OK | sin interferencia |
| Colisiones | HUECO_INFERIOR: brazo contra chasis | OK | sin interferencia |
| Colisiones | HUECO_INFERIOR: pinza contra chasis | OK | sin interferencia |
| Colisiones | HUECO_SUPERIOR: chasis contra pórtico | OK | sin interferencia |
| Colisiones | HUECO_SUPERIOR: brazo contra pórtico | OK | sin interferencia |
| Colisiones | HUECO_SUPERIOR: pinza contra placa en el hueco (centro X=145 mm) | OK | sin interferencia |
| Colisiones | HUECO_SUPERIOR: brazo contra chasis | OK | sin interferencia |
| Colisiones | HUECO_SUPERIOR: pinza contra chasis | OK | sin interferencia |
| Colisiones | Chasis: rueda izquierda contra pared lateral | OK | sin interferencia |
| Colisiones | Chasis: rueda izquierda contra soporte de motor | OK | sin interferencia |
| Colisiones | Chasis: rueda derecha contra pared lateral | OK | sin interferencia |
| Colisiones | Chasis: rueda derecha contra soporte de motor | OK | sin interferencia |
| Colisiones | Chasis: torreta contra bandeja de electrónica | OK | sin interferencia |
| Colisiones | Chasis: batería/protoboard contra motor izquierdo | OK | sin interferencia |
| Colisiones | Chasis: batería/protoboard contra motor derecho | OK | sin interferencia |
| Acople rápido | Interfaz de desmontaje del brazo | OK | brida Ø36 mm dentro de collar Ø44 mm; eje Ø7.6 mm; pasador Ø3.2 mm; juego radial 0.2 mm |
| Acople rápido | Pared del collar | OK | 4.0 mm de pared; mínimo 4.0 mm (radio del alojamiento) |
| Acople rápido | Holgura del eje en el alojamiento | OK | 0.20 mm radiales; juego exigido 0.2 mm |
| Plegado | Chasis guardado (configuración aprobada) | OK | 244.0 x 214.0 x 132.0 mm; mayor 244.0 mm de 250 mm. Configuración: chasis con brazo desmontado por acople rápido |
| Plegado | Brazo montado (informativo, no es guardado) | OK | 258.2 x 262.5 x 257.3 mm; mayor 262.5 mm. No es la configuración de guardado: el brazo se desmonta y se guarda como módulo separado |
| Colisiones | Plegado: brazo plegado contra chasis (montaje informativo) | OK | sin interferencia |
| Plegado | Brazo montado con pinza (informativo, no es guardado) | OK | 258.2 x 262.5 x 257.3 mm; mayor 262.5 mm. La pinza queda dentro de la envolvente del brazo |
| Colisiones | Plegado: brazo plegado con pinza contra chasis (montaje informativo) | OK | sin interferencia |
| Acople rápido | Módulo de brazo desmontado | OK | 208.2 x 216.4 x 165.3 mm; se guarda separado del chasis, sin límite de cubo |
| Cámara | Soporte dentro del chasis | OK | X 70.0..104.6 dentro de -110.0..134.0; Y -34.7..17.9 dentro de -107.0..107.0 |
| Cámara | Altura del soporte | OK | cota superior 103.1 mm; altura del chasis 132.0 mm |
| Cámara | Sin aumento de la envolvente del chasis | OK | cámara 70.0..104.6 x 63.2..103.1 mm; chasis -110.0..134.0 x 0..132.0 mm |
| Cámara | Envolvente del soporte | OK | 34.6 x 52.6 x 39.9 mm; mayor 52.6 mm de 250 mm |
| Cámara | Alineación nominal con la pelota | OK | 26.64° hacia abajo desde el pivote; objetivo: centro de la pelota en RECOGIDA. Estimación de diseño, no calibración |
| Colisiones | Cámara: soporte de cámara contra chasis | OK | sin interferencia |
| Colisiones | Cámara: cámara inclinada contra chasis | OK | sin interferencia |
| Colisiones | Cámara: cámara inclinada contra soporte | OK | sin interferencia |
| Colisiones | Cámara: cámara contra brazo en RECOGIDA | OK | sin interferencia |
| Colisiones | Cámara: soporte contra brazo en RECOGIDA | OK | sin interferencia |
| Colisiones | Cámara: cámara contra pinza en RECOGIDA | OK | sin interferencia |
| Colisiones | Cámara: cámara contra brazo en TRANSPORTE | OK | sin interferencia |
| Colisiones | Cámara: soporte contra brazo en TRANSPORTE | OK | sin interferencia |
| Colisiones | Cámara: cámara contra pinza en TRANSPORTE | OK | sin interferencia |
| Colisiones | Cámara: cámara contra brazo en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Cámara: soporte contra brazo en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Cámara: cámara contra pinza en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Cámara: cámara contra brazo en HUECO_SUPERIOR | OK | sin interferencia |
| Colisiones | Cámara: soporte contra brazo en HUECO_SUPERIOR | OK | sin interferencia |
| Colisiones | Cámara: cámara contra pinza en HUECO_SUPERIOR | OK | sin interferencia |
| Colisiones | Cámara: cámara contra pórtico en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Cámara: cámara contra pórtico en HUECO_SUPERIOR | OK | sin interferencia |
| Conjunto | Sólido del ensamblaje completo | OK | 313.6 x 214.0 x 335.0 mm; volumen 1296500 mm³ |
| Conjunto | Subconjunto chasis | OK | presente en el ensamblaje |
| Conjunto | Subconjunto brazo | OK | presente en el ensamblaje |
| Conjunto | Subconjunto pinza | OK | presente en el ensamblaje |
| Conjunto | Subconjunto soporte_camara | OK | presente en el ensamblaje |
| Colisiones | Conjunto: brida del acople dentro del collar | OK | sin interferencia |
| Colisiones | Conjunto: brazo contra chasis en RECOGIDA | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra chasis en RECOGIDA | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra cámara en RECOGIDA | OK | sin interferencia |
| Colisiones | Conjunto: brazo contra chasis en TRANSPORTE | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra chasis en TRANSPORTE | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra cámara en TRANSPORTE | OK | sin interferencia |
| Colisiones | Conjunto: brazo contra chasis en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra chasis en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra cámara en HUECO_INFERIOR | OK | sin interferencia |
| Colisiones | Conjunto: brazo contra chasis en HUECO_SUPERIOR | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra chasis en HUECO_SUPERIOR | OK | sin interferencia |
| Colisiones | Conjunto: pinza contra cámara en HUECO_SUPERIOR | OK | sin interferencia |
