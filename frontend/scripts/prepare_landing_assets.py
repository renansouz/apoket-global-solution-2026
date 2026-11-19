#!/usr/bin/env python3
"""Prepara os assets da landing do APOKET.

Rodar na raiz do repositório:  python3 frontend/scripts/prepare_landing_assets.py

Gera:
  - frontend/src/features/landing/data/landingMap.js   (96 distritos simplificados em SVG path)
  - frontend/src/assets/landing/lupa/*.webp            (8 expressões da Lupa em 640 px, sem perdas)
  - frontend/src/assets/landing/apoket-logo-trim.png   (logo sem margem transparente)

Os arquivos originais nunca são alterados.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

FRONTEND = Path(__file__).resolve().parents[1]
GEOJSON = FRONTEND / 'public' / 'data' / 'districts.geojson'
MAP_OUT = FRONTEND / 'src' / 'features' / 'landing' / 'data' / 'landingMap.js'
LUPA_SRC = FRONTEND / 'src' / 'assets' / 'lupa'
LUPA_OUT = FRONTEND / 'src' / 'assets' / 'landing' / 'lupa'
LOGO_SRC = FRONTEND / 'src' / 'assets' / 'brand' / 'apoket-logo.png'
LOGO_OUT = FRONTEND / 'src' / 'assets' / 'landing' / 'apoket-logo-trim.png'

MAP_HEIGHT = 1000.0
SIMPLIFY_TOLERANCE = 1.2  # em unidades do viewBox (~1 px na tela)
LUPA_WIDTH = 640

# Posições-alvo dos dois pontos como fração do mapa (x, y). Só composição visual.
POINT_TARGETS = {'origin': (0.40, 0.30), 'need': (0.60, 0.72)}


def polygons(geometry):
    if geometry['type'] == 'Polygon':
        return [geometry['coordinates']]
    if geometry['type'] == 'MultiPolygon':
        return geometry['coordinates']
    raise ValueError(f"Geometria não suportada: {geometry['type']}")


def simplify(points, tolerance):
    """Ramer-Douglas-Peucker iterativo."""
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = points[a]
        bx, by = points[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy)
        far, far_index = 0.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            if norm == 0:
                dist = math.hypot(px - ax, py - ay)
            else:
                dist = abs(dy * (px - ax) - dx * (py - ay)) / norm
            if dist > far:
                far, far_index = dist, i
        if far_index != -1 and far > tolerance:
            keep[far_index] = True
            stack.append((a, far_index))
            stack.append((far_index, b))
    return [p for p, k in zip(points, keep) if k]


def ring_centroid(ring):
    area2 = 0.0
    cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        cross = x0 * y1 - x1 * y0
        area2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(area2) < 1e-9:
        return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring), 0.0
    return cx / (3 * area2), cy / (3 * area2), abs(area2) / 2


def num(value):
    text = f'{value:.1f}'
    return text[:-2] if text.endswith('.0') else text


def path_from(points):
    return 'M' + 'L'.join(f'{num(x)} {num(y)}' for x, y in points) + 'Z'


def build_map():
    geo = json.loads(GEOJSON.read_text(encoding='utf-8'))
    features = geo['features']

    lons, lats = [], []
    for feature in features:
        for poly in polygons(feature['geometry']):
            for ring in poly:
                for point in ring:
                    lons.append(point[0])
                    lats.append(point[1])
    min_lon, max_lon, min_lat, max_lat = min(lons), max(lons), min(lats), max(lats)
    k = math.cos(math.radians((min_lat + max_lat) / 2))
    scale = MAP_HEIGHT / (max_lat - min_lat)
    width = (max_lon - min_lon) * k * scale

    def project(point):
        return ((point[0] - min_lon) * k * scale, (max_lat - point[1]) * scale)

    districts, centroids = [], []
    for feature in features:
        props = feature['properties']
        code, name = str(props['cd_dist']), props['nm_dist']
        parts, best = [], None
        for poly in feature_polygons(feature):
            for ring in poly:
                projected = [project(p) for p in ring]
                simple = simplify(projected, SIMPLIFY_TOLERANCE)
                if len(simple) < 4:
                    simple = projected
                parts.append(path_from(simple))
            outer = [project(p) for p in poly[0]]
            centroid = ring_centroid(outer)
            if best is None or centroid[2] > best[2]:
                best = centroid
        districts.append({'code': code, 'name': name, 'd': ''.join(parts)})
        centroids.append((code, name, best[0], best[1]))

    points, used = {}, set()
    for key, (fx, fy) in POINT_TARGETS.items():
        tx, ty = fx * width, fy * MAP_HEIGHT
        candidates = [c for c in centroids if c[0] not in used]
        code, name, x, y = min(candidates, key=lambda c: math.hypot(c[2] - tx, c[3] - ty))
        used.add(code)
        points[key] = {'x': round(x, 1), 'y': round(y, 1), 'code': code}
        print(f'  ponto {key}: distrito {name} ({code}) em ({x:.1f}, {y:.1f})')

    payload = (
        '// GERADO por frontend/scripts/prepare_landing_assets.py a partir de public/data/districts.geojson.\n'
        '// Não editar à mão: rode o script novamente.\n'
        f'export const MAP_VIEWBOX = {json.dumps({"width": round(width, 1), "height": MAP_HEIGHT}, ensure_ascii=False)};\n'
        f'export const MAP_POINTS = {json.dumps(points, ensure_ascii=False)};\n'
        f'export const MAP_DISTRICTS = {json.dumps(districts, ensure_ascii=False)};\n'
    )
    MAP_OUT.parent.mkdir(parents=True, exist_ok=True)
    MAP_OUT.write_text(payload, encoding='utf-8')
    print(f'Mapa: {len(districts)} distritos, viewBox {width:.1f} x {MAP_HEIGHT:.0f}, {MAP_OUT.stat().st_size / 1024:.1f} KB')


def feature_polygons(feature):
    return polygons(feature['geometry'])


def build_lupa(image_module):
    LUPA_OUT.mkdir(parents=True, exist_ok=True)
    for src in sorted(LUPA_SRC.glob('lupa-*.png')):
        with image_module.open(src) as im:
            im = im.convert('RGBA')
            height = round(im.height * LUPA_WIDTH / im.width)
            im = im.resize((LUPA_WIDTH, height), image_module.LANCZOS)
            out = LUPA_OUT / f'{src.stem}.webp'
            im.save(out, 'WEBP', lossless=True, quality=100, method=6)
        print(f'  {out.name}: {out.stat().st_size / 1024:.0f} KB ({src.stat().st_size / 1024:.0f} KB no original)')


def build_logo(image_module):
    with image_module.open(LOGO_SRC) as im:
        im = im.convert('RGBA')
        mask = im.getchannel('A').point(lambda a: 255 if a > 8 else 0)
        bbox = mask.getbbox()
        if bbox is None:
            print('  Logo totalmente transparente?')
            return
        crop = im.crop(bbox)
        LOGO_OUT.parent.mkdir(parents=True, exist_ok=True)
        crop.save(LOGO_OUT, optimize=True)

    total = dark = orange = light = 0
    for r, g, b, a in crop.getdata():
        if a < 200:
            continue
        total += 1
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        if r > 200 and g < 150:
            orange += 1
        elif lum < 70:
            dark += 1
        elif lum > 200:
            light += 1
    pct = lambda n: f'{100 * n / total:.1f}%' if total else 'n/d'
    print(f'  original {im.width}x{im.height} -> recortado {crop.width}x{crop.height} (bbox {bbox})')
    print(f'  pixels opacos: laranja {pct(orange)} | escuros {pct(dark)} | claros {pct(light)}')
    print('  (pixels escuros relevantes = há partes do logo que somem sobre fundo escuro)')


def main():
    print('1/3 Mapa dos distritos')
    build_map()
    try:
        from PIL import Image
    except ImportError:
        print('Pillow não instalado. Rode: python3 -m pip install pillow  e execute o script de novo.')
        return
    print('2/3 Lupa em WebP')
    build_lupa(Image)
    print('3/3 Logo recortado')
    build_logo(Image)


if __name__ == '__main__':
    main()