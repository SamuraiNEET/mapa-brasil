"""Ajusta os pontos de ônibus à calçada: 1 m para fora do meio-fio, do lado da rua em que o ponto já está.
Uso: python3 pontos.py pontos_original.parquet segment.parquet terminais.parquet saida.parquet"""
import sys, re, json, math, unicodedata
import numpy as np, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc, shapely
from shapely import STRtree, wkb
from shapely.geometry import Point, LineString
orig, seg, term, saida = sys.argv[1:5]
FOLGA = 1.0
# largura total desenhada, em metros (a mesma tabela LARGURA de mapa-brasil.js)
LARG = dict(motorway=11, trunk=10.5, primary=10, secondary=9.5, tertiary=9, unclassified=8, residential=8, living_street=8, unknown=8, busway=8, service=4.5)
LAT0, LNG0 = -20.47, -54.62
KX, KY = 111320*math.cos(math.radians(LAT0)), 110574.0
M = lambda a: np.column_stack([(a[:, 0]-LNG0)*KX, (a[:, 1]-LAT0)*KY])
p = pq.read_table(orig); P = shapely.from_wkb(p['geometry'].to_numpy(zero_copy_only=False)); xy = M(shapely.get_coordinates(P))
b = shapely.total_bounds(P); m = .01
f = pq.ParquetFile(seg); vias = []
for i in range(f.num_row_groups):
    bb = f.read_row_group(i, columns=['bbox'])['bbox'].combine_chunks()
    x0, x1, y0, y1 = (bb.field(k).to_numpy(zero_copy_only=False) for k in ('xmin', 'xmax', 'ymin', 'ymax'))
    ok = (x1 > b[0]-m) & (x0 < b[2]+m) & (y1 > b[1]-m) & (y0 < b[3]+m)
    if not ok.any(): continue
    t = f.read_row_group(i, columns=['class', 'subtype', 'names', 'geometry', 'access_restrictions', 'road_flags', 'subclass']).filter(pa.array(ok))
    for r in t.to_pylist():
        if r['subtype'] != 'road' or r['class'] not in LARG: continue
        w = LARG[r['class']] * (.65 if r['subclass'] == 'link' else 1)
        c = M(shapely.get_coordinates(wkb.loads(r['geometry'])))
        vias.append((LineString(c), w/2, (r['names'] or {}).get('primary') or '', r['class']))
G = np.array([v[0] for v in vias], object); T = STRtree(G)
TIRA = set('rua r avenida av alameda al travessa tv rodovia rod estrada praca pca dos das do da de e doutor dr dra general gen marechal mal senador sen presidente pres coronel cel professor prof capitao cap tenente ten ponto terminal peg facil'.split())
def pal(s): return {w for w in re.findall(r'[a-z]+', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()) if len(w) > 1 and w not in TIRA}
terms = [shapely.transform(g, M) for g in shapely.from_wkb(pq.read_table(term)['geometry'].to_numpy(zero_copy_only=False))]
novo = xy.copy(); cont = dict(ajustados=0, longe_de_rua=0, no_eixo=0, desviados=0, outro_lado=0, sem_vaga=0); marca = []; info = []
def livre(q, menos):
    pt = Point(q)
    return all(k == menos or G[k].distance(pt) >= vias[k][1] + .45 for k in T.query(pt.buffer(8)))
for i, a in enumerate(xy):
    pt = Point(a); nome = pal(p['nome'][i].as_py() or ''); best = None
    for k in T.query(pt.buffer(45)):
        d = G[k].distance(pt); v = vias[k]
        if d > 45: continue
        s = d - (25 if nome and v[2] and len(nome & pal(v[2])) >= min(2, len(pal(v[2])) or 9) else 0) + (40 if v[3] == 'service' else 0)
        if best is None or s < best[0]: best = (s, k, d)
    if best is None: cont['longe_de_rua'] += 1; info.append(None); continue
    _, k, d = best; g, h, _, _ = vias[k]; at = g.project(pt)
    def base(u):
        A = np.array(g.interpolate(max(0, u-1.5)).coords[0]); B = np.array(g.interpolate(min(g.length, u+1.5)).coords[0]); t = (B-A)/(np.hypot(*(B-A)) or 1)
        return np.array(g.interpolate(u).coords[0]), t, np.array([-t[1], t[0]])
    c, t, n = base(at); lado = float(np.dot(a-c, n))
    if abs(lado) < .3 and d < .3: cont['no_eixo'] += 1
    lado = 1 if lado > 0 else -1; q = c + n*lado*(h+FOLGA)
    if not livre(q, k):
        achou = None
        for s in [x*z for x in range(2, 41, 2) for z in (1, -1)]:
            if 0 <= at+s <= g.length:
                c2, _, n2 = base(at+s); q2 = c2 + n2*lado*(h+FOLGA)
                if livre(q2, k): achou = q2; break
        if achou is not None: q = achou; cont['desviados'] += 1
        else:
            for s in [0]+[x*z for x in range(2, 31, 2) for z in (1, -1)]:
                if 0 <= at+s <= g.length:
                    c2, _, n2 = base(at+s); q2 = c2 - n2*lado*(h+FOLGA)
                    if livre(q2, k): achou = q2; break
            if achou is not None: q = achou; cont['outro_lado'] += 1; marca.append(i)
            else: cont['sem_vaga'] += 1; marca.append(i)
    novo[i] = q; cont['ajustados'] += 1; info.append((k, h))
lng, lat = novo[:, 0]/KX+LNG0, novo[:, 1]/KY+LAT0
pq.write_table(p.set_column(p.schema.get_field_index('geometry'), 'geometry', pa.array(shapely.to_wkb(shapely.points(lng, lat)), pa.binary())).replace_schema_metadata(p.schema.metadata), saida)
# conferência independente
dent = lambda A: sum(any(G[k].distance(Point(a)) < vias[k][1] for k in T.query(Point(a).buffer(8))) for a in A)
desl = np.hypot(*(novo-xy).T); fio = [G[f[0]].distance(Point(a))-f[1] for a, f in zip(novo, info) if f]
print(json.dumps(dict(cont, vias=len(vias), dentro_da_rua_antes=dent(xy), dentro_da_rua_depois=dent(novo), deslocamento_p50_p95_max=[round(float(x), 1) for x in np.percentile(desl, [50, 95, 100])],
  distancia_do_meio_fio_p1_p50_p99=[round(float(x), 2) for x in np.percentile(fio, [1, 50, 99])], em_terminal=sum(any(t.contains(Point(a)) for t in terms if t.geom_type.endswith('Polygon')) for a in novo)), ensure_ascii=False, indent=1))
print([p['nome'][i].as_py() for i in marca[:12]])
