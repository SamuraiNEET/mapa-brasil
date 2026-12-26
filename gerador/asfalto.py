# lê as imagens da prévia em que o Renato apagou canteiros (pixel transparente = apagado) e gera pinceladas de asfalto.
# O mapa desenha cada pincelada como via de serviço de 2,93 m sem sentido nem nome; o conjunto cobre a área apagada sem passar dela.
import cv2,json,math,sys,os,numpy as np,shapely
from shapely import affinity
from shapely.ops import unary_union,linemerge
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import vias
L=2.93; r=L/2
def tela(lat,lon,z,cx,cy,f):   # pixel da captura -> lat/lng
    s=256*2**z; mx=(lon+180)/360*s; my=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*s
    return lambda X,Y:((( X/f-cx+mx)/s*360-180),math.degrees(math.atan(math.sinh(math.pi*(1-2*(Y/f-cy+my)/s)))))
def faz(arq,geo,nome,xmax=9999,mais=None,retas=[],curto=0,fica=[]):   # retas: áreas (lng,lat) a mais para a ponta do canteiro ficar reta; curto: quanto o enchimento para antes da borda, para não furar o contorno; fica: áreas de canteiro em que nenhuma pincelada pode entrar
    al=cv2.imread(arq,-1)[...,3]; m=((al<128)*255).astype('uint8'); m[:,xmax:]=0
    if mais: cv2.fillPoly(m,[np.int32(mais)],255)   # a seta que ele desenhou em cima do trecho apagado
    m=m.copy(); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3)))
    cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); c0=geo(m.shape[1]/2,m.shape[0]/2); kx=111320*math.cos(math.radians(c0[1])); ky=110574
    loc=lambda g:affinity.scale(affinity.translate(g,-c0[0],-c0[1]),kx,ky,origin=(0,0)); glo=lambda g:affinity.translate(affinity.scale(g,1/kx,1/ky,origin=(0,0)),c0[0],c0[1])
    E=[loc(shapely.Polygon([geo(x+.5,y+.5) for x,y in c[:,0]])).buffer(0) for c in cs if cv2.contourArea(c)>12]; E=unary_union([e.buffer(.45).simplify(.1) for e in E]+[loc(shapely.Polygon(q)) for q in retas])
    return pinta(E,nome,loc,glo,curto,[loc(shapely.Polygon(q)) for q in fica])
def pinta(E,nome,loc,glo,curto=0,fica=[],giro=0):   # E: área de asfalto em metros; giro: ângulo (graus) das pinceladas de enchimento, no sentido das plataformas
    V=[loc(g) for t,n,g in vias.todas() if not n.startswith(vias.ABRE+'apagado')]; P=unary_union([g.buffer(2.8) for g in V])
    A=unary_union([E,P]).buffer(.05); C=A.buffer(-r).intersection(E.buffer(r*.9)); out=[]
    if fica: C=C.difference(unary_union(fica).buffer(r))
    for c in getattr(C,'geoms',[C]):
        if c.is_empty or c.area<.02: continue
        for anel in [c.exterior,*c.interiors]: k=list(anel.simplify(.06).coords); out.append(shapely.LineString(k+k[1:2]))   # repete o começo, para o contorno fechar sem furo
        dentro=affinity.rotate(c.buffer(-curto),-giro,origin=(0,0)); x0,y0,x1,y1=affinity.rotate(c,-giro,origin=(0,0)).bounds
        for y in np.arange(y0+.9,y1,1.6):
            h=dentro.intersection(shapely.LineString([(x0-1,y),(x1+1,y)]))
            out+=[affinity.rotate(g,giro,origin=(0,0)) for g in getattr(h,'geoms',[h]) if g.geom_type=='LineString' and g.length>.5]
    cob=unary_union([g.buffer(r) for g in out]); falta=E.difference(unary_union([cob,P])); print(nome,'apagado m2',round(E.area,1),'falta',round(falta.area,2),'passa do apagado',round(cob.difference(unary_union([E,P])).area,2),'traços',len(out))
    return [[[round(x,7),round(y,7)] for x,y in glo(g).coords] for g in out if g.length>.2]
