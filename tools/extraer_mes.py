"""Extrae de un libro mensual de FlipHTML5 (pasatiempos de ADN) los recortes del crucigrama
y de la franja de respuestas de cada página. La lectura de la fecha y de las respuestas
(imágenes -> texto) la hace Claude viendo los recortes; ver README.

Uso:  python extraer_mes.py URL_DEL_LIBRO CARPETA_DE_TRABAJO
"""
import io
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ANCHO_SALIDA = 830    # ancho de los recortes que la app procesa
MARGEN_ARRIBA = 0.04  # celdas sobre la línea superior de la cuadrícula (sin números de columna)


def lista_de_paginas(url):
    """El visor trae la lista de páginas codificada; se lee del objeto que él mismo decodifica."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch(channel="chrome", headless=True)
        pag = nav.new_page()
        pag.goto(url, wait_until="domcontentloaded", timeout=60000)
        pag.wait_for_function("Array.isArray(window.fliphtml5_pages) && window.fliphtml5_pages.length > 0", timeout=60000)
        crudas = pag.evaluate("window.fliphtml5_pages.map(p => p.n)")
        nav.close()
    rutas = []
    for n in crudas:
        n = n[0] if isinstance(n, list) else n
        rutas.append(n if n.startswith("files/") else f"files/large/{n}")
    return rutas


def descargar(url_base, ruta):
    req = urllib.request.Request(f"{url_base}/{ruta}", headers={"User-Agent": "Mozilla/5.0"})
    return Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=60).read())).convert("RGB")


def encontrar_cuadricula(img):
    """Caja (x0, y0, x1, y1) de la cuadrícula 10×10: el único grupo de 11 líneas horizontales del mismo largo
    y separadas un décimo de su largo (el sudoku tiene 10, las carpas 9, las sumas 5)."""
    oscuro = np.asarray(img.convert("L")) < 150
    alto, ancho = oscuro.shape
    min_largo = int(ancho * 0.15)

    tramos = []  # (y, x0, x1) de cada tramo horizontal oscuro largo
    for y in range(alto):
        fila = np.concatenate(([0], oscuro[y].astype(np.int8), [0]))
        cambios = np.diff(fila)
        for a, b in zip(np.flatnonzero(cambios == 1), np.flatnonzero(cambios == -1)):
            if b - a >= min_largo:
                tramos.append((y, int(a), int(b)))

    grupos = []  # tramos con el mismo inicio y fin (±8 px)
    for y, a, b in tramos:
        for g in grupos:
            if abs(g["a"] - a) <= 8 and abs(g["b"] - b) <= 8:
                g["ys"].append(y)
                break
        else:
            grupos.append({"a": a, "b": b, "ys": [y]})

    mejor = None
    for g in grupos:
        lineas = []  # filas consecutivas = una sola línea gruesa
        for y in sorted(g["ys"]):
            if lineas and y - lineas[-1][-1] <= 3:
                lineas[-1].append(y)
            else:
                lineas.append([y])
        centros = [sum(l) / len(l) for l in lineas]
        paso = (g["b"] - g["a"]) / 10
        for i, inicio in enumerate(centros):
            actual, cuenta = inicio, 1
            while cuenta < 11:
                sig = [c for c in centros if abs(c - (actual + paso)) <= paso * 0.12]
                if not sig:
                    break
                actual, cuenta = sig[0], cuenta + 1
            if cuenta == 11 and (mejor is None or g["b"] - g["a"] > mejor[2] - mejor[0]):
                mejor = (g["a"], int(inicio), g["b"], int(actual))
    return mejor


def recortar_crucigrama(img, caja):
    """Desde la línea superior de la cuadrícula (sin los números de columna) y los números de fila (izquierda)
    hasta el final de las pistas: el mismo recorte que hace el usuario en el celular."""
    x0, y0, x1, y1 = caja
    celda = (x1 - x0) / 10
    oscuro = np.asarray(img.convert("L")) < 128
    alto, ancho = oscuro.shape
    arriba = max(0, int(y0 - MARGEN_ARRIBA * celda))

    # Fin de las pistas: la primera franja en blanco de más de una celda después del texto
    # (mirando solo el ancho de la cuadrícula, para no tropezar con lo que haya al lado)
    ultima_tinta, blanco = y1, 0
    for y in range(y1 + 2, alto):
        if oscuro[y, x0:x1].sum() >= 2:
            ultima_tinta, blanco = y, 0
        else:
            blanco += 1
            if blanco > celda and ultima_tinta > y1 + celda * 0.5:
                break
    if ultima_tinta - y1 < 3 * celda:
        return None  # no hay bloque de pistas debajo: no es el crucigrama
    abajo = min(alto, int(ultima_tinta + 0.3 * celda))

    # Bordes laterales: desde la cuadrícula hacia afuera mientras haya tinta (números de fila, pistas);
    # el primer hueco en blanco separa el crucigrama de lo que tenga al lado (p. ej. el sudoku)
    con_tinta = oscuro[arriba:abajo].sum(axis=0) >= 2
    hueco = max(4, int(0.15 * celda))

    def borde(desde, paso):
        x, ultimo, blanco = desde, desde, 0
        while 0 <= x < ancho and abs(x - desde) <= 2 * celda:
            if con_tinta[x]:
                ultimo, blanco = x, 0
            else:
                blanco += 1
                if blanco >= hueco:
                    break
            x += paso
        return ultimo

    izq = max(0, int(borde(x0, -1) - 0.1 * celda))
    der = min(ancho, int(borde(x1 - 1, +1) + 0.1 * celda))

    recorte = img.crop((izq, arriba, der, abajo))
    if recorte.width < ANCHO_SALIDA:
        escala = ANCHO_SALIDA / recorte.width
        recorte = recorte.resize((ANCHO_SALIDA, round(recorte.height * escala)), Image.LANCZOS)
    return recorte


def franja_respuestas(img, caja):
    """Texto pequeño "Horizontales: ... Verticales: ..." al pie, a la izquierda de la columna del crucigrama."""
    x0 = caja[0]
    oscuro = np.asarray(img.convert("L")) < 150
    alto = oscuro.shape[0]
    zona = oscuro[:, : x0 - 20]
    filas = np.flatnonzero(zona.sum(axis=1) > 0)
    fin = int(filas.max()) + 12
    return img.crop((int(img.width * 0.13), max(0, fin - 130), int(img.width * 0.46), min(alto, fin)))


def main():
    url, carpeta = sys.argv[1].rstrip("/"), Path(sys.argv[2])
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = lista_de_paginas(url + "/")
    print(len(rutas), "páginas")
    for i, ruta in enumerate(rutas, 1):
        img = descargar(url, ruta)
        img.crop((0, int(img.height * 0.08), int(img.width * 0.45), int(img.height * 0.22))).save(carpeta / f"p{i:02d}_cabecera.png")
        caja = encontrar_cuadricula(img)
        if not caja:
            print(f"p{i:02d}: sin crucigrama (portada u otra página)")
            continue
        rec = recortar_crucigrama(img, caja)
        if rec:
            rec.save(carpeta / f"p{i:02d}_crucigrama.png")
        franja_respuestas(img, caja).save(carpeta / f"p{i:02d}_respuestas.png")
        print(f"p{i:02d}: ok {rec.size if rec else 'sin recorte'}")
    hoja_lectura(carpeta)


def hoja_lectura(carpeta):
    """Una imagen por lote de páginas: fecha + franja de respuestas, para que Claude las transcriba."""
    pares = []
    for f in sorted(carpeta.glob("p*_respuestas.png")):
        n = f.name[:3]
        fecha = Image.open(carpeta / f"{n}_cabecera.png")
        fecha = fecha.crop((100, 60, 800, 175))
        resp = Image.open(f)
        fila = Image.new("RGB", (max(700, resp.width), 120 + resp.height + 6), "white")
        fila.paste(fecha, (0, 0))
        fila.paste(resp, (0, 120))
        pares.append((n, fila))
    for k in range(0, len(pares), 5):
        lote = pares[k:k + 5]
        hoja = Image.new("RGB", (max(f.width for _, f in lote), sum(f.height for _, f in lote)), "white")
        y = 0
        for _, f in lote:
            hoja.paste(f, (0, y))
            y += f.height
        hoja.save(carpeta / f"lectura_{lote[0][0]}-{lote[-1][0]}.png")


if __name__ == "__main__":
    main()
