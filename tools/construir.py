"""Genera los archivos publicables del repo a partir de work/ (recortes + respuestas transcritas y validadas).

Uso:  python construir.py CARPETA_WORK CARPETA_REPO
Escribe crucigramas/AAAA/AAAA-MM-DD.png, respuestas/AAAA/AAAA-MM-DD.json e index.json.
"""
import json
import sys
from pathlib import Path

from PIL import Image

from huecos import celdas_negras
import validar
from validar import PAGINAS, leer, OCT, NOV, DIC, palabras, resolver_diarias


def main(work, repo, drive=None):
    work, repo = Path(work), Path(repo)
    drive = Path(drive) if drive else None
    todo = {}
    todo.update(leer(work / "oct.txt", "oct", OCT))
    todo.update(leer(work / "nov.txt", "nov", NOV))
    todo.update(leer(work / "dic.txt", "dic", DIC))
    casi = {}
    if drive:
        # ediciones diarias de ADN (enero-septiembre): primero las lecturas hechas a mano (rehacer), luego las demás
        validar.CASI.clear()
        for nombre in ("diarias.txt", "rehacer.txt"):
            if (work / nombre).exists():
                ok, _ = resolver_diarias(work / nombre, drive)
                for f, hv in ok.items():
                    if f not in todo or nombre == "rehacer.txt" and f not in leer(work / "oct.txt", "oct", OCT):
                        todo.setdefault(f, hv) if nombre == "diarias.txt" else todo.__setitem__(f, hv)
        for f, hv in validar.CASI.items():
            if f not in todo:
                todo[f] = hv
                casi[f] = "Una palabra no coincide en longitud con la cuadrícula (posible errata impresa o lectura dudosa)."
    del_drive = sorted(p.stem for p in drive.glob("20??-??-??.png")) if drive else []
    fechas = {}
    for fecha in sorted(set(todo) | set(PAGINAS) | set(del_drive)):
        anio = fecha[:4]
        entrada = {"fecha": fecha}
        origen = None
        if fecha in PAGINAS:
            libro, k = PAGINAS[fecha]
            origen = work / "recortes" / libro / f"p{k:02d}_crucigrama.png"
        elif fecha in del_drive:
            origen = drive / f"{fecha}.png"
        if origen is not None:
            if origen.exists():
                img = Image.open(origen).convert("L")
                destino = repo / "crucigramas" / anio / f"{fecha}.png"
                destino.parent.mkdir(parents=True, exist_ok=True)
                img.quantize(16, dither=Image.Dither.NONE).save(destino, optimize=True)  # 16 grises: ~150 KB en vez de ~260 KB
                entrada["imagen"] = f"crucigramas/{anio}/{fecha}.png"
                m = celdas_negras(Image.open(origen).convert("RGB"))
                cuadricula = ["".join("#" if c else "." for c in fila) for fila in m]
        if fecha in todo or "imagen" in entrada:
            h, v = map(palabras, todo[fecha]) if fecha in todo else (None, None)
            datos = {"fecha": fecha, "horizontales": h, "verticales": v}
            if "imagen" in entrada and h is not None and fecha not in casi:
                datos["cuadricula"] = cuadricula  # '#' casilla negra, '.' casilla blanca; filas de arriba a abajo
                datos["verificado"] = True        # las longitudes de las palabras coinciden con la cuadrícula
            else:
                datos["verificado"] = False
                if fecha in casi:
                    datos["nota"] = casi[fecha]
                if "imagen" in entrada:
                    datos["cuadricula"] = cuadricula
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
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
