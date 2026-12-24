import os,json
V='2026-12-16'; T=45*1024*1024; o='pub/mapa-brasil/'; os.makedirs(o+V,exist_ok=True); d={'versao':V,'parte':T}
for n,z in (('base',0),('locais',13)):
    s=open(f'out/{n}2.pmtiles','rb'); i=0
    while b:=s.read(T): open(f'{o}{V}/{n}.{i:03d}.bin','wb').write(b); i+=1
    d[n]={'arquivo':f'{V}/{n}','bytes':os.path.getsize(f'out/{n}2.pmtiles'),'zmin':z}
json.dump(d,open(o+'mapa.json','w'),indent=1); print(d)
