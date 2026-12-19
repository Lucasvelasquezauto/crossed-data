"""Construye datos/AAAA/AAAA-MM-DD.json (cuadrícula, pistas y solución por casilla) para la app.

Entradas: respuestas/AAAA/*.json (cuadrícula verificada y respuestas por palabra) y los JSON del OCR por lotes
(carpeta con AAAA-MM-DD.json: cuadricula, horizontales, verticales). Uso:  python tools/datos.py CARPETA_OCR [RAIZ]
"""
import json, re, sys, unicodedata
from pathlib import Path

def norm(s):
    """Mayúsculas sin acentos (la Ñ se conserva) y solo letras."""
    s = s.upper().replace("Ñ", "\u0001")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("\u0001", "Ñ")
    return re.sub(r"[^A-ZÑ]", "", s)

def runs(grid, vertical):
    """Palabras de 2+ casillas en orden de lectura: (línea, desde, hasta)."""
    out = []
    for line in range(10):
        start = None
        for i in range(11):
            ch = ("#" if i == 10 else (grid[i][line] if vertical else grid[line][i]))
            if ch != "#" and start is None: start = i
            if ch == "#" and start is not None:
                if i - 1 > start: out.append((line, start, i - 1))
                start = None
    return out

REVES = re.compile(r"al rev[eé]s|de cabeza|al contrario|invertid|reverso|en reversa", re.I)

def _discrepancias(h_rs, v_rs, hw, vw):
    H, V = {}, {}
    for (line, a, b), w in zip(h_rs, hw):
        for k, ch in zip(range(a, b + 1), w): H[(line, k)] = ch
    for (line, a, b), w in zip(v_rs, vw):
        for k, ch in zip(range(a, b + 1), w): V[(k, line)] = ch
    return sum(1 for p in H if p in V and H[p] != V[p])

def orientar(h_rs, v_rs, hw, vw, hdefs=None, vdefs=None):
    """Las respuestas de los clues 'al revés' se publican en su forma normal, pero en la cuadrícula van escritas al revés.
    Voltea cada palabra que reduzca las discrepancias entre filas y columnas; si no hay cruces que decidan, manda la pista."""
    hw, vw = list(hw), list(vw)
    mejor = _discrepancias(h_rs, v_rs, hw, vw); mejora = True
    while mejora and mejor > 0:
        mejora = False
        for W in (hw, vw):
            for i in range(len(W)):
                W[i] = W[i][::-1]; c = _discrepancias(h_rs, v_rs, hw, vw)
                if c < mejor: mejor = c; mejora = True
                else: W[i] = W[i][::-1]
    # Desempates por la pista: palabras que ningún cruce obliga a un sentido
    for W, rs, defs in ((hw, h_rs, hdefs), (vw, v_rs, vdefs)):
        if not defs: continue
        for i in range(len(W)):
            if W[i] == W[i][::-1]: continue
            base = _discrepancias(h_rs, v_rs, hw, vw)
            W[i] = W[i][::-1]; volteada = _discrepancias(h_rs, v_rs, hw, vw); W[i] = W[i][::-1]
            if volteada != base: continue
            line = rs[i][0]; j = sum(1 for x in rs[:i] if x[0] == line)
            textos = defs[line] if line < len(defs) else []
            if j < len(textos) and REVES.search(textos[j]): W[i] = W[i][::-1]
    return hw, vw

