"""Lee la cuadrícula de un recorte y devuelve la longitud de cada palabra (para validar respuestas)."""
import numpy as np
from PIL import Image
from extraer_mes import encontrar_cuadricula


def celdas_negras(img):
    caja = encontrar_cuadricula(img)
    x0, y0, x1, y1 = caja
    gris = np.asarray(img.convert("L"))
    cw, ch = (x1 - x0) / 10, (y1 - y0) / 10
    m = np.zeros((10, 10), bool)
    for f in range(10):
        for c in range(10):
            cy, cx = int(y0 + (f + .5) * ch), int(x0 + (c + .5) * cw)
            m[f, c] = gris[cy - 6:cy + 7, cx - 6:cx + 7].mean() < 60
    return m


def longitudes(m):
    """(horizontales, verticales): longitudes de las palabras de 2+ letras en orden de lectura."""
    def tramos(filas):
        out = []
        for fila in filas:
            n = 0
            for negra in list(fila) + [True]:
                if negra:
                    if n >= 2:
                        out.append(n)
                    n = 0
                else:
                    n += 1
        return out
    return tramos(m), tramos(m.T)


if __name__ == "__main__":
    import sys
    m = celdas_negras(Image.open(sys.argv[1]).convert("RGB"))
    print(longitudes(m))
