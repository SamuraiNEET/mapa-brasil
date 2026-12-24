# recomprime os blocos (deflate nível 12) e grava de novo o arquivo PMTiles
import sys,mmap,gzip,json,time,deflate
from multiprocessing import Pool
from pmtiles.tile import deserialize_header,deserialize_directory,Compression,TileType
from pmtiles.writer import Writer
src,dst=sys.argv[1:]
f=open(src,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ); h=deserialize_header(m[:127]); D=h['tile_data_offset']
def ents(o,l):
    for e in deserialize_directory(m[o:o+l]):
        if e.run_length==0: yield from ents(h['leaf_directory_offset']+e.offset,e.length)
        else: yield e
def job(c): return [bytes(deflate.gzip_compress(gzip.decompress(m[D+o:D+o+l]),12)) for o,l in c]
if __name__=='__main__':
    t=time.time(); es=list(ents(h['root_offset'],h['root_length'])); u=list(dict.fromkeys((e.offset,e.length) for e in es))
    cs=[u[i:i+2000] for i in range(0,len(u),2000)]
    new={}
    with Pool(4) as p:
        for c,r in zip(cs,p.imap(job,cs)): new.update(zip(c,r))
    out=open(dst,'wb'); w=Writer(out)
    for e in es:
        d=new[(e.offset,e.length)]
        for k in range(e.run_length): w.write_tile(e.tile_id+k,d)
    hd={k:h[k] for k in ('min_zoom','max_zoom','min_lon_e7','min_lat_e7','max_lon_e7','max_lat_e7','center_zoom','center_lon_e7','center_lat_e7')}
    hd.update(tile_type=TileType.MVT,tile_compression=Compression.GZIP)
    w.finalize(hd,json.loads(gzip.decompress(m[h['metadata_offset']:h['metadata_offset']+h['metadata_length']]))); out.close(); print(src,len(es),int(time.time()-t),'s')
