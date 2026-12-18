"""Genera los archivos publicables del repo a partir de work/ (recortes + respuestas transcritas y validadas).

Uso:  python construir.py CARPETA_WORK CARPETA_REPO
Escribe crucigramas/AAAA/AAAA-MM-DD.png, respuestas/AAAA/AAAA-MM-DD.json e index.json.
"""
import json
import sys
from pathlib import Path

from PIL import Image

from huecos import celdas_negras
from validar import PAGINAS, leer, OCT, NOV, DIC, palabras


def main(work, repo):
    work, repo = Path(work), Path(repo)
    todo = {}
    todo.update(leer(work / "oct.txt", "oct", OCT))
    todo.update(leer(work / "nov.txt", "nov", NOV))
    todo.update(leer(work / "dic.txt", "dic", DIC))
    fechas = {}
    for fecha in sorted(set(todo) | set(PAGINAS)):
        anio = fecha[:4]
        entrada = {"fecha": fecha}
        if fecha in PAGINAS:
            libro, k = PAGINAS[fecha]
            origen = work / "recortes" / libro / f"p{k:02d}_crucigrama.png"
            if origen.exists():
                img = Image.open(origen).convert("L")
                destino = repo / "crucigramas" / anio / f"{fecha}.png"
                destino.parent.mkdir(parents=True, exist_ok=True)
                img.quantize(16, dither=Image.Dither.NONE).save(destino, optimize=True)  # 16 grises: ~150 KB en vez de ~260 KB
                entrada["imagen"] = f"crucigramas/{anio}/{fecha}.png"
                m = celdas_negras(Image.open(origen).convert("RGB"))
                cuadricula = ["".join("#" if c else "." for c in fila) for fila in m]
        if fecha in todo:
            h, v = map(palabras, todo[fecha])
            datos = {"fecha": fecha, "horizontales": h, "verticales": v}
            if "imagen" in entrada:
                datos["cuadricula"] = cuadricula  # '#' casilla negra, '.' casilla blanca; filas de arriba a abajo
                datos["verificado"] = True        # las longitudes de las palabras coinciden con la cuadrícula
            else:
                datos["verificado"] = False
            destino = repo / "respuestas" / anio / f"{fecha}.json"
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            entrada["respuestas"] = f"respuestas/{anio}/{fecha}.json"
        fechas[fecha] = entrada
    (repo / "index.json").write_text(
        json.dumps({"version": 1, "crucigramas": list(fechas.values())}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    print(len(fechas), "fechas")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
