"""Compara las respuestas transcritas con las longitudes que exige cada cuadrícula."""
import json
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image

from huecos import celdas_negras, longitudes

OCT = ["2026-10-%02d" % d for d in (1, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 19, 20, 21, 22, 23, 26, 27, 28, 29, 30)]
NOV = [None] + ["2026-11-%02d" % d for d in (3, 4, 5, 6, 9, 10, 11, 12, 13, 17, 18, 19, 20, 23, 24, 25, 26, 27, 30)]
DIC = [None] + ["2026-12-%02d" % d for d in (1, 2, 3, 4, 7, 9, 10, 11, 14, 15, 16, 17, 18)]
# página (1..n) de cada fecha; las fechas son únicas entre libros
PAGINAS = {}
for libro, fechas in (("oct", OCT), ("nov", NOV), ("dic", DIC)):
    for i, f in enumerate(fechas, 1):
        if f:
            PAGINAS[f] = (libro, i)
# la franja de la página k (k>1 en nov, k>=1 en oct) corresponde al crucigrama de la página k-1
ANTERIOR = {"oct": {1: "2026-09-30"}, "nov": {2: "2026-10-30"}, "dic": {2: "2026-11-30"}}


def leer(archivo, libro, fechas):
    out = {}
    for linea in Path(archivo).read_text(encoding="utf-8").splitlines():
        clave, h, v = linea.split("|")
        if clave.startswith("s"):
            k = int(clave[1:])
            fecha = ANTERIOR[libro].get(k) or fechas[k - 2]
        else:
            fecha = clave
        out[fecha] = (h, v)
    return out


CASI = {}  # fecha -> (h, v) con una sola palabra de longitud distinta a la cuadrícula


def resolver_diarias(archivo, drive):
    """Líneas `eAAAA-MM-DD|H|V` (franja de la edición E = respuestas del crucigrama anterior a E).
    La fecha del crucigrama se decide por la cuadrícula: entre los recortes del Drive de los 6 días previos a E,
    el que tenga las mismas longitudes de palabra. Devuelve (resultado, sin_pareja)."""
    import datetime as dt
    from PIL import Image
    from huecos import celdas_negras, longitudes
    drive = Path(drive)
    cache = {}

    def lon(fecha):
        if fecha not in cache:
            f = drive / f"{fecha}.png"
            cache[fecha] = longitudes(celdas_negras(Image.open(f).convert("RGB"))) if f.exists() else None
        return cache[fecha]

    ok, sin = {}, []
    for linea in Path(archivo).read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        clave, h, v = linea.split("|")
        e = dt.date.fromisoformat(clave[1:])
        lh, lv = [largo(p) for p in palabras(h)], [largo(p) for p in palabras(v)]
        buenos = []
        for atras in range(1, 7):
            d = (e - dt.timedelta(days=atras)).isoformat()
            if lon(d) == (lh, lv):
                buenos.append(d)
        if len(buenos) == 1:
            ok[buenos[0]] = (h, v)
        else:
            # casi: mismas cantidades y una sola palabra con longitud distinta (posible errata impresa o lectura dudosa)
            casi_ = []
            for atras in range(1, 7):
                d = (e - dt.timedelta(days=atras)).isoformat()
                esp = lon(d)
                if esp and len(esp[0]) == len(lh) and len(esp[1]) == len(lv):
                    dif = sum(x != y for x, y in zip(esp[0], lh)) + sum(x != y for x, y in zip(esp[1], lv))
                    if dif == 1:
                        casi_.append(d)
            if len(casi_) == 1 and not buenos:
                CASI[casi_[0]] = (h, v)
            else:
                sin.append((clave, buenos))
    return ok, sin


def palabras(texto):
    return [p.strip() for p in texto.split(".") if p.strip()]


def largo(p):
    s = unicodedata.normalize("NFD", p)
    return len(re.sub(r"[^A-Za-zñÑ]", "", "".join(c for c in s if unicodedata.category(c) != "Mn" or c == "\u0303")))


def main(work, drive=None):
    work = Path(work)
    todo = {}
    todo.update(leer(work / "oct.txt", "oct", OCT))
    todo.update(leer(work / "nov.txt", "nov", NOV))
    todo.update(leer(work / "dic.txt", "dic", DIC))
    malos = 0
    for fecha in sorted(todo):
        h, v = map(palabras, todo[fecha])
        if fecha in PAGINAS:
            libro, k = PAGINAS[fecha]
            crop = work / "recortes" / libro / f"p{k:02d}_crucigrama.png"
        elif drive and (Path(drive) / f"{fecha}.png").exists():
            crop = Path(drive) / f"{fecha}.png"
        else:
            print(fecha, "sin cuadrícula (solo respuestas):", len(h), "H", len(v), "V")
            continue
        eh, ev = longitudes(celdas_negras(Image.open(crop).convert("RGB")))
        lh, lv = [largo(p) for p in h], [largo(p) for p in v]
        ok = lh == eh and lv == ev
        if not ok:
            malos += 1
            print(fecha, "DIFIERE")
            for nombre, esp, got, pal in (("H", eh, lh, h), ("V", ev, lv, v)):
                if esp != got:
                    print(f"  {nombre}: esperado {len(esp)} palabras, leídas {len(got)}")
                    for i in range(max(len(esp), len(got))):
                        e = esp[i] if i < len(esp) else None
                        g = got[i] if i < len(got) else None
                        if e != g:
                            print(f"    #{i+1}: esperado {e}, leído {g} ({pal[i] if i < len(pal) else '-'})")
                            break
        else:
            print(fecha, "ok")
    print("con diferencias:", malos, "de", len(todo))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
