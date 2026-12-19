"""Convierte las lecturas de Gemini (pNN.json) al formato de work/LIBRO.txt (`sNN|horizontales|verticales`).
Uso:  python tools/gem_a_work.py CARPETA_GEM work/LIBRO.txt
Lista además las palabras que el modelo marcó como dudosas ("dudas"), que hay que resolver con la pista (ver PROCESO_MENSUAL.md)."""
import json, sys
from pathlib import Path

def main():
    carpeta, salida = Path(sys.argv[1]), Path(sys.argv[2]); lineas = []; dudas = []
    for f in sorted(carpeta.glob("p*.json")):
        g = json.loads(f.read_text(encoding="utf-8")); n = int(f.stem[1:])
        un = lambda L: ". ".join(x.strip(" .") for x in L) + "."
        lineas.append(f"s{n:02d}|{un(g['horizontales'])}|{un(g['verticales'])}")
        for d in g.get("dudas", []): dudas.append((f.stem, d))
    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(len(lineas), "franjas escritas en", salida)
    for p, d in dudas: print(f"  DUDA {p}: leyó «{d.get('palabra')}», alternativa «{d.get('alternativa', '')}» ({d.get('motivo', '')})")

if __name__ == "__main__": main()
