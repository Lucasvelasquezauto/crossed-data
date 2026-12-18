"""Para una línea `eFECHA|H|V` que no empareja: muestra, contra la cuadrícula candidata, dónde difieren las longitudes."""
import datetime as dt
import sys
from pathlib import Path
from PIL import Image
from huecos import celdas_negras, longitudes
from validar import palabras, largo

D = Path("G:/Mi unidad/Cross")


def diag(archivo, quienes):
    for linea in Path(archivo).read_text(encoding="utf-8").splitlines():
        c, h, v = linea.split("|")
        if c[1:] not in quienes:
            continue
        e = dt.date.fromisoformat(c[1:])
        ph, pv = palabras(h), palabras(v)
        lh, lv = [largo(p) for p in ph], [largo(p) for p in pv]
        # candidato: el día previo con más coincidencias
        mejor = None
        for a in range(1, 7):
            d = (e - dt.timedelta(days=a)).isoformat()
            if not (D / f"{d}.png").exists():
                continue
            eh, ev = longitudes(celdas_negras(Image.open(D / f"{d}.png").convert("RGB")))
            pts = sum(x == y for x, y in zip(eh, lh)) + sum(x == y for x, y in zip(ev, lv))
            if mejor is None or pts > mejor[0]:
                mejor = (pts, d, eh, ev)
        if not mejor:
            print(c, "sin recorte previo en el Drive"); continue
        _, d, eh, ev = mejor
        print(c, "->", d, f"(H {len(eh)}/{len(lh)}, V {len(ev)}/{len(lv)})")
        for n, esp, got, pal in (("H", eh, lh, ph), ("V", ev, lv, pv)):
            for i in range(max(len(esp), len(got))):
                x = esp[i] if i < len(esp) else None
                y = got[i] if i < len(got) else None
                if x != y:
                    ctx = " ".join(pal[max(0, i - 1):i + 2])
                    print(f"   {n}#{i+1}: esperado {x} letras, leído {y} (…{ctx}…)")
                    break


if __name__ == "__main__":
    diag(sys.argv[1], set(sys.argv[2].split(",")))
