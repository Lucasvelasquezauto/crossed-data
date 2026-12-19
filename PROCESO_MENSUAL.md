# Proceso mensual de crucigramas nuevos

Se ejecuta a fin de mes, con Claude como director y Gemini (vía `agy-bridge`) como lector de imágenes. Cada paso tiene un **control de calidad**: no se pasa al siguiente hasta cumplirlo. Todo parte del libro mensual de Alejandro Rivas en FlipHTML5.

## Resumen

| # | Paso | Quién | Herramienta | Control de calidad (puerta) |
|---|------|-------|-------------|------------------------------|
| 1 | Bajar el libro y recortar crucigramas y franjas de respuestas | script | `tools/extraer_mes.py` | cada página da un recorte; la fecha cuadra con la impresa |
| 2 | Leer las **respuestas** de las franjas | modelo de visión | ver «Respuestas» | `tools/validar.py work` en **0** diferencias de longitud |
| 3 | Construir imágenes, respuestas e índice | script | `tools/construir.py work .` | los archivos nuevos aparecen en `index.json` |
| 4 | Leer las **pistas** de cada crucigrama | modelo de visión (Gemini) | `tools/transcripcion.py` + `tools/prompts/pistas.md` | 0 filas con conteo distinto (`validar`) |
| 5 | Revisión a ojo | Claude | `tools/transcripcion.py muestra` | muestra aleatoria + todos los marcados, sin errores |
| 6 | Generar lo que descarga la app | script | `python tools/datos.py - .` | revisar crucigramas con `conflictos` > 0 |
| 7 | Publicar | Claude | git push (cuenta `Lucasvelasquezauto`) | `git status` limpio y `raw.githubusercontent` responde 200 |

## 1. Extraer el libro

`python tools/extraer_mes.py URL_DEL_LIBRO work/recortes/LIBRO` (necesita Python con `numpy`, `Pillow`, `playwright` y Chrome). Añadir el libro nuevo a las tablas de fechas de `tools/validar.py`: las fechas se deducen de los días hábiles menos los festivos que el libro salta, y se cruzan con la fecha impresa en cada página.

## 2. Respuestas

Cada página trae, abajo a la izquierda, las respuestas del crucigrama **anterior** (no del día calendario anterior). La primera página del libro trae las del último día del mes anterior; los últimos crucigramas del libro quedan **sin respuestas** hasta que sale el libro siguiente. La fecha de cada respuesta se decide por la cuadrícula, no por el calendario.

- **Lectura:** se transcribe la franja a `work/LIBRO.txt` (`sNN|horizontales|verticales`). Método actual: un modelo pequeño (Haiku) lee y Claude repasa lo que no cuadra; acierto de primera pasada ≈ 75 %.
- **Mejora propuesta, sin probar todavía:** que la lectura la haga el mismo modelo de visión que las pistas (Gemini), con el mismo esquema de lotes y avisos. **El primer mes se hace en paralelo**: Gemini lee todas las franjas y Claude lee 10 al azar; si hay más de un 5 % de palabras distintas en esas 10, se vuelve al método actual. Esta prueba no se ha hecho aún; hasta entonces el método vigente es el actual.
- **Puerta:** `python tools/validar.py work` debe quedar en **0** (cantidad y longitud de palabras iguales a las de la cuadrícula). Eso no detecta una letra cambiada por otra: por eso existe también el paso 6.
- Una palabra cuya longitud no coincide por una errata de la edición se deja con `verificado: false` y una `nota` (como 2026-01-29 y 2026-05-15).

## 3. Construir

`python tools/construir.py work .` genera `crucigramas/AAAA/*.png`, `respuestas/AAAA/*.json` e `index.json`.

## 4. Pistas

1. `python tools/transcripcion.py preparar CARPETA_TEMPORAL` crea `conteos.json` (cuántas definiciones debe tener cada fila y columna según la cuadrícula) y reparte en lotes solo las fechas **sin** transcribir.
2. Para cada lote, `tools/prompts/pistas.md` con las rutas sustituidas, enviado con `delegate` de `agy-bridge`. Los lotes corren en paralelo (unos 25 minutos para 175 crucigramas; un mes son unos 21, así que bastan unos 5). El modelo escribe un JSON por fecha en la carpeta temporal; las imágenes no pasan por el contexto de Claude.
3. `python tools/transcripcion.py validar CARPETA_TEMPORAL` comprueba que cada fila tenga el número exacto de definiciones y no haya definiciones vacías, y lista los avisos del modelo y los caracteres sospechosos. **Solo copia a `transcripciones/` las fechas que pasan.** Las que fallan se relanzan o se corrigen a mano (`tools/correcciones/AAAA-MM-DD.json`, que sustituye filas concretas).
4. Las pistas son del autor: se respetan las palabras escritas al revés, los juegos como «Correspondenci@» y las erratas. No se «corrigen».

## 5. Revisión a ojo (obligatoria)

`python tools/transcripcion.py muestra 6` elige 6 crucigramas al azar. Claude abre cada imagen y su transcripción y comprueba: (a) cada pista está en la fila o columna correcta, (b) tildes y signos, (c) nombres propios. Además se revisan **siempre** los crucigramas con avisos del modelo y los de `conflictos` > 0 del paso 6. Si en una muestra aparece un error de reparto, se amplía la muestra a 10 más. Lo corregido a mano va a `tools/correcciones/`.

## 6. Generar lo que descarga la app

`python tools/datos.py - .` une cuadrícula, pistas y respuestas en `datos/AAAA/*.json` y completa `index.json` (versión 2, con `conRespuestas`). Es también el segundo control de las respuestas: cruza cada fila con cada columna.
- Las respuestas de pistas «al revés» están publicadas al derecho y en la cuadrícula van invertidas; el script las voltea según los cruces.
- `conflictos` = casillas donde una fila y una columna discrepan. Con 0 se da por bueno. Con 1–4 se guarda la letra más fiable y la otra como `alternativas` (la app acepta cualquiera de las dos). Con más, o con palabras de longitud distinta, **se revisa la franja a mano** y, si no se resuelve, el crucigrama se publica sin respuestas (`solucion: null`): es preferible a una respuesta equivocada.
- El script avisa «FALTA transcripción de pistas» si alguna fecha no tiene.

## 7. Publicar

Commit con la identidad git configurada y push con la cuenta `Lucasvelasquezauto` (única de este proyecto; ya fijada en la configuración local del repo). Después, comprobar que `https://raw.githubusercontent.com/Lucasvelasquezauto/crossed-data/main/index.json` incluye las fechas nuevas. La app descarga el índice al abrirse, así que no hay que publicar un APK nuevo para un mes nuevo.

## Datos de referencia (primera ejecución, 2026)

- 190 crucigramas: 167 con respuestas (145 sin ningún conflicto, 22 con hasta 3), 21 sin respuestas y 2 con respuestas que no cuadran.
- Pistas: 3.800 filas con el conteo exacto; muestra a ojo de 7 crucigramas sin errores.
- Un OCR clásico (Windows o ML Kit) quedó descartado para las pistas: pierde puntos y marcadores, desplaza filas y confunde «¡» con «i».

## Derechos

Los crucigramas son de Alejandro Rivas y el repo es público: guarda solo el recorte de cada crucigrama, sin licencia concedida (ver README). No se publica la edición completa del diario.