def solucion(grid, hs, vs, hdefs=None, vdefs=None):
    """Solución por casilla a partir de las respuestas por palabra.

    Devuelve (principal, alternativa, conflictos) o None si no cuadran los recuentos o las longitudes.
    Donde la palabra horizontal y la vertical discrepan (errores de transcripción) se elige la letra de la
    palabra con menos discrepancias y se guarda la otra como alternativa válida ('.' = sin alternativa)."""
    h_rs, v_rs = runs(grid, False), runs(grid, True)
    if len(h_rs) != len(hs) or len(v_rs) != len(vs): return None
    hs = [norm(w) for w in hs]; vs = [norm(w) for w in vs]
    if any(len(w) != b - a + 1 for (l, a, b), w in zip(h_rs, hs)) or any(len(w) != b - a + 1 for (l, a, b), w in zip(v_rs, vs)): return None
    hs, vs = orientar(h_rs, v_rs, hs, vs, hdefs, vdefs)
    H = [[None] * 10 for _ in range(10)]; V = [[None] * 10 for _ in range(10)]
    hid = [[None] * 10 for _ in range(10)]; vid = [[None] * 10 for _ in range(10)]
    for tabla, ids, rs, words, vertical in ((H, hid, h_rs, hs, False), (V, vid, v_rs, vs, True)):
        for n, ((line, a, b), w) in enumerate(zip(rs, words)):
            for k, ch in zip(range(a, b + 1), w):
                r, c = (k, line) if vertical else (line, k)
                tabla[r][c] = ch; ids[r][c] = n
    malas_h, malas_v = {}, {}
    for r in range(10):
        for c in range(10):
            if H[r][c] and V[r][c] and H[r][c] != V[r][c]:
                malas_h[hid[r][c]] = malas_h.get(hid[r][c], 0) + 1
                malas_v[vid[r][c]] = malas_v.get(vid[r][c], 0) + 1
    principal, alterna, n = [], [], 0
    for r in range(10):
        pr, al = "", ""
        for c in range(10):
            if grid[r][c] == "#": pr += "#"; al += "."; continue
            h, v = H[r][c], V[r][c]
            if h and v and h != v:
                n += 1
                if malas_v[vid[r][c]] > malas_h[hid[r][c]]: pr += h; al += v
                else: pr += v if malas_v[vid[r][c]] < malas_h[hid[r][c]] else h; al += h if malas_v[vid[r][c]] < malas_h[hid[r][c]] else v
            else: pr += h or v or "?"; al += "."
        principal.append(pr); alterna.append(al)
    return principal, alterna, n

# ---- Pistas: texto del OCR de Windows (español) -> definiciones por fila/columna ----

_DIG = {1: "[1lI|]", 10: "(?:10|1[0O]|[lI|][0O])"}
_SEP = r"\s*[\])]?\s*[.,:]?\s*[-\u2013\u2014]"

def _marcadores(bloque):
    """[(k, inicio, fin)] de los marcadores '1.-'..'10.-' que se encuentran, en orden creciente (puede faltar alguno)."""
    out, desde = [], 0
    for k in range(1, 11):
        m = re.compile(r"(?<![\dA-Za-z])[\[(]?\s*" + _DIG.get(k, str(k)) + _SEP).search(bloque, desde)
        if m: out.append((k, m.start(), m.end())); desde = m.end()
    return out

_LIMITES = re.compile(r"(?<=[.?!\u00bb])\s+")

def _partir(texto, n):
    """Parte el texto en exactamente n definiciones eligiendo las fronteras más probables; None si no se puede."""
    if n <= 1: return [texto.strip()]
    cortes = [m.end() for m in _LIMITES.finditer(texto)]
    if len(cortes) < n - 1: return None
    def fuerza(c):
        sig = texto[c:c + 1]; antes = texto[:c].rstrip().rsplit(" ", 1)[-1].rstrip(".?!")
        f = 2 if (sig.isupper() or sig.isdigit() or sig in "\u00bf\u00a1\"\u201c\u00ab") else 0
        return f - (1 if len(antes) <= 2 else 0)
    while len(cortes) > n - 1:
        cortes.remove(min(cortes, key=lambda c: (fuerza(c), c)))
    puntos = [0] + cortes + [len(texto)]
    return [texto[puntos[i]:puntos[i + 1]].strip() for i in range(len(puntos) - 1)]

def definiciones_de_bloque(bloque, cuenta):
    """cuenta[i] = palabras de 2+ letras de la línea i. Devuelve (lista de 10 listas de definiciones, problemas)."""
    marcas = _marcadores(bloque)
    res, problemas = [None] * 10, []
    if not marcas: marcas = [(1, 0, 0)]   # sin marcadores: se reparte el bloque entero según las palabras de cada línea
    if marcas[0][0] > 1: marcas = [(1, 0, 0)] + marcas   # el OCR perdió el primer marcador: el texto inicial es de la pista 1
    for idx, (k, ini, fin) in enumerate(marcas):
        hasta = marcas[idx + 1][1] if idx + 1 < len(marcas) else len(bloque)
        sig_k = marcas[idx + 1][0] if idx + 1 < len(marcas) else 11
        lineas = list(range(k - 1, sig_k - 1))
        total = sum(max(cuenta[i], 1) for i in lineas)
        partes = _partir(bloque[fin:hasta].strip(), total)
        if partes is None: problemas.append(f"{k}: {total} def. / {bloque[fin:hasta][:80]}"); partes = [bloque[fin:hasta].strip()]
        if len(lineas) == 1:
            res[lineas[0]] = partes if len(partes) == max(cuenta[lineas[0]], 1) else [" ".join(partes)]
        else:
            j = 0
            for i in lineas:
                q = max(cuenta[i], 1); res[i] = partes[j:j + q] if len(partes) == total else [" ".join(partes)]; j += q
    for i in range(10):
        if res[i] is None: problemas.append(f"falta {i + 1}"); res[i] = [""]
    return res, problemas