def foto(slug,areas,fica,giro=0,curto=.5):   # áreas em pixels da foto de vias.V[slug]['M'], menos as plataformas do mapa e as ilhas que ficam
    import pyarrow.parquet as pq
    r_=vias.R[slug]; m=vias.V[slug]['M']; loc=lambda g:affinity.scale(affinity.translate(g,-r_['lon0'],-r_['lat0']),r_['kx'],r_['ky'],origin=(0,0)); glo=lambda g:affinity.translate(affinity.scale(g,1/r_['kx'],1/r_['ky'],origin=(0,0)),r_['lon0'],r_['lat0'])
    pol=lambda q:shapely.Polygon([((m[0][0]*x+m[0][1]*y+m[0][2]-r_['mx'])/r_['escala']+r_['x0'],r_['y1']-(m[1][0]*x+m[1][1]*y+m[1][2]-r_['my'])/r_['escala']) for x,y in q]).buffer(0)
    perto=shapely.Point(0,0).buffer(200); pl=[g for t in pq.read_table(os.path.dirname(os.path.abspath(__file__))+'/../ov/terminais.parquet').to_pylist() if t['k']=='plataforma' for g in [loc(shapely.from_wkb(t['geometry']))] if g.intersects(perto)]
    K=pl+[pol(q) for q in fica]; return pinta(unary_union([pol(q) for q in areas]).difference(unary_union(K)),r_['nome'],loc,glo,curto,K,giro),K
