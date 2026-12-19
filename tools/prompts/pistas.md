Tarea: transcribir con la máxima fidelidad las pistas de crucigramas en español a partir de imágenes. No modifiques nada fuera de la carpeta de salida.

Entradas:
- Imágenes: {RAIZ}/crucigramas/AAAA/AAAA-MM-DD.png (una por fecha).
- Lista de fechas a procesar: {LOTE} (una fecha por línea).
- Conteos esperados: {CONTEOS} -> {"AAAA-MM-DD": {"horizontales":[10 enteros], "verticales":[10 enteros]}}. El entero i es cuántas definiciones debe tener la fila/columna i+1.

Cada imagen tiene una cuadrícula arriba y debajo dos bloques de texto, HORIZONTALES y VERTICALES, con pistas numeradas del 1 al 10 (a veces el marcador aparece como [1].- o 1.-). Cada número agrupa 1 o más definiciones, en orden; cada definición normalmente termina en punto o en ! o ?. Algunas pistas dicen "al revés" o "de cabeza": se transcriben tal cual.

Para CADA fecha de la lista: si ya existe {SALIDA}/AAAA-MM-DD.json sáltala. Si no, abre la imagen, MÍRALA (no uses OCR clásico ni inventes) y escribe ese archivo con exactamente esta forma:
{"horizontales": [[defs de 1],[defs de 2],...,[defs de 10]], "verticales": [... 10 listas ...]}
Reglas: texto exacto con tildes, ñ, mayúsculas y signos ¿? ¡! correctos; sin el marcador numérico; sin resumir ni corregir el contenido aunque parezca un error del autor (incluidas palabras escritas al revés a propósito); una definición por elemento; si una definición termina en ! o ? no añadas punto después. La fila i debe tener el número de definiciones que indica el archivo de conteos; si el texto de la imagen no cuadra con el conteo, respeta la imagen y añade al final del JSON un campo "avisos": ["fila H7: ..."]. Si el borde de la imagen corta palabras, complétalas por contexto y anótalo en "avisos".
Procesa TODAS las fechas de la lista sin detenerte. Al terminar, responde solo con el número de archivos escritos y las fechas con avisos.
