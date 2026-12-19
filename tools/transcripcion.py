"""Control de calidad de las transcripciones de pistas (lectura de la imagen por un modelo de visión).

  python tools/transcripcion.py preparar SALIDA [--lotes N]   conteos esperados y lotes de las fechas sin transcribir
  python tools/transcripcion.py validar  SALIDA               comprueba lo escrito en SALIDA y lo copia a transcripciones/
  python tools/transcripcion.py muestra  [N]                  elige N crucigramas al azar para revisarlos a ojo contra la imagen
Todo parte de respuestas/ (de ahí sale la cuadrícula) y se ejecuta desde la raíz del repo."""
import json, random, re, sys, shutil
from pathlib import Path

RAIZ = Path(".")

def conteos(grid):
    h = [max(1, sum(1 for w in fila.split("#") if len(w) >= 2)) for fila in grid]
    v = [max(1, sum(1 for w in "".join(grid[r][c] for r in range(10)).split("#") if len(w) >= 2)) for c in range(10)]
    return {"horizontales": h, "verticales": v}

def fechas():
    return {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((RAIZ / "respuestas").glob("*/*.json"))}

def preparar(salida, lotes=4):
    salida.mkdir(parents=True, exist_ok=True)
    todas = fechas(); hechas = {f.stem for f in (RAIZ / "transcripciones").glob("*.json")}
    pend = [f for f in todas if f not in hechas]
    (salida / "conteos.json").write_text(json.dumps({f: conteos(todas[f]["cuadricula"]) for f in todas}), encoding="utf-8")
    for i in range(lotes): (salida / f"lote{i + 1}.txt").write_text("\n".join(pend[i::lotes]), encoding="utf-8")
    print(f"{len(pend)} crucigramas sin transcribir en {lotes} lotes. Prompt: tools/prompts/pistas.md")
    print("Sustituye {RAIZ} {LOTE} {CONTEOS} {SALIDA} y lanza un delegate de agy-bridge por lote (4 en paralelo).")

AVISO_ASCII = re.compile(r"[<>|_\\\[\]{}~^]|\d[A-Za-z]{2,}|\b[A-Za-z]\d\b")
def validar(salida):
    todas = fechas(); cont = json.loads((salida / "conteos.json").read_text(encoding="utf-8")); mal = []; avisos = []
    for f in sorted(salida.glob("20*.json")):
        fe = f.stem
        try: v = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e: mal.append((fe, "JSON inválido")); continue
        if fe not in cont: mal.append((fe, "fecha desconocida")); continue
        ok = True
        for k in ("horizontales", "verticales"):
            if not isinstance(v.get(k), list) or len(v[k]) != 10: mal.append((fe, f"{k}: no son 10 filas")); ok = False; continue
            for i in range(10):
                if len(v[k][i]) != cont[fe][k][i]: mal.append((fe, f"{k[0].upper()}{i + 1}: {len(v[k][i])} definiciones, se esperaban {cont[fe][k][i]}")); ok = False
                for t in v[k][i]:
                    if not t.strip(): mal.append((fe, f"{k[0].upper()}{i + 1}: definición vacía")); ok = False
                    elif AVISO_ASCII.search(t): avisos.append((fe, f"{k[0].upper()}{i + 1}: carácter sospechoso en «{t[:60]}»"))
        if v.get("avisos"): avisos.append((fe, "avisos del modelo: " + "; ".join(v["avisos"])))
        if ok: shutil.copy(f, RAIZ / "transcripciones" / f.name)
    print(f"{len(mal)} problemas (esas fechas NO se copian), {len(avisos)} avisos")
    for x in mal: print("  ERROR", *x)
    for x in avisos: print("  aviso", *x)
    return 1 if mal else 0

def muestra(n=6):
    fe = sorted(fechas()); random.shuffle(fe)
    print("Revisar a ojo contra la imagen (reparto por fila y texto):")
    for f in sorted(fe[:n]): print(f"  crucigramas/{f[:4]}/{f}.png   vs   transcripciones/{f}.json")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == "preparar": preparar(Path(a[1]), int(a[a.index("--lotes") + 1]) if "--lotes" in a else 4)
    elif a[0] == "validar": sys.exit(validar(Path(a[1])))
    elif a[0] == "muestra": muestra(int(a[1]) if len(a) > 1 else 6)
    else: sys.exit(__doc__)
