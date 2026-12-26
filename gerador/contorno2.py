# grava lib/brasil.json e lib/brasil-nevoa.webp do app; depois rode bandeiras.js
import pickle,shapely,numpy as np,json
from shapely import *
uf,nm,g=pickle.load(open('uf.pkl','rb')); g=np.array(g)
def enc(line,q):
    c=np.round(shapely.get_coordinates(line)*2**q).astype(int); k=np.r_[True,np.any(np.diff(c,axis=0),axis=1)]; c=c[k]
    return c[0].tolist()+np.diff(c,axis=0).ravel().tolist()
out={'niveis':[]}
# fronteira seca (com outros países): o que também é borda do país quando se junta o mar territorial
import pyarrow.parquet as pq,math
merc=lambda c:np.c_[(c[:,0]+180)/360,(1-np.arcsinh(np.tan(np.radians(c[:,1])))/math.pi)/2]
mar=[shapely.transform(from_wkb(x['geometry']),merc) for x in pq.read_table('area.parquet').to_pylist() if x['subtype']=='country' and x['class']=='maritime'][0]
terra=max(get_parts(union_all(g)),key=lambda p:p.area); tudo=max(get_parts(union_all([terra,mar])),key=lambda p:p.area)
seca=simplify(difference(boundary(terra),buffer(boundary(mar) if not contains(mar,point_on_surface(terra)) else mar.buffer(-1e-6),1e-7)),2e-6)
print('mar contem terra?',contains(mar,point_on_surface(terra)),'seca/total',length(seca)/length(boundary(terra)))
for q,tol,amin in ((18,4e-5,6e-9),(20,1e-5,4e-10)):
    s=shapely.coverage_simplify(g,tol); pais=shapely.union_all(s)
    ps=[Polygon(p.exterior) for p in get_parts(pais) if p.area>amin]; ps.sort(key=lambda p:-p.area)
    U=MultiPolygon(ps).boundary
    div=line_merge(difference(union_all(boundary(s)),boundary(pais))); div=[l for l in get_parts(div) if get_type_id(l)==1]
    F=[l for l in get_parts(line_merge(intersection(U,buffer(seca,2.5*tol)))) if length(l)>6*tol]; F=[enc(l,q) for l in F]; print('fronteira',len(F),sum(map(len,F))//2)
    P=[enc(p.exterior,q) for p in ps]; D=[enc(l,q) for l in div]
    print(q,len(P),len(D),sum(map(len,P))//2,sum(map(len,D))//2)
    out['niveis'].append({'q':q,'pais':P,'div':D,'seca':F})
# lugar do nome: dentro do estado, longe das bordas
out['uf']=[]
for u,n,x in zip(uf,nm,g):
    m=max(get_parts(x),key=lambda p:p.area).simplify(2e-5); c=maximum_inscribed_circle(m,tolerance=2e-5); p=get_coordinates(c)[0]; ce=get_coordinates(centroid(m))[0]; r=length(c)
    # centro do estado quando ele cabe bem ali; senão, o ponto mais folgado
    if m.contains(Point(ce)) and distance(boundary(m),Point(ce))>.6*r: p=ce
    b=m.bounds; out['uf'].append([u,n,round(p[0],6),round(p[1],6),round(r,6)])
# estados pequenos do litoral: quando o nome não cabe dentro, vai para o mar, ao lado da costa
out['mar']={}
pais=max(get_parts(union_all(g)),key=lambda p:p.area)
for u,x in zip(uf,g):
    if u in ('RN','PB','PE','AL','SE','ES','RJ'):
        co=intersection(buffer(boundary(pais),2e-5),max(get_parts(x),key=lambda p:p.area)); c=get_coordinates(centroid(co))[0]; y=c[1]
        lx=intersection(LineString([(c[0]-.05,y),(c[0]+.05,y)]),x); out['mar'][u]=[round(lx.bounds[2],6),round(y,6)]
b=total_bounds(g); print(b); 
B=max(get_parts(union_all(g)),key=lambda p:p.area).bounds; out['caixa']=[round(v,6) for v in B]; print(B)
W=640; out['nevoa']=[round(v,6) for v in (B[0]-.055,B[1]-.05,B[2]-B[0]+.11,(B[2]-B[0]+.11)*int(W*((B[3]-B[1])+.10)/(B[2]-B[0]+.11))/W)]
s=json.dumps(out,ensure_ascii=False,separators=(',',':')); open('lib/brasil.json','w').write(s); import gzip; print(len(s),len(gzip.compress(s.encode())))
# névoa: transparente no Brasil, fecha aos poucos para fora, com manchas suaves
from scipy import ndimage as nd
from PIL import Image,ImageDraw
W=640; X0,Y0,L=B[0]-.055,B[1]-.05,(B[2]-B[0])+.11; H=int(W*((B[3]-B[1])+.10)/L); out_box=[X0,Y0,L,L*H/W]; print(out_box,W,H)
im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im)
for p in get_parts(union_all(g)):
    if p.area>6e-9 and p.bounds[0]<B[2]+.004: d.polygon([((x-X0)/L*W,(y-Y0)/L*W) for x,y in get_coordinates(p.exterior)],fill=255)
dist=nd.distance_transform_edt(np.array(im)==0)*L/W
rng=np.random.default_rng(3); n=sum(nd.zoom(rng.random((H//k+3,W//k+3)),k,order=3)[:H,:W]*a for k,a in ((90,.5),(45,.3),(22,.2))); n=(n-n.min())/(n.max()-n.min())
t=np.clip(dist/(.020+.022*n),0,1); a=t*t*(3-2*t); a=nd.gaussian_filter(a,3)*(dist>0)
e=np.minimum.reduce([*np.meshgrid(np.minimum(np.arange(W),np.arange(W)[::-1]),np.minimum(np.arange(H),np.arange(H)[::-1]))]); print('borda min',a[e==0].min())
A=np.round(a*63)*255/63
o=np.full((H,W,4),255,np.uint8); o[...,3]=A; Image.fromarray(o).save('nevoa.png'); Image.fromarray(o).save('lib/brasil-nevoa.webp',lossless=False,quality=40,alpha_quality=60,method=6)
import os; print(os.path.getsize('lib/brasil-nevoa.webp'))
