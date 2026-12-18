# crossed-data

Datos públicos para la app **Crossed**: el crucigrama 10×10 de cada día hábil y sus respuestas.

## Créditos

Los crucigramas son obra de **Alejandro Rivas** ([@crucigramese](https://x.com/crucigramese)) y se publican en la sección de pasatiempos del diario **ADN**. Él los reúne cada mes en un libro de FlipHTML5 (cuenta [fkwsl](https://fliphtml5.com/homepage/fkwsl/)). Este repo solo guarda el recorte del crucigrama de cada día (no las páginas completas ni el resto de pasatiempos) para que la app los muestre. El contenido es de su autor y no se concede ninguna licencia sobre él.

## Contenido

| Ruta | Qué es |
|---|---|
| `index.json` | Lista de fechas disponibles y las rutas de cada archivo. La app empieza por aquí. |
| `crucigramas/AAAA/AAAA-MM-DD.png` | Recorte del crucigrama (números de fila, cuadrícula y pistas), en 16 grises. Mismo formato que los recortes manuales de la app. |
| `respuestas/AAAA/AAAA-MM-DD.json` | Respuestas de ese crucigrama, la cuadrícula y si se verificó. |
| `work/*.txt` | Transcripción de las respuestas tal como aparecen impresas, por libro. Es la fuente de los JSON. |
| `tools/` | Scripts para extraer, validar y publicar cada mes. |

Direcciones directas (reemplazar la fecha):

- `https://raw.githubusercontent.com/Lucasvelasquezauto/crossed-data/main/index.json`
- `https://cdn.jsdelivr.net/gh/Lucasvelasquezauto/crossed-data@main/crucigramas/2026/2026-12-02.png` (CDN, más rápido; puede tardar en actualizarse)

### Formato de `respuestas/*.json`

```json
{
 "fecha": "2026-12-02",
 "horizontales": ["Prejuicios", "Ladean", "Loe", ...],
 "verticales": ["Planeación", "Rayas", ...],
 "cuadricula": ["....#.....", ...],
 "verificado": true
}
```

- Las listas van **en el orden de las pistas** (horizontales fila por fila, verticales columna por columna), e incluyen las palabras de 2 letras. Las de una letra no vienen (no tienen pista).
- Se conservan los acentos y las abreviaturas como las imprime el autor. `Sai Baba`, `Santa Fe` y `San Bruno` son una sola respuesta.
- `cuadricula`: 10 filas de arriba abajo; `#` casilla negra, `.` blanca.
- `verificado: true` significa que la cantidad y la longitud de las palabras coinciden exactamente con las de la cuadrícula, lo que descarta casi cualquier error de lectura (no detecta una letra cambiada por otra).
- `verificado: false`: todavía no hay respuestas (`horizontales` y `verticales` en `null`) o no se pudieron contrastar con la cuadrícula.

## Crucigramas de enero a septiembre de 2026

Los 137 crucigramas del 14 de enero al 30 de septiembre vienen de las ediciones diarias de ADN (FlipHTML5), recortados y guardados por el dueño de la app en su Google Drive, y se copiaron aquí tal cual (solo se pasaron a 16 grises). Esos recortes no incluyen las respuestas, así que se sacaron de la franja de la edición diaria siguiente (`tools/extraer_diarias.py`):

- La mayoría de las franjas las transcribió un modelo pequeño (Claude Haiku) y las repasó Claude a mano cuando no cuadraban. Todas se contrastaron con la cuadrícula del día al que pertenecen (`tools/validar.py`, `resolver_diarias`): la fecha se decide por la cuadrícula, no por el calendario, así que los festivos no confunden.
- Una revisión a ojo de una muestra salió limpia, pero la validación por longitud no detecta una letra cambiada por otra.
- Quedan sin respuestas los días cuya edición siguiente no se encontró en FlipHTML5 o no tiene recorte en el Drive; sus JSON traen `horizontales` y `verticales` en `null`.
- Dos fechas (2026-01-29 y 2026-05-15) traen `verificado: false` y una `nota`: una palabra impresa no coincide en longitud con la cuadrícula (probable errata de la edición).

## De dónde salen las respuestas

Cada página trae, abajo a la izquierda, las respuestas del crucigrama **anterior** (la página anterior del libro, no el día calendario anterior). Por eso el flujo recorta esa franja de la página siguiente y la guarda con la fecha del crucigrama al que pertenece. Los últimos crucigramas de cada libro quedan sin respuestas hasta que sale el libro del mes siguiente (la primera página trae las del último día del mes anterior).

## Flujo mensual (corre bajo Claude, a fin de mes)

1. `python tools/extraer_mes.py URL_DEL_LIBRO work/recortes/LIBRO`: baja las páginas, recorta el crucigrama y la franja de respuestas, y crea hojas `lectura_*.png` (fecha + franja).
2. Claude lee las hojas y escribe `work/LIBRO.txt` (`sNN|horizontales|verticales`, una línea por página; `NN` es la página donde está la franja).
3. `python tools/validar.py work` compara cada respuesta con la cuadrícula. Hay que corregir lo que difiera hasta llegar a 0.
4. `python tools/construir.py work .` genera `crucigramas/`, `respuestas/` e `index.json`. Luego commit y push.

Hay que añadir el nuevo libro a las tablas de fechas de `tools/validar.py`. Las fechas se deducen de los días hábiles, restando los festivos que el libro salta, y se cruzan con la fecha impresa en cada página.

Requisitos: Python con `numpy`, `Pillow` y `playwright`, más Google Chrome instalado.

## Notas

- Los libros de octubre y noviembre traen la fecha impresa en casi todas las páginas. Las de las primeras páginas de octubre no se ven, y se dedujeron por el orden (21 páginas = 21 días hábiles sin el festivo del 12 de octubre).
- El libro de diciembre se actualiza durante el mes: se vuelve a procesar al cerrar.
- La página del 7 de diciembre trae impreso "2027"; es una errata del autor.
