import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa, sys, time, shapely, os
from concurrent.futures import ThreadPoolExecutor
R='overturemaps-us-west-2/release/2026-12-16.0/'
s=fs.S3FileSystem(anonymous=True,region='us-west-2')
X0,Y0,X1,Y1=-74.1,-33.9,-28.6,5.4
def bboxf(): 
    f=lambda *a: pc.field('bbox',*a)
    return (f('xmin')<X1)&(f('xmax')>X0)&(f('ymin')<Y1)&(f('ymax')>Y0)
def poly():
    p='ov/br.wkb'
    if not os.path.exists(p):
        d=ds.dataset(R+'theme=divisions/type=division_area',filesystem=s)
        t=d.to_table(columns=['geometry','class','names'],filter=(pc.field('country')=='BR')&(pc.field('subtype')=='country'))
        print(t.column('class'),t.column('names').to_pylist()[0]['primary'])
        g=shapely.union_all(shapely.from_wkb(t['geometry'].to_pylist())); open(p,'wb').write(shapely.to_wkb(g))
    return shapely.from_wkb(open(p,'rb').read())
def run(ty,cols,exact=True):
    out=f'ov/{ty.split("=")[-1]}.parquet'
    if os.path.exists(out): return print('have',out)
    P=poly().simplify(0.0005).buffer(0.003)
    # grid subdivision for fast tests
    cells=[c for i in range(46) for j in range(40) if not (c:=P.intersection(shapely.box(X0+i,Y0+j,X0+i+1,Y0+j+1))).is_empty]
    tree=shapely.STRtree(cells); t0=time.time()
    d=ds.dataset(R+ty,filesystem=s); w=None;n=0
    import threading; L=threading.Lock()
    def frag(f):
        nonlocal w,n
        for sub in f.split_by_row_group(bboxf()):
            for a in range(5):
                try: t=sub.to_table(columns=cols,filter=bboxf(),schema=d.schema); break
                except OSError as e: print('retry',e)
            else: raise SystemExit('failed '+str(sub))
            if not len(t): continue
            g=shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))
            t=t.take(pa.array(sorted(set(tree.query(g,predicate='intersects')[0].tolist())),pa.int64()))
            with L:
                if w is None: w=pq.ParquetWriter(out+'.tmp',t.schema,compression='zstd')
                w.write_table(t); n+=len(t)
    with ThreadPoolExecutor(8) as e: list(e.map(frag,list(d.get_fragments(bboxf()))))
    w.close(); os.rename(out+'.tmp',out); print(ty,n,os.path.getsize(out)//10**6,'MB',int(time.time()-t0),'s',flush=True)
if __name__=='__main__':
    if sys.argv[1]=='schema':
        for t in sys.argv[2:]: print(t); print(ds.dataset(R+t,filesystem=s).schema.to_string(show_field_metadata=False,show_schema_metadata=False)[:3500])
    else:
        c=['id','geometry','bbox']
        run('theme=places/type=place',c+['names','taxonomy','basic_category','confidence','addresses','phones','websites','brand','operating_status'])
        run('theme=divisions/type=division',c+['names','subtype','class','population','country','region'])
        run('theme=transportation/type=segment',c+['names','subtype','class','subclass','access_restrictions','speed_limits','road_surface','road_flags','routes','level_rules','connectors'])
        run('theme=base/type=water',c+['names','subtype','class','is_salt','is_intermittent'])
        run('theme=base/type=land_use',c+['names','subtype','class'])
        run('theme=divisions/type=division_boundary',c+['subtype','class'])
        run('theme=base/type=infrastructure',c+['names','subtype','class'])
