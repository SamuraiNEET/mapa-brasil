"""Ajusta os pontos de ônibus à calçada: 1 m para fora do meio-fio, do lado da rua em que o ponto já está.
Em avenida de pistas separadas, o ponto que caiu do lado do canteiro vai para a direita do sentido da pista.
Uso: python3 pontos.py pontos_original.parquet segment.parquet terminais.parquet saida.parquet [saida.json]
O JSON leva também o sentido do trânsito em cada ponto (b, em graus), que o app usa para escolher os pontos da linha."""
import sys, re, json, math, unicodedata
import numpy as np, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc, shapely
from shapely import STRtree, wkb
from shapely.geometry import Point, LineString
orig, seg, term, saida = sys.argv[1:5]; saida_json = sys.argv[5] if len(sys.argv) > 5 else None
FOLGA = 1.0
# largura total desenhada, em metros (a mesma tabela LARGURA de mapa-brasil.js)
LARG = dict(motorway=11, trunk=10.5, primary=10, secondary=9.5, tertiary=9, unclassified=8, residential=8, living_street=8, unknown=8, busway=8, service=4.5)
LAT0, LNG0 = -20.47, -54.62
KX, KY = 111320*math.cos(math.radians(LAT0)), 110574.0
M = lambda a: np.column_stack([(a[:, 0]-LNG0)*KX, (a[:, 1]-LAT0)*KY])
p = pq.read_table(orig); P = shapely.from_wkb(p['geometry'].to_numpy(zero_copy_only=False)); xy = M(shapely.get_coordinates(P))
b = shapely.total_bounds(P); m = .01
def mao(r):
    """1 = mão única no sentido do traçado, -1 = no contrário, 0 = mão dupla"""
    for a in r['access_restrictions'] or []:
        w = a.get('when') or {}; modos = w.get('mode'); trecho = a.get('between')
        if a['access_type'] != 'denied' or not w.get('heading') or w.get('during') or w.get('using') or w.get('recognized') or w.get('vehicle'): continue
        if modos and not {'vehicle', 'motor_vehicle', 'car', 'bus'} & set(modos): continue
        if trecho and trecho[1]-trecho[0] < .5: continue
        return 1 if w['heading'] == 'backward' else -1
    return 0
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
        vias.append((LineString(c), w/2, (r['names'] or {}).get('primary') or '', r['class'], mao(r)))
