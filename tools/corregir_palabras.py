"""Corrige errores de OCR de una sola letra usando el propio corpus: una palabra que aparece una vez y que, cambiando una letra
por otra con la que el OCR suele confundirla, se convierte en una palabra frecuente (>= MIN_FREC apariciones).
Uso: python tools/corregir_palabras.py RAIZ [--aplicar]   (sin --aplicar solo lista los cambios)"""
import json, re, sys, glob, collections
from pathlib import Path

PARES = ["gq", "gp", "ij", "il", "o0"]
CONF = collections.defaultdict(set)
for a, b in PARES: CONF[a].add(b); CONF[b].add(a)
MIN_FREC = 6
PAL = re.compile(r"[A-Za-z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1\u00fc]{4,}")

def main():
    raiz = Path(sys.argv[1]); aplicar = "--aplicar" in sys.argv
    ficheros = sorted(glob.glob(str(raiz / "datos" / "*" / "*.json")))
    datos = {f: json.loads(Path(f).read_text(encoding="utf-8")) for f in ficheros}
    frec = collections.Counter()
    for d in datos.values():
        for k in ("horizontales", "verticales"):
            for linea in d[k]:
                for t in linea: frec.update(w.lower() for w in PAL.findall(t))
    def candidata(w):
        wl = w.lower(); opciones = set()
        for i, ch in enumerate(wl):
            for alt in CONF.get(ch, ()):
                c = wl[:i] + alt + wl[i + 1:]
                if frec.get(c, 0) >= MIN_FREC: opciones.add(c)
        return opciones.pop() if len(opciones) == 1 else None
    cambios = []
    for f, d in datos.items():
        for k in ("horizontales", "verticales"):
            for i, linea in enumerate(d[k]):
                for j, t in enumerate(linea):
                    def sust(m):
                        w = m.group(0)
                        if frec[w.lower()] > 1: return w
                        c = candidata(w)
                        if not c: return w
                        c = c.capitalize() if w[0].isupper() else c
                        cambios.append((Path(f).stem, k[0].upper() + str(i + 1), w, c)); return c
                    linea[j] = PAL.sub(sust, t)
        if aplicar: Path(f).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    for c in cambios: print(*c)
    print(len(cambios), "cambios", "(aplicados)" if aplicar else "(sin aplicar)")

if __name__ == "__main__": main()
