# baixa os estados e monta o contorno (rode antes de contorno2.py)
import pyarrow.fs as fs,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.parquet as pq
s=fs.S3FileSystem(anonymous=True,region='us-west-2')
R='overturemaps-us-west-2/release/2026-12-16.0/theme=divisions/'
t=ds.dataset(R+'type=division_area',filesystem=s).to_table(columns=['id','geometry','subtype','class','names','region','country'],filter=(pc.field('country')=='BR')&pc.field('subtype').isin(['country','region']))
pq.write_table(t,'area.parquet')
for r in t.select(['subtype','class','region','names']).to_pylist(): print(r['subtype'],r['class'],r['region'],r['names']['primary'])
import shapely
g=shapely.from_wkb(t['geometry'].to_pylist());print(shapely.get_num_coordinates(g).sum())
# contorno do Brasil e dos estados, com divisas compartilhadas (sem frestas), em dois níveis de detalhe
import shapely,pyarrow.parquet as pq,numpy as np,json,math
t=[r for r in pq.read_table('area.parquet').to_pylist() if r['subtype']=='region' and r['class']=='land']
t.sort(key=lambda r:r['region']); uf=[r['region'][3:] for r in t]
def merc(c): 
    return np.c_[(c[:,0]+180)/360,(1-np.arcsinh(np.tan(np.radians(c[:,1])))/math.pi)/2]
g=shapely.transform(shapely.from_wkb([r['geometry'] for r in t]),merc)
print(len(uf),shapely.coverage_is_valid(g))
print([ (u,[round(v*360-180,1) for v in x.bounds[::2]]) for u,x in zip(uf,g)][:3], shapely.get_num_coordinates(g).sum())
import pickle; pickle.dump((uf,[r['names']['primary'] for r in t],list(g)),open('uf.pkl','wb'))
