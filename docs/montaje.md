# Guía de montaje — Robot recogepelotas ESP32-S3

Guía paso a paso para imprimir, cortar, montar y verificar el robot con las
piezas y los archivos de este repositorio. Está pensada para el compañero que
tiene acceso al taller y a los componentes físicos.

> **Estado:** el diseño CAD está validado **sin hardware**. Los STL/STEP son
> geometría de referencia y no incluyen todos los alojamientos de servo,
> pasadores y roscas del montaje definitivo. Los **10 pendientes de verificación
> física** siguen abiertos. No se ha medido ninguna pieza real.

## 1. Medidas aprobadas (Plan v4)

| Elemento | Valor |
|---|---|
| Pelota | Ø57 mm, ≈50 g, azul |
| Hueco inferior | Ø100 mm, centro a 430 mm |
| Hueco superior | Ø70 mm, centro a 540 mm |
| Brazo | 2 eslabones de 230 mm |
| Eje del hombro | 110 mm sobre el suelo |
| Muñeca–centro de pelota | 65 mm |
| Plegado | cubo de 250 mm (chasis sin brazo) |
| Chasis | 220 × 148 mm, trupan de 3 mm |
| Ruedas | Ø70 × 30 mm, motor TT 48:1 |

No cambiar estas cotas sin presentar antes el cálculo y la justificación. Toda
medida geométrica vive en `cad/params.py`.

## 2. Qué hay que fabricar

### 2.1 Impresión 3D: 12 piezas

Archivos en `cad/export/piezas_3d/` (cada pieza tiene `.stl` y `.step`):

| Pieza | Archivo STL | Nota |
|---|---|---|
| Soporte de motor izquierdo | `soporte_motor_izquierdo.stl` | Cuna del TT 48:1; verificar con el motor real. |
| Soporte de motor derecho | `soporte_motor_derecho.stl` | Cuna del TT 48:1; verificar con el motor real. |
| Torreta del hombro | `torre_hombro.stl` | Lleva el eje del hombro a 110 mm. |
| Horquilla y collar del hombro | `yugo_hombro.stl` | Incluye el collar del acople rápido. |
| Horquilla de rueda loca | `horquilla_rueda_loca.stl` | La rueda loca de 24 mm es comercial. |
| Soporte fijo de cámara | `soporte_camara.stl` | Base, labio, pie, mejillas y cuna del SG90. |
| Eslabón hombro–codo | `eslabon_hombro_codo.stl` | 230 mm entre centros. |
| Eslabón codo–muñeca | `eslabon_codo_muneca.stl` | 230 mm entre centros. |
| Palma de la pinza | `palma_pinza.stl` | Aloja el MG90S. |
| Mordazas de la pinza | `mordazas_pinza.stl` | Radio cóncavo para Ø57 mm. |
| Placa móvil de cámara | `placa_camara.stl` | Exportada sin inclinación. |
| Brida y eje del acople rápido | `acople_hombro.stl` | Juego radial 0,2 mm pendiente de probar. |

Recomendaciones de impresión:

- Los STL están en **milímetros**. No escalar al importarlos en el laminador.
- Orientar las piezas con la cara plana sobre la cama. El soporte de cámara
  puede necesitar soportes bajo el labio.
- La tolerancia de impresión declarada es **0,25 mm**
  (`CHASIS.tolerancia_impresion`). Ajustar según la máquina real.
- El material del catálogo es **PLA/PETG a confirmar**; no está certificado
  para la carga del brazo. Verificar la rigidez con las piezas reales.
- Antes de imprimir el juego completo, imprimir una pieza de prueba y medir el
  encaje de pasadores y del acople.

### 2.2 Corte de trupan: 7 placas de 3,0 mm

Archivos en `cad/export/carton_3mm/`:

| Placa | Archivo DXF | Nota |
|---|---|---|
| Placa base | `placa_base.dxf` | Ranuras de encastre y paso de paredes. |
| Placa superior | `placa_superior.dxf` | Hueco de torreta y paso de cables. |
| Pared lateral izquierda | `pared_lateral_izquierda.dxf` | Ventana para el motor TT. |
| Pared lateral derecha | `pared_lateral_derecha.dxf` | Ventana para el motor TT. |
| Pared delantera | `pared_delantera.dxf` | Encastres inferiores y superiores. |
| Pared trasera | `pared_trasera.dxf` | Encastres inferiores y superiores. |
| Bandeja de electrónica | `bandeja_placa.dxf` | Solo placa; sin cajas de componentes. |