def pistas_de_texto(texto, grid):
    """(horizontales, verticales, problemas): cada una es una lista de 10 listas de definiciones; None si no hay encabezados."""
    t = re.sub(r"\s+", " ", texto)
    mh = re.search(r"HORIZONTAL", t, re.I); mv = re.search(r"VERTICAL", t, re.I)
    if not mh or not mv or mv.start() < mh.start(): return None
    probs, salida = [], []
    for bloque, vertical in ((t[mh.end():mv.start()], False), (t[mv.end():], True)):
        rs = runs(grid, vertical)
        cuenta = [sum(1 for x in rs if x[0] == linea) for linea in range(10)]
        r, pr = definiciones_de_bloque(bloque, cuenta)
        salida.append([[limpiar(d) for d in x] for x in r]); probs += [("V " if vertical else "H ") + x for x in pr]
    return salida[0], salida[1], probs

_NO_LO = r"(?!a\u00f1os|de |veces|por |km|metros|mil|millones|d\u00edas|siglos|puntos|euros|d\u00f3lares|pesos|%|goles|dedos|minutos|horas|a\u00f1o)"

def limpiar(pista):
    """Arreglos seguros de confusiones típicas del OCR."""
    pista = re.sub(r"\s+", " ", pista).strip()
    pista = re.sub(r"^(ES|EI|EL\])\s+(?=[A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1\u00bf\u00a1])", "", pista) if not pista.startswith("EI ") else pista
    pista = re.sub(r"\bEI\b", "El", pista)
    pista = re.sub(r"<<\s*|\u00ab\s*", "\u00ab", pista); pista = re.sub(r"\s*>>|\s*\u00bb", "\u00bb", pista)   # comillas
    pista = re.sub(r"[A-Za-z]?\d{1,2}\]\s*\.?\s*-?\s*", " ", pista)   # restos de marcadores como t5].-
    pista = re.sub(r"(?<=[a-z\u00e1\u00e9\u00ed\u00f3\u00fa]),(?=[a-z\u00e1\u00e9\u00ed\u00f3\u00fa])", "", pista)
    pista = re.sub(r"\bi([A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1][^!.]{0,40}!)", "\u00a1\\1", pista)   # «¡» leído como "i"
    pista = re.sub(r"([!?])\.(?=\s|$)", r"\1", pista)
    pista = re.sub(r"\bA1\b", "Al", pista).replace("@", "a").replace("_", "")
    pista = re.sub(r"\b([A-Z\u00c1\u00c9\u00cd\u00d3\u00da]),([a-z\u00e1\u00e9\u00ed\u00f3\u00fa]{3,})", r"\1\2", pista)
    pista = re.sub(r"(?<=[a-z\u00e1\u00e9\u00ed\u00f3\u00fa])9(?=[a-z\u00e1\u00e9\u00ed\u00f3\u00fa])", "g", pista)
    pista = re.sub(r"(?<=[a-z\u00e1\u00e9\u00ed\u00f3\u00fa])9\b", "e", pista)
    pista = re.sub(r"\bI(os|as|a)\b", lambda m: "l" + m.group(1), pista)
    pista = re.sub(r"\s*[\[(]\s*\d{1,2}\s*[\])1IJ]?\s*\.\s*-\s*", " ", pista)   # marcadores sueltos dentro del texto
    pista = re.sub(r"\b10 (?=[\u00ab\"\u201c])", "lo ", pista)
    pista = re.sub(r"\b10 " + _NO_LO + r"(?=[a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1])", "lo ", pista)
    return pista.strip()

MAX_CONFLICTOS = 4   # por encima, o con una palabra de longitud distinta, decide Lucas (el script solo avisa)

