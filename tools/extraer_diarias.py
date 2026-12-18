"""Franjas de respuestas de las ediciones diarias de ADN (FlipHTML5, cuenta azxlo), para los meses sin libro mensual.

Uso:  python extraer_diarias.py ESTADO.json CARPETA_SALIDA DESDE HASTA
ESTADO.json: registro {"ediciones": {nombre: {"fecha": "AAAA-MM-DD", "estado": "ok"}}} (lo dejó el script viejo de Crossed).
Guarda e<fecha>_respuestas.png y hojas de lectura de 5 franjas con la fecha de la edición escrita encima.
La franja de la edición E trae las respuestas del crucigrama anterior a E.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from extraer_mes import descargar, encontrar_cuadricula, lista_de_paginas

BASE = "https://online.fliphtml5.com/azxlo"


ALTA = False  # franja más alta (270 px) para las ediciones cuyo diseño se desplaza


def franja(img, caja):
    x0, y0, x1, y1 = caja
    if ALTA:
        return img.crop((int(img.width * 0.04), y1 + 400, int(img.width * 0.47), y1 + 670))
    return img.crop((int(img.width * 0.04), y1 + 470, int(img.width * 0.47), y1 + 600))


def main():
    estado, salida, desde, hasta = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    salida.mkdir(parents=True, exist_ok=True)
    ed = json.load(open(estado, encoding="utf-8"))["ediciones"]
    por_fecha = {}
    for nombre, v in ed.items():
        if v.get("estado") == "ok" and v.get("fecha") and desde <= v["fecha"] <= hasta:
            por_fecha[v["fecha"]] = nombre
    solo = set(sys.argv[5].split(",")) if len(sys.argv) > 5 else None
    global ALTA
    ALTA = solo is not None
    for fecha in sorted(por_fecha):
        if solo is not None and fecha not in solo:
            continue
        destino = salida / f"e{fecha}_respuestas.png"
        if destino.exists():
            continue
        url = f"{BASE}/{por_fecha[fecha]}"
        try:
            rutas = lista_de_paginas(url + "/")
            for ruta in reversed(rutas):
                img = descargar(url, ruta)
                caja = encontrar_cuadricula(img)
                if caja:
                    franja(img, caja).save(destino)
                    print(fecha, "ok", flush=True)
                    break
            else:
                print(fecha, "sin crucigrama", flush=True)
        except Exception as e:
            print(fecha, "ERROR", e, flush=True)


def hojas(carpeta, por_hoja=5):
    carpeta = Path(carpeta)
    fuente = ImageFont.truetype("arial.ttf", 34)
    archivos = sorted(carpeta.glob("e*_respuestas.png"))
    for k in range(0, len(archivos), por_hoja):
        lote = archivos[k:k + por_hoja]
        ims = [Image.open(f) for f in lote]
        ancho = max(i.width for i in ims)
        alto = sum(i.height + 44 for i in ims)
        hoja = Image.new("RGB", (ancho, alto), "white")
        d, y = ImageDraw.Draw(hoja), 0
        for f, i in zip(lote, ims):
            d.text((6, y + 4), "EDICIÓN " + f.name[1:11], fill=(200, 0, 0), font=fuente)
            hoja.paste(i, (0, y + 44))
            y += i.height + 44
        hoja.save(carpeta / f"hoja_{lote[0].name[1:11]}.png")


if __name__ == "__main__":
    if sys.argv[1] == "hojas":
        hojas(sys.argv[2])
    else:
        main()
