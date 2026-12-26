# baixa só o que aparece no zoom 0 a 9 (vias principais, água e áreas urbanas grandes, limites, nomes)
import sys,time,os; os.makedirs('ovl',exist_ok=True)

import dl,shapely,pyarrow as pa,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
F=lambda *a:pc.field(*a); B=lambda k:F('bbox',k)
P=shapely.simplify(dl.poly(),.0005).buffer(.003); 
C=[c for i in range(46) for j in range(40) if not (c:=P.intersection(shapely.box(dl.X0+i,dl.Y0+j,dl.X0+i+1,dl.Y0+j+1))).is_empty]; T=shapely.STRtree(C); trava=__import__('threading').Lock()
grande=lambda d:((B('xmax')-B('xmin'))>d)|((B('ymax')-B('ymin'))>d)
c=['id','geometry','bbox']
J={'segment':('theme=transportation/type=segment',c+['names','subtype','class','subclass','access_restrictions','speed_limits','road_surface','road_flags','routes','level_rules'],F('class').isin(['motorway','trunk','primary','secondary'])),
'water':('theme=base/type=water',c+['names','subtype','class','is_salt','is_intermittent'],((F('subtype')!='ocean')&grande(.004))),
'land_use':('theme=base/type=land_use',c+['names','subtype','class'],(F('subtype')=='residential')&grande(.004)),
'division':('theme=divisions/type=division',c+['names','subtype','class','population','country','region'],F('subtype').isin(['region','locality'])&(F('country')=='BR')),
'division_boundary':('theme=divisions/type=division_boundary',c+['subtype','class'],F('subtype').isin(['country','region'])),
'ocean':('theme=base/type=water',c+['names','subtype','class'],F('subtype')=='ocean')}
n=sys.argv[1]; ty,cols,f=J[n]
if n=='ocean': dl.X0,dl.Y0,dl.X1,dl.Y1=-84,-42,-20,14   # o mar passa do Brasil, até sumir na névoa
t0=time.time(); f=dl.bboxf()&f
d=ds.dataset(dl.R+ty,filesystem=dl.s)
def job(g):
    for a in range(5):
        try: t=g.to_table(columns=cols,filter=f,schema=d.schema); break
        except OSError as e: print('retry',e)
    else: raise SystemExit('falhou')
    if len(t) and n!='ocean':
        with trava:
            g_=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); t=t.take(pa.array(sorted(set(T.query(g_,predicate='intersects')[0].tolist())),pa.int64()))
    return t
rg=[s for g in d.get_fragments(dl.bboxf()) for s in g.split_by_row_group(dl.bboxf())]; print(n,'grupos',len(rg),flush=True)
with ThreadPoolExecutor(8) as e: ts=[t for t in e.map(job,rg) if len(t)]
pq.write_table(pa.concat_tables(ts),f'ovl/{n}.parquet'); print(n,sum(map(len,ts)),int(time.time()-t0),'s')
