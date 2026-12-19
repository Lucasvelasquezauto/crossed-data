"""Ficha de cada respuesta dudosa para resolverla con la pista: las palabras cuya longitud no coincide con la cuadrícula.
Por cada una muestra la lectura, la longitud que exige la cuadrícula, la pista de esa fila o columna y las letras que ya
fijan las palabras que la cruzan. Solo sirve de apoyo: la decisión de cambiar una palabra no se toma aquí.
Uso:  python tools/respuestas_dudosas.py [AAAA-MM-DD ...]   (sin fechas: todas las que tengan verificado=false)"""
import json, sys
from pathlib import Path

RAIZ = Path(".")

def palabras(g, horizontal):
    """[(fila_o_col, inicio, largo)] en el orden en que van las respuestas."""
    out = []
    for a in range(10):
        linea = g[a] if horizontal else "".join(g[r][a] for r in range(10)); pos = 0
        for w in linea.split("#"):
            if len(w) >= 2: out.append((a, pos, len(w)))
            pos += len(w) + 1
    return out

def ficha(fecha):
    r = json.loads((RAIZ / "respuestas" / fecha[:4] / f"{fecha}.json").read_text(encoding="utf-8")); g = r["cuadricula"]
    if not r.get("horizontales"): return
    tr = RAIZ / "transcripciones" / f"{fecha}.json"; pistas = json.loads(tr.read_text(encoding="utf-8")) if tr.exists() else None
    mapa = {}
    for horiz, clave in ((True, "horizontales"), (False, "verticales")):
        for (a, ini, largo), p in zip(palabras(g, horiz), r[clave]):
            p = p.replace(" ", "").upper()
            if len(p) == largo:
                for j, ch in enumerate(p): mapa[(a, ini + j) if horiz else (ini + j, a)] = ch
    for horiz, clave in ((True, "horizontales"), (False, "verticales")):
        for k, ((a, ini, largo), p) in enumerate(zip(palabras(g, horiz), r[clave])):
            if len(p.replace(" ", "")) == largo: continue
            celdas = [(a, ini + j) if horiz else (ini + j, a) for j in range(largo)]
            patron = "".join(mapa.get(c, "?") for c in celdas)
            print(f"{fecha} {'H' if horiz else 'V'}{a + 1} (palabra n.º {k + 1}): leída «{p}» ({len(p.replace(' ', ''))} letras), la cuadrícula pide {largo}")
            print(f"   letras fijadas por las palabras que la cruzan: {patron}" + ("  (se lee de derecha a izquierda si la pista dice «al revés»)" if True else ""))
            if pistas: print("   pistas de esa fila/columna:", pistas[clave][a])

def main():
    fechas = sys.argv[1:] or [f.stem for f in sorted((RAIZ / "respuestas").glob("*/*.json")) if not json.loads(f.read_text(encoding="utf-8")).get("verificado")]
    for f in fechas: ficha(f)

if __name__ == "__main__": main()
