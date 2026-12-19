# Proceso mensual de crucigramas nuevos

Se ejecuta a fin de mes, con Claude como director y Gemini (vía `agy-bridge`) como lector de imágenes. Cada paso tiene un **control de calidad**: no se pasa al siguiente hasta cumplirlo. Todo parte del libro mensual de Alejandro Rivas en FlipHTML5.

## Resumen

| # | Paso | Quién | Herramienta | Control de calidad (puerta) |
|---|------|-------|-------------|------------------------------|
| 1 | Bajar el libro y recortar crucigramas y franjas de respuestas | script | `tools/extraer_mes.py` | cada página da un recorte; la fecha cuadra con la impresa |
| 2 | Leer las **respuestas** de las franjas | Gemini + pista en las dudas | `tools/prompts/respuestas.md`, `gem_a_work.py`, `respuestas_dudosas.py` | `tools/validar.py work` en **0** diferencias de longitud |
| 3 | Construir imágenes, respuestas e índice | script | `tools/construir.py work .` | los archivos nuevos aparecen en `index.json` |
| 4 | Leer las **pistas** de cada crucigrama | modelo de visión (Gemini) | `tools/transcripcion.py` + `tools/prompts/pistas.md` | 0 filas con conteo distinto (`validar`) |
| 5 | Revisión a ojo | Claude | `tools/transcripcion.py muestra` | muestra aleatoria + todos los marcados, sin errores |
| 6 | Generar lo que descarga la app | script | `python tools/datos.py - .` | código de salida 0; si es 2, **decide Lucas** |
| 7 | Publicar | Claude | git push (cuenta `Lucasvelasquezauto`) | `git status` limpio y `raw.githubusercontent` responde 200 |

## 1. Extraer el libro

`python tools/extraer_mes.py URL_DEL_LIBRO work/recortes/LIBRO` (necesita Python con `numpy`, `Pillow`, `playwright` y Chrome). Añadir el libro nuevo a las tablas de fechas de `tools/validar.py`: las fechas se deducen de los días hábiles menos los festivos que el libro salta, y se cruzan con la fecha impresa en cada página.

## 2. Respuestas

Cada página trae, abajo a la izquierda, las respuestas del crucigrama **anterior** (no del día calendario anterior). La primera página del libro trae las del último día del mes anterior; los últimos crucigramas del libro quedan **sin respuestas** hasta que sale el libro siguiente. La fecha de cada respuesta se decide por la cuadrícula, no por el calendario.

**Lector: Gemini** (modelo de visión, vía `agy-bridge`). Prueba hecha con el libro de diciembre de 2026 contra las respuestas ya verificadas: **462 de 462 palabras idénticas**, frente a ≈ 75 % de acierto de la primera pasada de Haiku. Por eso sustituye al método anterior (Haiku + repaso de Claude).

1. `extraer_mes.py` deja en la carpeta del libro las hojas `lectura_pNN-pMM.png` (fecha + franja de respuestas de 5 páginas por hoja).
2. `tools/prompts/respuestas.md` (con las rutas sustituidas) se envía con `delegate`. Gemini escribe un `pNN.json` por página, con las palabras y una lista `dudas` de las que no lee con seguridad.
3. `python tools/gem_a_work.py CARPETA_GEM work/LIBRO.txt` lo convierte al formato de `work/` y lista las dudas.
4. **Dudas: se resuelven solo las dudosas y con la pista.** Para cada palabra marcada como dudosa por el modelo, o cuya longitud no coincide con la cuadrícula, se consulta la pista de esa fila o columna y las letras que ya fijan las palabras que la cruzan (`python tools/respuestas_dudosas.py FECHA` imprime esa ficha). Las palabras sin duda no se tocan.
5. **Puerta:** `python tools/validar.py work` en **0** diferencias de longitud. Eso no detecta una letra cambiada por otra: por eso existe también el paso 6.
6. Si tras consultar la pista una palabra sigue sin cuadrar, no se inventa: se informa a Lucas (ver paso 6).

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
- `conflictos` = casillas donde una fila y una columna discrepan. Con 0 se da por bueno. Con 1–4 se guarda la letra más fiable y la otra como `alternativas` (la app acepta cualquiera de las dos).
- **Más de 4 conflictos, o una palabra de longitud distinta a la cuadrícula: Claude NO decide.** El script termina con código de salida 2 y un bloque «REQUIEREN DECISIÓN DE LUCAS». Claude entonces (a) prepara la ficha de cada caso con `tools/respuestas_dudosas.py`, (b) le cuenta a Lucas qué pasa, qué dicen la pista y los cruces y qué propone, y (c) espera su decisión. Nada se publica como definitivo para ese crucigrama hasta entonces.
- El script avisa «FALTA transcripción de pistas» si alguna fecha no tiene.

## 7. Publicar

Commit con la identidad git configurada y push con la cuenta `Lucasvelasquezauto` (única de este proyecto; ya fijada en la configuración local del repo). Después, comprobar que `https://raw.githubusercontent.com/Lucasvelasquezauto/crossed-data/main/index.json` incluye las fechas nuevas. La app descarga el índice al abrirse, así que no hay que publicar un APK nuevo para un mes nuevo.

## Datos de referencia (primera ejecución, 2026)

- 190 crucigramas: 169 con respuestas (147 sin ningún conflicto, 22 con hasta 3) y 21 sin respuestas (su libro siguiente no se encontró). Las dos que no cuadraban (2026-01-29 «Olerías» y 2026-05-15 «Datea») se resolvieron con la pista y los cruces y las confirmó Lucas.
- Pistas: 3.800 filas con el conteo exacto; muestra a ojo de 7 crucigramas sin errores.
- Un OCR clásico (Windows o ML Kit) quedó descartado para las pistas: pierde puntos y marcadores, desplaza filas y confunde «¡» con «i».

## Derechos

Los crucigramas son de Alejandro Rivas y el repo es público: guarda solo el recorte de cada crucigrama, sin licencia concedida (ver README). No se publica la edición completa del diario.