G = np.array([v[0] for v in vias], object); T = STRtree(G)
TIRA = set('rua r avenida av alameda al travessa tv rodovia rod estrada praca pca dos das do da de e doutor dr dra general gen marechal mal senador sen presidente pres coronel cel professor prof capitao cap tenente ten ponto terminal peg facil'.split())
def pal(s): return {w for w in re.findall(r'[a-z]+', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()) if len(w) > 1 and w not in TIRA}
terms = [shapely.transform(g, M) for g in shapely.from_wkb(pq.read_table(term)['geometry'].to_numpy(zero_copy_only=False))]
rumo = {}; novo = xy.copy(); cont = dict(ajustados=0, longe_de_rua=0, no_eixo=0, desviados=0, outro_lado=0, sem_vaga=0, do_canteiro_para_a_direita=0, para_a_outra_pista=0); virou = []; marca = []; info = []
def canteiro(k, c, t, n):
    """a pista k tem, à esquerda do seu sentido, outra pista da mesma avenida em sentido contrário? Devolve qual, ou None. Nomes diferentes só valem até 25 m, a largura de um canteiro. (c: ponto no eixo, t e n: direção e esquerda do traçado)"""
    o = vias[k][4]
    if not o: return None
    raio = LineString([c + n*o*1.0, c + n*o*70])
    for j in T.query(raio):
        v = vias[j]
        if j == k or not v[4] or not v[0].intersects(raio): continue
        x = v[0].intersection(raio)
        if v[2] != vias[k][2] and (v[3] != vias[k][3] or x.distance(Point(c)) > 25) or not v[2] and x.distance(Point(c)) > 25: continue
        u = v[0].project(shapely.centroid(x))
        A = np.array(v[0].interpolate(max(0, u-2)).coords[0]); B = np.array(v[0].interpolate(min(v[0].length, u+2)).coords[0]); d = (B-A)/(np.hypot(*(B-A)) or 1)
        if float(np.dot(d, t))*v[4]*o < -.8: return j
    return None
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
    _, k, d = best; g, h, _, _, o = vias[k]; at = g.project(pt)
    def base(u):
        A = np.array(g.interpolate(max(0, u-1.5)).coords[0]); B = np.array(g.interpolate(min(g.length, u+1.5)).coords[0]); t = (B-A)/(np.hypot(*(B-A)) or 1)
        return np.array(g.interpolate(u).coords[0]), t, np.array([-t[1], t[0]])
    c, t, n = base(at); lado = float(np.dot(a-c, n))
    if abs(lado) < .3 and d < .3: cont['no_eixo'] += 1
    lado = 1 if lado > 0 else -1
    outra = canteiro(k, c, t, n) if lado == o else None
    if outra is not None:
        cont['do_canteiro_para_a_direita'] += 1; virou.append(i); lado = -o
        # já existe ponto ali, na direita desta pista? então este é o da pista de lá
        viz = xy[(np.hypot(*(xy-(c-n*o*h)).T) < 25) & (np.arange(len(xy)) != i)]
        if any(np.dot(z-c, n)*o < 0 for z in viz) and not (np.hypot(*(xy-np.array(vias[outra][0].interpolate(vias[outra][0].project(pt)).coords[0])).T)[np.arange(len(xy)) != i] < 12).any():
            k = outra; g, h, _, _, o = vias[k]; at = g.project(pt); c, t, n = base(at); lado = -o; cont['para_a_outra_pista'] += 1
    q = c + n*lado*(h+FOLGA)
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
    u = g.project(Point(q)); c, t, n = base(u); s = o or (-1 if np.dot(q-c, n) > 0 else 1); rumo[i] = round(math.degrees(math.atan2(t[0]*s, t[1]*s))) % 360   # mão única: o sentido dela; mão dupla: o lado em que o ponto está
lng, lat = novo[:, 0]/KX+LNG0, novo[:, 1]/KY+LAT0
pq.write_table(p.set_column(p.schema.get_field_index('geometry'), 'geometry', pa.array(shapely.to_wkb(shapely.points(lng, lat)), pa.binary())).replace_schema_metadata(p.schema.metadata), saida)
if saida_json:
    S = []
    for i in range(len(xy)):
        x = dict(id=p['id'][i].as_py(), name=p['nome'][i].as_py(), lat=round(float(lat[i]), 6), lng=round(float(lng[i]), 6), lines=[z for z in re.split(r'[,; ]+', p['linhas'][i].as_py() or '') if z])
        if i in rumo: x['b'] = rumo[i]
        S.append(x)
    json.dump(dict(app='rotas-onibus', v=2, routes=[], stops=S), open(saida_json, 'w'), ensure_ascii=False, separators=(',', ':'))
# conferência independente
dent = lambda A: sum(any(G[k].distance(Point(a)) < vias[k][1] for k in T.query(Point(a).buffer(8))) for a in A)
desl = np.hypot(*(novo-xy).T); fio = [G[f[0]].distance(Point(a))-f[1] for a, f in zip(novo, info) if f]
print(json.dumps(dict(cont, vias=len(vias), dentro_da_rua_antes=dent(xy), dentro_da_rua_depois=dent(novo), deslocamento_p50_p95_max=[round(float(x), 1) for x in np.percentile(desl, [50, 95, 100])],
  distancia_do_meio_fio_p1_p50_p99=[round(float(x), 2) for x in np.percentile(fio, [1, 50, 99])], em_terminal=sum(any(t.contains(Point(a)) for t in terms if t.geom_type.endswith('Polygon')) for a in novo)), ensure_ascii=False, indent=1))
print([p['nome'][i].as_py() for i in marca[:12]])
if virou: print('do canteiro para a direita:', [p['id'][i].as_py() for i in virou])
