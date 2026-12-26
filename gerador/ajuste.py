# compara dois arquivos PMTiles e grava só os blocos diferentes: ajuste.py <no ar> <novo> <pasta do mapa-brasil>
# o app lê este arquivo pequeno antes do principal, sem precisar reenviar 1 GB
import sys,mmap,gzip,json,os,time,deflate
from multiprocessing import Pool
from pmtiles.tile import deserialize_header,deserialize_directory,tileid_to_zxy,Compression,TileType
from pmtiles.writer import Writer
def abre(p):
    f=open(p,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ); h=deserialize_header(m[:127]); T={}
    def ents(o,l):
        for e in deserialize_directory(m[o:o+l]):
            if e.run_length==0: yield from ents(h['leaf_directory_offset']+e.offset,e.length)
            else: yield e
    for e in ents(h['root_offset'],h['root_length']):
        for k in range(e.run_length): T[e.tile_id+k]=(e.offset,e.length)
    return m,h,T
def le(A,c): o=A[1]['tile_data_offset']+c[0]; return gzip.decompress(A[0][o:o+c[1]])
V,N=abre(sys.argv[1]),abre(sys.argv[2])
def job(ps): return [k for k in ps if le(V,k[0])!=le(N,k[1])]
if __name__=='__main__':
    assert set(V[2])==set(N[2]),'blocos a mais ou a menos: publique o mapa inteiro'
    pares={}
    for i in N[2]: pares.setdefault((V[2][i],N[2][i]),[]).append(i)
    ks=list(pares)
    with Pool(4) as p: dif=sorted(i for r in p.imap_unordered(job,[ks[i::400] for i in range(400)]) for k in r for i in pares[k])
    d=sys.argv[3]; j=json.load(open(d+'/mapa.json')); nome=j['base']['arquivo']+'-ajuste'; out=open(f'{d}/{nome}.000.bin','wb'); w=Writer(out)
    for i in dif: w.write_tile(i,bytes(deflate.gzip_compress(le(N,N[2][i]),12)))
    h={k:N[1][k] for k in ('min_zoom','max_zoom','min_lon_e7','min_lat_e7','max_lon_e7','max_lat_e7','center_zoom','center_lon_e7','center_lat_e7')}
    h.update(tile_type=TileType.MVT,tile_compression=Compression.GZIP); w.finalize(h,{}); out.close()
    j['base']['ajuste']={'arquivo':nome,'bytes':os.path.getsize(f'{d}/{nome}.000.bin'),'edicao':time.strftime('%Y-%m-%d-%H%M'),'blocos':['/'.join(map(str,tileid_to_zxy(i))) for i in dif]}
    json.dump(j,open(d+'/mapa.json','w'),indent=1); print(len(dif),'blocos',j['base']['ajuste']['bytes'],'bytes')