def main():
    ocr_dir = Path(sys.argv[1]); raiz = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
    n = dict(ok=0, sinsol=0, conflicto=0, sinpistas=0, defs_ok=0, defs_mal=0)
    revisar = []; decisiones = []
    for rf in sorted((raiz / "respuestas").glob("*/*.json")):
        fecha = rf.stem
        tf = ocr_dir / (fecha + ".txt")
        r = json.loads(rf.read_text(encoding="utf-8"))
        grid = r["cuadricula"]
        d = {"fecha": fecha, "cuadricula": grid, "horizontales": None, "verticales": None, "solucion": None, "verificado": False}
        hay_tr = (raiz / "transcripciones" / (fecha + ".json")).exists()
        pt = pistas_de_texto(tf.read_text(encoding="utf-8"), grid) if (tf.exists() and not hay_tr) else None
        if hay_tr: pass   # las pistas vienen de la transcripción (más abajo)
        elif not pt: n["sinpistas"] += 1; revisar.append((fecha, "SIN TRANSCRIPCIÓN NI OCR"))
        else:
            d["horizontales"], d["verticales"] = pt[0], pt[1]
            for pr in pt[2]: n["defs_mal"] += 1; revisar.append((fecha, pr))
        tr = raiz / "transcripciones" / (fecha + ".json")   # lectura de la imagen por un modelo de visión: sustituye al OCR
        if tr.exists():
            v = json.loads(tr.read_text(encoding="utf-8"))
            def _fino(t):
                t = re.sub(r"\s+", " ", t).strip(); t = re.sub(r"([!?])\.$", r"\1", t)
                return re.sub(r"\u00ab\s+", "\u00ab", re.sub(r"\s+\u00bb", "\u00bb", t))
            d["horizontales"] = [[_fino(t) for t in fila] for fila in v["horizontales"]]
            d["verticales"] = [[_fino(t) for t in fila] for fila in v["verticales"]]
            if "avisos" in v: d["avisos_pistas"] = v["avisos"]
        corr = Path(__file__).parent / "correcciones" / (fecha + ".json")   # filas corregidas a mano mirando la imagen
        if corr.exists() and d["horizontales"]:
            for clave in ("horizontales", "verticales"):
                for fila, defs in json.loads(corr.read_text(encoding="utf-8")).get(clave, {}).items(): d[clave][int(fila) - 1] = defs
        if r.get("horizontales") and r.get("verticales"):
            res = solucion(grid, r["horizontales"], r["verticales"], d["horizontales"], d["verticales"])
            if res is None: d["aviso"] = "las respuestas no cuadran con la cuadrícula"; n["conflicto"] += 1; decisiones.append((fecha, "las respuestas no cuadran con la cuadrícula (longitud de alguna palabra)"))
            else:
                d["solucion"], d["alternativas"], conflictos = res
                d["conflictos"] = conflictos; d["verificado"] = bool(r.get("verificado")); n["ok"] += 1
                if conflictos > MAX_CONFLICTOS: decisiones.append((fecha, f"{conflictos} casillas donde fila y columna discrepan (máximo tolerado: {MAX_CONFLICTOS})"))
                n["limpias" if conflictos == 0 else ("pocas" if conflictos <= 4 else "muchas")] = n.get("limpias" if conflictos == 0 else ("pocas" if conflictos <= 4 else "muchas"), 0) + 1
        else: n["sinsol"] += 1
        out = raiz / "datos" / fecha[:4] / (fecha + ".json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    # index.json: ruta de los datos y si el crucigrama trae respuestas
    idx_path = raiz / "index.json"; idx = json.loads(idx_path.read_text(encoding="utf-8"))
    for e in idx["crucigramas"]:
        dj = json.loads((raiz / "datos" / e["fecha"][:4] / (e["fecha"] + ".json")).read_text(encoding="utf-8"))
        e["datos"] = f"datos/{e['fecha'][:4]}/{e['fecha']}.json"; e["conRespuestas"] = dj["solucion"] is not None
    idx["version"] = 2
    idx_path.write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
    print(n)
    for a, b in revisar:
        if b.startswith("SIN TRANSCRIPCIÓN"): print("FALTA transcripción de pistas:", a)
    if decisiones:
        print("\n=== REQUIEREN DECISIÓN DE LUCAS (el script no decide; avisar y esperar) ===")
        for a, b in decisiones: print("  ", a, "-", b)
    if ocr_dir.is_dir(): Path(ocr_dir / "_revisar.txt").write_text("\n".join(f"{a}\t{b}" for a, b in revisar), encoding="utf-8")
    return 2 if decisiones else 0

if __name__ == "__main__":
    sys.exit(main())
