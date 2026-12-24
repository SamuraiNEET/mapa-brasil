# desenho interno dos terminais de Campo Grande: pátio, plataformas e prédios, a partir do OpenStreetMap
import pickle,math,shapely,json,pyarrow as pa,pyarrow.parquet as pq
from shapely import affinity
D=pickle.load(open('/tmp/cg.pkl','rb')); rows=[]; skip=[]
for t in D['infra_full']:
    if t['class']!='bus_station' or not t['n'] or 'Terrminal' in t['n'] or t['g'].area==0: continue
    c=t['g'].centroid; kx=111320*math.cos(math.radians(c.y)); ky=110574
    L=lambda g:affinity.scale(affinity.translate(g,-c.x,-c.y),kx,ky,origin=(0,0)); G=lambda g:affinity.translate(affinity.scale(g,1/kx,1/ky,origin=(0,0)),c.x,c.y)
    P=L(t['g']); near=lambda k:[(r,L(r['g'])) for r in D[k] if r['g'].geom_type in('Polygon','MultiPolygon') and r['g'].distance(c)<.004]
    verde=shapely.union_all([g for r,g in near('land_use') if r['class'] in('grass','park')]) ; vi=verde.intersection(P)
    cnt=[0,0]; feitas=[]
    for r,g in near('building')+[(r,g) for r,g in near('infra_full') if r['class'] in('platform','bus_station') and r['id']!=t['id']]:
        if g.area<10 or g.intersection(P).area<.8*g.area: continue
        if r.get('class')=='bus_station': skip.append(r['id'])
        if any(g.intersection(q).area>.5*g.area for q in feitas): continue
        feitas.append(g); k='plataforma' if g.area>250 else 'predio'; cnt[k=='predio']+=1; rows.append((k,None,G(g)))
    patio=P.difference(vi); patio=patio if 'Rodovi' not in t['n'] else None
    if patio is not None: rows.append(('patio',t['n'],G(patio)))
    if not vi.is_empty: rows.append(('grama',None,G(vi)))
    print(t['n'],'pátio',round(patio.area) if patio is not None else '-','plataformas',cnt[0],'prédios',cnt[1],'grama',round(vi.area))
print('ids',skip)
s=pa.schema([('id',pa.string()),('k',pa.string()),('nome',pa.string()),('geometry',pa.binary())])
pq.write_table(pa.table({'id':[f't{i}' for i in range(len(rows))],'k':[r[0] for r in rows],'nome':[r[1] for r in rows],'geometry':[shapely.to_wkb(r[2]) for r in rows]},s),'ov/terminais.parquet')
json.dump(skip,open('/tmp/skip.json','w'))