- La lámina conjunta es `carton_trupan_3mm_conjunto.dxf`.
- Medir el espesor real del trupan con calibre. El CAD usa **3,0 mm**; una
  variación cambia el apriete de los encastres.
- Los DXF ya incluyen la holgura de encastre de **0,2 mm**
  (`CHASIS.holgura_encastre`).
- La bandeja **no** lleva taladros para el soporte de cámara: usar la base como
  plantilla (pendiente 6).

### 2.3 Planos

`cad/export/planos/robot_planos_1a1.pdf` contiene 10 láminas. Imprimir al
**100 %**, sin “ajustar a la página”, para conservar la escala 1:1 de las vistas
ortográficas. La isométrica es de referencia y no se debe usar para medir.

## 3. Herramientas recomendadas

- Calibre o pie de rey.
- Destornilladores y llaves para la tornillería real.
- Multímetro y fuente de alimentación con límite de corriente.
- Soldador, estaño, termorretráctil y cables.
- Cinta de etiquetar para identificar cada cable.
- Bridas y cinta para alivio de tensión.

La tornillería completa, las longitudes de tornillo y los insertos no están
definidos en `cad/params.py`: se eligen con las piezas reales y se anotan.

## 4. Orden de montaje

### Paso 0 — Verificar el repositorio y el entorno

```powershell
git clone https://github.com/mab5418/robor-brazo-esp32s3.git
cd robor-brazo-esp32s3
uv sync
uv run python setup_check.py
uv run python cad/validar.py
uv run python cad/exportar.py
uv run python cad/simulacion.py
```

Criterio de aceptación: `setup_check.py` sin fallos, `validar.py` sin fallos
críticos y `exportar.py` con los 37 archivos. Abrir
`cad/export/simulacion/index.html` para ver la simulación.

### Paso 1 — Revisar e identificar las piezas

- Imprimir las 12 piezas y cortar las 7 placas.
- Etiquetar cada pieza con su nombre del catálogo.
- Medir el espesor del trupan y las dimensiones principales.
- Revisar rebabas, capas débiles y encajes antes de montar.

Criterio de aceptación: todas las piezas existen, están etiquetadas y encajan
sin forzar. Cualquier diferencia se anota en `docs/pruebas.md`.

### Paso 2 — Armado en seco del chasis

1. Presentar la placa base, las dos paredes laterales y las paredes delantera
   y trasera.
2. Comprobar los encastres sin pegamento.
3. Colocar la placa superior y la bandeja de electrónica.
4. Verificar que el conjunto queda escuadrado y que la torreta gira libre.

Criterio de aceptación: el chasis no se deforma al encajar, las paredes quedan
perpendiculares y la torreta no roza. **No pegar** hasta comprobar motores y
bandeja.

### Paso 3 — Tracción

1. Montar los dos soportes de motor impresos en las paredes laterales.
2. Introducir los TT 48:1 y comprobar que el eje queda alineado con la ventana.
3. Montar las ruedas de Ø70 mm.
4. Montar la horquilla y la rueda loca delantera de Ø24 mm.
5. Comprobar que las ruedas giran libres y que el chasis apoya en sus tres
   puntos.

Criterio de aceptación: giro libre, sin roces, y altura del chasis compatible
con la placa base. La corriente y el sentido de giro se verifican en banco
(ver `docs/conexiones.md`).

### Paso 4 — Torreta, hombro y acople rápido

1. Fijar la torreta del hombro a la placa superior.
2. Montar la horquilla y el collar del hombro.
3. Comprobar el giro de la torreta dentro de `±90°`
   (`BRAZO.limite_torreta`).
4. Presentar la brida del brazo en el collar y comprobar el juego radial de
   **0,2 mm**.
5. Verificar el apriete del tornillo del collar sin deformar la brida.

Criterio de aceptación: la torreta gira sin interferir con la bandeja y el
acople entra y sale sin forzar. **Pendiente físico:** apriete y juego reales.

