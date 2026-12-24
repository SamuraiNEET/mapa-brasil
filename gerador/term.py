import dl,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.parquet as pq,shapely,re,collections,pickle
B=(-54.72,-20.60,-54.50,-20.37)
f=lambda n:pc.field('bbox',n)
F=(f('xmin')<B[2])&(f('xmax')>B[0])&(f('ymin')<B[3])&(f('ymax')>B[1])
out={}
for n in ('infrastructure','segment','land_use','place'):
    d=ds.dataset(f'ov/{n}.parquet'); c=[x for x in ('id','geometry','names','subtype','class','subclass','basic_category','access_restrictions','confidence') if x in d.schema.names]
    out[n]=d.to_table(columns=c,filter=F).to_pylist()
d=ds.dataset(dl.R+'theme=buildings/type=building',filesystem=dl.s)
out['building']=d.to_table(columns=['id','geometry','names','subtype','class','height'],filter=F).to_pylist()
d=ds.dataset(dl.R+'theme=base/type=infrastructure',filesystem=dl.s)
out['infra_full']=d.to_table(columns=['id','geometry','names','subtype','class','source_tags'],filter=F).to_pylist()
for k,v in out.items():
    print(k,len(v))
    for r in v: r['g']=shapely.from_wkb(r.pop('geometry')); r['n']=(r['names'] or {}).get('primary')
pickle.dump(out,open('/tmp/cg.pkl','wb'))
print(collections.Counter((r['subtype'],r['class'],r['g'].geom_type) for r in out['infra_full']).most_common(60))
for k,v in out.items():
    for r in v:
        if (r['n'] and re.search(r'\bterminal\b|\bPTG\b',r['n'],re.I)) or r.get('class') in('bus_station','platform'):
            p=r['g'].centroid; print(k,r.get('class') or r.get('basic_category'),r['g'].geom_type,r['n'],round(p.y,5),round(p.x,5), round(r['g'].area*1.09e10), r.get('source_tags'))
