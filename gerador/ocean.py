import dl,pyarrow.dataset as ds,pyarrow.compute as pc,pyarrow.parquet as pq
d=ds.dataset(dl.R+'theme=base/type=water',filesystem=dl.s)
t=d.to_table(columns=['id','geometry','bbox','names','subtype','class'],filter=dl.bboxf()&(pc.field('subtype')=='ocean'))
pq.write_table(t,'ov/ocean.parquet'); print(len(t))