### Paso 5 — Módulo del brazo

Montar el brazo **fuera** del robot, sobre la mesa:

1. Unir el eslabón hombro–codo con el disco del hombro.
2. Unir el eslabón codo–muñeca con el disco del codo.
3. Montar el servo del codo (DS3225) en la zona de agarre.
4. Montar el servo de muñeca (MG996R) y el disco de muñeca.
5. Comprobar los límites articulares:
   - hombro: `-15°` a `150°`;
   - codo: `-145°` a `0°`;
   - muñeca: `-90°` a `90°`.
6. Comprobar que la distancia hombro–muñeca no supera **460 mm** en ninguna
   pose de misión.

Criterio de aceptación: el brazo se mueve sin roces y los topes reales no
invaden los límites de firmware. Los límites físicos se ajustan en banco.

### Paso 6 — Pinza

1. Montar la palma de la pinza en la muñeca.
2. Montar las mordazas y el MG90S.
3. Comprobar las aperturas de `params.py`:
   - agarre nominal: **59 mm**;
   - apertura completa: **75 mm**;
   - liberación: **63 mm**.
4. Probar con la pelota real de Ø57 mm: debe entrar y salir sin atascarse.
5. Comprobar que la pinza cerrada con pelota no golpea el hueco de Ø70 mm.

Criterio de aceptación: la pelota queda retenida sin deformarse y la pinza
liberada pasa por el hueco superior con la holgura prevista.

### Paso 7 — Cámara y SG90

1. Montar la base del soporte de cámara sobre la bandeja.
2. Montar el SG90 en su cuna y la placa móvil en el pivote.
3. Pasar el FFC de la cámara sin doblarlo en exceso.
4. Comprobar la inclinación nominal de **26,64°** hacia abajo (estimación de
   diseño).
5. Medir el FOV y la orientación reales de la lente antes de fijar la pose de
   visión.

Criterio de aceptación: la cámara no toca el brazo en las poses de misión y el
FFC queda aliviado. **Pendiente físico:** FOV, sujeción y enlace servo-cámara.

### Paso 8 — Electrónica en la bandeja

Las envolventes de `params.py` son reservas de diseño, no taladros:

| Componente | Envolvente (mm) | Posición de reserva (x, y) |
|---|---|---|
| ESP32-S3 CAM | 65 × 30 × 12 | (-65, 0) |
| TB6612FNG | 20 × 20 × 5 | (-15, -45) |
| PCA9685 | 25 × 25 × 5 | (20, -45) |
| MPU-6050 | 20 × 15 × 3 | (60, -45) |
| OLED 0,96" | 27 × 27 × 4 | (60, 45) |

1. Presentar los componentes sin atornillar.
2. Comprobar que la torreta y el brazo no barren la bandeja.
3. Taladrar la bandeja usando la base del soporte de cámara como plantilla
   (pendiente 6).
4. Fijar los componentes con separadores o cinta de doble cara, dejando acceso
   a los conectores.
5. Etiquetar cada cable antes de conectarlo.

Criterio de aceptación: ningún componente invade el giro de la torreta ni el
recorrido del brazo; los conectores son accesibles.

### Paso 9 — Cableado

Seguir `docs/conexiones.md`. Orden recomendado:

1. Masas comunes y rieles de alimentación, sin conectar la batería.
2. TB6612 y motores.
3. Encoders.
4. PCA9685 y servos.
5. FC-51, MPU-6050 y OLED.
6. Cámara.
7. Divisor de batería.

Criterio de aceptación: continuidad correcta, ningún GPIO con 5 V, `STBY` bajo
y `OE` alto antes de habilitar potencias.

### Paso 10 — Puesta en marcha

1. Alimentar solo la lógica con fuente limitada.
2. Medir 5,0 V y 3,3 V.
3. Comprobar el bus I²C.
4. Conectar un motor y probar ambos sentidos.
5. Conectar un servo y centrarlo.
6. Repetir con el resto, uno a uno.
7. Medir el riel de servos con carga y anotar el consumo.
8. Ajustar el FC-51 y el divisor de batería.

Criterio de aceptación: cada subsistema funciona por separado antes de la
secuencia integrada.

### Paso 11 — Calibración

