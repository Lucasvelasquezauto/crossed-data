Tarea: transcribir franjas de respuestas de crucigramas en español. No modifiques nada fuera de la carpeta de salida.

Entradas: las imágenes `lectura_pNN-pMM.png` de {CARPETA} (las genera `tools/extraer_mes.py`). Cada imagen apila bloques; cada bloque tiene arriba una cabecera con la fecha de la edición (a veces cortada) y debajo una franja de texto pequeño con "Horizontales: ..." y "Verticales: ...", con las palabras separadas por punto.

Para CADA bloque (de arriba abajo) MIRA la imagen (no uses OCR clásico) y escribe un JSON en {SALIDA}/pNN.json (NN = número de página; la hoja lectura_p02-p06 contiene p02,p03,p04,p05,p06 en ese orden). Forma exacta:
{"horizontales": ["palabra", ...], "verticales": ["palabra", ...], "dudas": [{"palabra": "lo leído", "alternativa": "otra lectura posible o vacío", "motivo": "por qué dudas"}]}
Reglas: texto exacto con tildes y mayúsculas como están impresos; una palabra por elemento (las de varias palabras, como "Santa Fe", son un solo elemento); no inventes ni corrijas; en "dudas" pon SOLO las palabras cuya lectura no es segura (letra poco nítida, tilde dudosa, letras pegadas), con la lectura alternativa más probable. Si no dudas de ninguna, lista vacía. Al terminar responde solo con el número de archivos escritos.
