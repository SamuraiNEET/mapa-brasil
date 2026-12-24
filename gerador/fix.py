import pyarrow.parquet as pq, pyarrow as pa, os, sys, json
for t in sys.argv[1:]:
    p=f'ov/{t}.parquet'; f=pq.ParquetFile(p); sc=f.schema_arrow; m=dict(sc.metadata or {}); m.update({b"geo":json.dumps({"version":"1.1.0","primary_column":"geometry","columns":{"geometry":{"encoding":"WKB","geometry_types":[]}}}).encode()}); sc=sc.with_metadata(m); w=pq.ParquetWriter(p+'.fix',sc,compression='zstd'); buf=[];n=0
    def flush():
        global buf,n
        if buf: w.write_table(pa.concat_tables(buf),row_group_size=200000); buf=[];n=0
    for i in range(f.num_row_groups):
        if f.metadata.row_group(i).num_rows==0: continue
        x=f.read_row_group(i).replace_schema_metadata(m); buf.append(x); n+=len(x)
        if n>150000: flush()
    flush(); w.close(); os.rename(p+'.fix',p); print(t,pq.ParquetFile(p).metadata.num_rows)