- Encoder: contar pulsos reales por vuelta de rueda; no confiar en los 960
  teóricos.
- Motores: ajustar el signo de cada rueda y el `Kp` inicial de 4,0
  (cuentas PWM por RPM) en banco.
- Servos: centrar y ajustar los topes de torreta, hombro, codo, muñeca y pinza.
- FC-51: ajustar el umbral con la pelota azul real.
- Cámara: medir FOV y orientación; ajustar la inclinación.
- Batería: calibrar el ADC con multímetro.

Criterio de aceptación: las referencias de 30 y 60 RPM se mantienen estables y
la pinza recoge/deposita sin choques en banco.

### Paso 12 — Prueba integrada

1. Colocar el arco de ensayo con los huecos a 430 mm y 540 mm.
2. Probar RECOGIDA, TRANSPORTE, HUECO_INFERIOR y HUECO_SUPERIOR.
3. Verificar que la pinza y la pelota no golpean la placa.
4. Repetir con tablas de 3, 10 y 20 mm.
5. Registrar vídeo, fotos y mediciones en `tests/resultados/`.

Criterio de aceptación: la secuencia completa funciona sin colisiones y con el
paro de emergencia operativo.

## 5. Comprobaciones geométricas de referencia

Estos valores ya están validados en `tests/resultados/validacion_cad.md`:

| Comprobación | Valor |
|---|---|
| Holgura radial en hueco Ø100 | 21,5 mm |
| Holgura radial en hueco Ø70 | 6,5 mm |
| Holgura de la pinza en Ø70 | 2,5 mm en el plano; 2,12 mm en 3D |
| Alcance máximo del brazo | 460 mm |
| Distancia hombro–muñeca en HUECO_INFERIOR | 329,9 mm |
| Distancia hombro–muñeca en HUECO_SUPERIOR | 437,4 mm |
| Chasis guardado | 244,0 × 214,0 × 132,0 mm |
| Brazo montado (informativo) | 258,5 mm mayor; no es la configuración de guardado |

Si una medición real contradice estos valores, **no** modificar el CAD a ciegas:
anotar la diferencia, revisar el cálculo y actualizar `cad/params.py` con
justificación.

## 6. Guardado

La configuración aprobada es:

- **Chasis sin brazo**, dentro del cubo de 250 mm.
- **Brazo desmontado** mediante el acople rápido del hombro, guardado como
  módulo separado.
- El brazo montado mide 258,5 mm y se reporta como dato informativo; **no** es
  la configuración de guardado.

## 7. Pendientes de verificación física

Los 10 pendientes del CAD, copiados de `tests/resultados/validacion_cad.md`:

1. FOV real, orientación y posición de la lente del OV3660.
2. Envolvente real del SG90 (se usa provisionalmente la del MG90S).
3. Sujeción del módulo OV3660 (taladros, FFC y separación al soporte).
4. Enlace servo-cámara y topes de inclinación.
5. Verificar que la cámara no invade el barrido del brazo.
6. Taladrar la bandeja usando la base como plantilla.
7. Definir el montaje y la retención axial del pasador de giro.
8. Verificar que brazo y pinza no interfieren con el soporte de cámara al girar
   la torreta ±90°.
9. Comprobar el apriete del acople rápido y el juego radial de 0,2 mm.
10. Confirmar que los dos tornillos M3 del soporte de cámara no tocan la
    electrónica de la bandeja.

Los pendientes eléctricos están en `docs/conexiones.md` (§10).

## 8. Registro de pruebas

Usar `docs/pruebas.md` como plantilla. Toda prueba reportada debe tener log,
captura o medición en `tests/resultados/`. Diferenciar siempre **estimación de
diseño** de **valor medido**. Si una funcionalidad no se probó, decirlo
explícitamente.

## 9. Seguridad

- Trabajar sin la pelota y sin el arco en las primeras pruebas de movimiento.
- Usar fuente con límite de corriente.
- No conectar servos ni motores con la alimentación puesta.
- Mantener el paro de emergencia accesible.
- No alimentar los servos desde la ESP32.
- No conectar 5 V a ningún GPIO.
- Si algo huele a quemado, se calienta o vibra de forma anormal, cortar la
  potencia y revisar antes de continuar.