OSORIO=[[(163,727),(588,213),(727,188),(722,150),(835,122),(872,270),(972,270),(1020,235),(1045,180),(1053,130),(1045,108),(1015,93),(1082,65),(1100,120),(1153,44),(1208,45),(900,418),(435,995),(395,1028),(350,1048),(295,1057),(290,1100),(270,1150),(235,1205),(205,1200),(223,1149),(243,1100),(243,1070),(230,1040),(200,1027),(165,1010),(150,940),(135,880),(105,760),(140,712)]]
FICA_O=[[(673,408),(669,405),(440,675),(245,898),(227,909),(172,892),(180,919),(200,950),(236,980),(250,905),(300,855),(452,679)]]   # divisória central e o canteiro no fim dela
BAHIA=[[(103,745),(103,762),(180,845),(195,838),(285,737),(337,703),(652,325),(654,293),(735,200),(755,188),(800,178),(850,173),(862,160),(855,115),(895,115),(1025,372),(997,372),(960,335),(945,328),(910,342),(370,995),(295,1015),(235,990),(88,865),(45,843),(5,850),(5,815),(80,730)]]
FICA_B=[[(900,217),(895,230),(918,260),(922,254),(910,215)]]   # ilhazinha da Marquês de Herval
JULIO=[[(425,222),(570,133),(600,131),(620,132),(650,150),(680,178),(1100,918),(1100,940),(1110,965),(1150,1020),(1195,1056),(1240,1100),(640,1092),(690,1062),(740,1045),(863,1005),(863,985),(845,965),(830,957),(795,952),(515,470),(480,437),(420,413),(397,370),(404,355),(397,290),(405,265)]]
FICA_J=[[(838,1070),(845,1063),(950,1043),(965,1048),(991,1078),(991,1086),(842,1080)],[(1052,1040),(1078,1023),(1115,1062),(1108,1068),(1072,1068)]]   # canteiros na beira da avenida
MORENAO=[[(64,0),(75,75),(60,80),(72,155),(92,157),(111,178),(101,205),(220,848),(242,873),(225,897),(208,897),(222,985),(238,985),(240,972),(247,960),(268,965),(283,963),(305,951),(325,951),(313,885),(303,879),(297,881),(281,869),(291,833),(172,187),(155,168),(166,143),(178,140),(165,55),(151,52),(143,75),(123,73),(98,81),(84,55),(76,0)]]
FICA_M=[[(cx+14*math.cos(k*math.pi/8),cy+14*math.sin(k*math.pi/8)) for k in range(16)] for cx,cy in ((123,120),(268,917))]   # miolo das duas rotatórias
GUAICURUS=[[(54,47),(75,37),(95,32),(112,36),(140,53),(152,90),(165,130),(171,163),(171,180),(191,240),(354,735),(363,772),(373,783),(385,815),(388,858),(350,877),(307,879),(297,850),(283,815),(283,800),(275,775),(100,240),(87,203),(76,187),(62,150),(58,100)]]
FICA_G=[[(67,100),(82,77),(105,73),(114,76),(130,97),(137,133),(137,150),(126,170),(103,170),(88,157),(72,134),(66,115)],[(335+15*math.cos(k*math.pi/8),822+15*math.sin(k*math.pi/8)) for k in range(16)]]   # miolo das duas rotatórias
MORENINHA=[[(451,311),(468,315),(480,320),(492,333),(502,351),(508,362),(492,385),(478,410),(464,432),(459,431),(240,819),(247,828),(225,862),(203,898),(178,902),(165,895),(147,882),(124,858),(115,845),(128,822),(150,800),(165,785),(173,775),(389,394),(385,385),(395,365),(415,340),(430,315)]]
FICA_N=[[(cx+R*math.cos(k*math.pi/8),cy+R*math.sin(k*math.pi/8)) for k in range(16)] for cx,cy,R in ((449,368,11),(180,843,12))]   # miolo das duas rotatórias
HERCULES=[[(147,57),(165,80),(240,105),(318,130),(347,157),(370,193),(461,270),(540,410),(620,560),(700,700),(727,740),(733,790),(730,820),(716,853),(717,865),(807,925),(780,937),(718,944),(650,970),(601,984),(640,900),(650,890),(612,870),(582,838),(560,800),(490,640),(420,525),(321,368),(306,310),(306,270),(298,258),(232,245),(175,173),(150,133),(125,105)]]
FICA_H=[[(150,133),(277,171),(283,185),(279,201),(175,173)],[(685,913),(718,930),(680,940)]]   # canteiro comprido e ilha triangular
AERO=[[(432,103),(427,130),(420,160),(401,200),(382,235),(355,250),(335,265),(290,275),(274,283),(268,290),(258,340),(242,400),(233,440),(208,520),(183,550),(158,640),(140,700),(138,720),(141,740),(158,770),(190,800),(200,820),(202,850),(203,900),(195,930),(177,1003),(168,1040),(190,1000),(207,940),(219,900),(219,830),(226,830),(227,900),(229,935),(250,935),(262,888),(262,745),(378,360),(390,325),(415,285),(432,260),(455,230),(470,190),(488,135),(472,130),(430,195),(440,160),(448,130),(456,95)]]
FICA_A=[[(363,321),(367,330),(360,341),(254,700),(245,735),(244,757),(235,758),(235,748),(241,732),(250,700),(356,341),(357,333)],[(391,257),(387,254),(421,197),(426,200)]]   # divisória entre as pistas do meio e a linha entre a entrada e a saída do norte
BAND=[[(157,95),(142,140),(142,170),(146,188),(157,200),(180,205),(240,212),(300,250),(340,280),(680,543),(755,600),(775,625),(790,665),(800,730),(820,744),(838,750),(852,747),(872,730),(895,752),(838,840),(774,922),(712,1000),(680,1012),(645,980),(640,972),(620,973),(585,1007),(525,1024),(470,1010),(420,975),(365,925),(330,882),(245,818),(135,755),(115,766),(77,735),(76,712),(45,665),(37,640),(38,605),(62,550),(64,530),(57,518),(30,518),(40,480),(52,430),(62,398),(75,345),(98,285),(108,235),(118,190),(128,140),(140,95)]]
FICA_D=[[(111,233),(120,250),(132,259),(123,298),(107,299),(98,284),(103,255)],[(63,397),(80,397),(92,410),(96,425),(87,442),(68,442),(55,430)],[(758,741),(815,794),(827,805),(814,824),(801,809),(747,765)],[(742,873),(752,890),(752,905),(725,933),(705,920),(695,898),(698,885),(706,873),(726,867)],[(207,540),(602,839),(597,847),(201,547)]]   # 4 ilhas junto das avenidas e a divisória do meio
if __name__=='__main__':
    D='/mnt/project-files/terminais-para-desenhar/recebidos/'; R={}
    z=tela(-20.49388,-54.64843,21,450,450,2)   # pixels de uma captura em zoom 21
    FICA=[[(0,308),(400,601),(337,687),(0,432)],[(616,1158),(765,1225),(860,1270),(860,1400),(430,1310)],[(530,222),(684,353),(652,400),(500,300)]]
    RETAS=[[(441,544),(296,744),(458,862),(603,662)],[(540,1118),(960,1317),(960,1250),(830,1180),(570,1060)],[(700,340),(530,568),(650,658),(820,430)]]   # ponta leste da divisória central; quina da saída sul; ponta leste da plataforma central
    R['Terminal Bandeirantes']=foto('terminal-bandeirantes',BAND,FICA_D,-37,1.15)[0]
    R['Terminal Aero Rancho']=foto('terminal-aero-rancho',AERO,FICA_A,74.4,1.15)[0]
    R['Terminal General Osório']=foto('terminal-general-osorio',OSORIO,FICA_O,49.5)[0]
    R['Terminal Nova Bahia']=foto('terminal-nova-bahia',BAHIA,FICA_B,49.9,.85)[0]
    R['Terminal Júlio de Castilho']=foto('terminal-julio-de-castilho',JULIO,FICA_J,-59.9,.85)[0]
    R['Terminal Morenão']=foto('terminal-morenao',MORENAO,FICA_M,-79.5,1.15)[0]
    R['Terminal Guaicurus']=foto('terminal-guaicurus',GUAICURUS,FICA_G,-72.1,1.15)[0]
    R['Terminal Moreninha']=foto('terminal-moreninha',MORENINHA,FICA_N,60.5,1.15)[0]
    R['Terminal Hércules Maymone']=foto('terminal-hercules-maymone',HERCULES,FICA_H,-61.5,1.15)[0]
    json.dump(R,open(os.path.dirname(os.path.abspath(__file__))+'/asfalto.json','w'))
