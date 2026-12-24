# compara o sentido das ruas nos blocos finais com os dados de origem
import pyarrow.parquet as pq,random,shapely,math,gzip,mmap,collections,mapbox_vector_tile as mvt
from pmtiles.reader import Reader,MmapSource
random.seed(5); f=pq.ParquetFile('ov/segment.parquet'); R=Reader(MmapSource(open('out/base2.pmtiles','rb')))
C=collections.Counter(); K={'motorway','trunk','primary','secondary','tertiary','residential','unclassified'}; bad=[]
def px(lon,lat): n=2**14; return ((lon+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
for rg in random.sample(range(f.num_row_groups),16):
    t=f.read_row_group(rg,columns=['geometry','class','subclass','names','access_restrictions'])
    for i in random.sample(range(len(t)),700):
        r=t.slice(i,1).to_pylist()[0]
        if r['class'] not in K: continue
        ar=[a for a in r['access_restrictions'] or [] if a['access_type']=='denied']
        if any((a['when'] or {}).get('mode') or (a['when'] or {}).get('during') or (a['when'] or {}).get('using') or a['between'] for a in ar): continue
        h=[(a['when'] or {}).get('heading') for a in ar]; exp=1 if 'backward' in h else -1 if 'forward' in h else 0
        g=shapely.from_wkb(r['geometry']); 
        if g.length<.0004: continue
        a,b=g.interpolate(.49,normalized=True),g.interpolate(.51,normalized=True); A,B=px(a.x,a.y),px(b.x,b.y); mx,my=(A[0]+B[0])/2,(A[1]+B[1])/2; x,y=int(mx),int(my)
        d=R.get(14,x,y)
        if not d: C['sem bloco']+=1; continue
        L=mvt.decode(gzip.decompress(d),default_options={'y_coord_down':True}).get('ruas'); 
        if not L: C['sem ruas']+=1; continue
        p=shapely.Point((mx-x)*4096,(my-y)*4096); best=(1e9,)
        for q in L['features']:
            if q['properties']['k']!=r['class']: continue
            G=shapely.geometry.shape(q['geometry'])
            for l in getattr(G,'geoms',[G]):
                D=l.distance(p)
                if D<best[0]: best=(D,l,q['properties'])
        if best[0]>6: C['traçado ausente']+=1; continue
        l=best[1]; s=l.project(p); u,v=l.interpolate(max(0,s-3)),l.interpolate(s+3); dot=(v.x-u.x)*(B[0]-A[0])+(v.y-u.y)*(B[1]-A[1]); o=best[2].get('o',0); got=o*(1 if dot>0 else -1)
        ok=got==exp; C[('mão única' if exp else 'mão dupla'),'certo' if ok else 'ERRADO']+=1
        if not ok: bad.append((exp,got,round(best[0],1),r['class'],a.y,a.x))
print(C); print(bad[:12])
