# vias de dentro dos terminais, tiradas dos desenhos do Renato (termimg/le.py endireita a imagem).
# Coordenadas em pixels da imagem do terminal com 1392 de largura; cada traço segue o sentido da seta.
import json,os,sys,math,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq
A=os.path.dirname(os.path.abspath(__file__)); R={r['slug']:r for r in json.load(open(A+'/posicoes.json'))}
# Aero Rancho: contorno e setas sobre foto, alinhada pelas pontas das duas plataformas (band1.py)
V={'terminal-aero-rancho':{'M':[[2.38612, 0.02473, 344.76005], [-0.02473, 2.38612, 264.18712]],'vias':{
 'entrada norte e plataforma grande, para o sul':[(468, 0), (454, 48), (444, 98), (438, 130), (428, 165), (413, 200), (397, 228), (378, 252), (359, 276), (346, 300), (337, 330), (325, 400), (297, 500), (254, 650), (238, 700), (232, 722), (224, 760), (215, 800), (211, 840), (211, 890), (204, 930), (193, 970), (182, 1003), (162, 1050), (130, 1103)],
 'entrada sul e plataforma pequena, para o norte':[(243, 1030), (249, 990), (248, 950), (245, 915), (243, 880), (243, 840), (246, 800), (251, 771), (257, 742), (268, 700), (327, 500), (354, 400), (365, 360), (374, 330), (388, 300), (405, 274), (425, 244), (449, 206), (478, 163), (500, 132), (516, 118)],
 'lado oeste da plataforma grande, para o norte':[(160, 700), (178, 645), (203, 560), (221, 510), (243, 440), (265, 360)],
 'retorno sul, da pista central para o lado oeste':[(238, 700), (229, 733), (213, 752), (190, 760), (169, 750), (158, 727), (160, 700)],
 'retorno norte, do lado oeste para a pista central':[(265, 360), (271, 331), (283, 309), (303, 299), (322, 300), (334, 312), (337, 330)],
 'retorno sul, da pista central para a pista da plataforma pequena':[(232, 722), (226, 748), (225, 769), (232, 783), (244, 783), (251, 771)],
 'retorno norte, da pista da plataforma pequena para a central':[(374, 330), (380, 309), (376, 294), (364, 289), (352, 295), (343, 310), (337, 330)],
 'lado oeste, até a saída norte':[(303,299),(338,295),(372,284),(400,264),(425,244)]}},
# Bandeirantes: contorno e setas sobre foto, alinhada pelos cantos das 3 plataformas (band2.py)
'terminal-bandeirantes':{'M':[[1.5169, 0.00563, 683.26737], [-0.00563, 1.5169, 580.01286]],'vias':{
 'entrada norte pela Marechal Deodoro e pista norte':[(104, 105), (109, 150), (122, 192), (143, 221), (172, 236), (210, 240), (245, 252), (290, 280), (688, 586), (725, 617), (748, 650), (756, 690)],
 'saída leste para a Bandeirantes':[(756, 690), (766, 714), (782, 736), (810, 762), (845, 782), (878, 780), (905, 762), (930, 741)],
 'retorno leste para a pista entre as plataformas norte e central':[(756, 690), (750, 715), (730, 732), (700, 738), (670, 731), (640, 713)],
 'pista entre as plataformas norte e central, com saída para a Marechal Deodoro':[(640, 713), (250, 417), (205, 383), (172, 362), (140, 352), (108, 347), (80, 345), (58, 352), (41, 369), (28, 392)],
 'retorno noroeste para a pista norte':[(205, 383), (178, 363), (158, 340), (150, 312), (152, 282), (170, 254), (210, 240)],
 'entrada pela Bandeirantes e pista ao sul da plataforma central, com saída para a Marechal Deodoro':[(775, 948), (795, 915), (796, 882), (780, 853), (757, 834), (722, 826), (682, 828), (645, 825), (613, 811), (587, 793), (400, 653), (207, 509), (175, 487), (140, 470), (100, 460), (65, 456), (38, 460), (14, 476), (-8, 507)],
 'retorno leste para a pista ao sul da plataforma central':[(756, 690), (748, 722), (731, 748), (712, 772), (690, 797), (668, 817), (645, 825)],
 'retorno leste para a ponta sul':[(712, 772), (684, 815), (655, 858), (628, 893), (602, 927), (580, 962)],
 'entrada oeste pela Marechal Deodoro e pista ao norte da plataforma sul':[(14, 434), (17, 462), (32, 484), (57, 492), (95, 501), (130, 526), (165, 559), (205, 590), (400, 737), (541, 843)],
 'saída sul para a Bandeirantes':[(541, 843), (585, 877), (625, 911), (658, 938), (688, 957), (717, 966), (747, 962), (772, 944), (792, 925)],
 'retorno sul e pista ao sul da plataforma sul':[(541, 843), (578, 872), (602, 901), (602, 932), (580, 962), (550, 980), (515, 984), (480, 969), (430, 931), (340, 862), (260, 802), (150, 722), (112, 691), (90, 660), (80, 630), (84, 600), (94, 560)],
 'ponta oeste, até a saída para a Marechal Deodoro':[(94, 560), (95, 527), (91, 494), (80, 468), (65, 456)],
 'retorno oeste para a pista ao norte da plataforma sul':[(84, 600), (93, 574), (110, 560), (138, 553), (165, 559)],
 'ponta oeste, até o retorno noroeste':[(95, 527), (106, 482), (128, 430), (146, 370), (150, 312)],
 'ponta oeste, da pista ao sul da plataforma central até o retorno noroeste':[(175,487),(155,458),(146,420),(146,370),(150,312)],
 'retorno leste para a saída sul':[(712,772),(684,815),(662,850),(655,885),(662,920),(688,957)],
 'retorno leste, da entrada pela Bandeirantes para a ponta sul':[(722,826),(690,832),(660,853),(628,893)],
 'da entrada pela Bandeirantes para a pista entre as plataformas norte e central':[(780,853),(752,815),(720,778),(682,745),(640,713)],
 'ponta oeste, da pista ao sul da plataforma central até a saída da pista norte':[(175,487),(160,455),(152,420),(138,382),(108,347)],
 'saída para a Rua Benjamin Adese':[(108,347),(80,348),(50,358),(15,370),(-30,362),(-90,343)]}},
# General Osório: divisas e setas feitas sobre foto, alinhada pelos cantos das 2 plataformas (band3.py)
'terminal-general-osorio':{'M':[[1.30391, -0.04197, 488.1807], [0.0599, 1.39633, 565.74753]],'vias':{
 'entrada pela Santo Ângelo e pista oeste':[(103,795),(125,768),(178,748),(400,484),(560,294),(598,258),(650,241),(705,240)],
 'saída norte para a Mascarenhas de Moraes':[(705,240),(755,222),(783,185),(782,128)],
 'retorno norte, da pista oeste para a pista ao leste da plataforma oeste':[(650,241),(684,256),(697,300),(682,352),(637,404)],
 'pista ao leste da plataforma oeste, com saída para a Santo Ângelo':[(637,404),(326,773),(281,827),(230,869),(175,866),(135,850),(110,820)],
 'entrada sul pela Santo Ângelo':[(204,1240),(226,1185),(249,1145),(263,1100),(267,1060),(263,1010),(262,962)],
 'pista ao oeste da plataforma leste, até a pista da Coronel Antonino':[(262,962),(277,926),(310,888),(640,494),(770,339),(794,305),(824,281)],
 'da pista oeste para a pista da Coronel Antonino':[(705,240),(775,262),(824,281),(858,298),(897,320),(903,370),(874,433)],
 'da pista central para a saída norte':[(770,339),(790,300),(796,245),(783,185)],
 'entrada pela Mascarenhas de Moraes':[(999,76),(1040,78),(1068,105),(1075,145),(1060,200)],
 'entrada leste e pista da Coronel Antonino, com saída para a Santo Ângelo':[(1294,-87),(1240,-15),(1195,38),(1145,98),(1100,152),(1060,200),(964,316),(874,433),(603,754),(414,981),(373,1021),(319,1038),(265,1024),(218,1006),(175,985),(147,950)],
 'retorno sul, para a pista ao oeste da plataforma leste':[(319,1038),(281,1018),(264,990),(262,962)],
 'retorno norte, da pista central para a pista da Coronel Antonino':[(770,339),(800,303),(835,290),(868,303),(890,335),(893,378),(874,433)],
 'saída norte para a Mascarenhas de Moraes, virando à esquerda':[(782, 128), (777.8, 109.5), (765.3, 90.6), (744.8, 78.3), (717.1, 76.0), (677.9, 84.6), (622.6, 100.9)]}},
# Nova Bahia: contorno e setas sobre foto, alinhada pela plataforma (band9.py)
'terminal-nova-bahia':{'M':[[1.56733, 0.00079, 614.27419], [-0.00079, 1.56733, 660.68417]],'vias':{
 'entrada pela Cônsul Assaf Trad e pista oeste':[(32,751),(68,795),(112,838),(150,864),(190,878),(232,863),(270,825),(300,790),(700,314),(745,264),(790,234)],
 'saída norte para a Marquês de Herval':[(790,234),(832,215),(878,196),(935,155)],
 'retorno norte':[(790,234),(838,236),(870,264),(877,308),(860,353),(832,392)],
 'entrada pela Marquês de Herval':[(1010,297),(970,293),(932,293),(895,312),(865,350),(832,392)],
 'pista leste, para o sul':[(832,392),(436,862),(385,922),(350,955),(308,973)],
 'retorno sul':[(308,973),(268,968),(240,940),(230,905),(240,866),(270,825)],
 'entrada pela Cônsul Assaf Trad, vindo do sul':[(-54.1, 857.8), (-19.8, 824.2), (10.3, 807.8), (38.9, 802.8), (71.0, 814.9), (103.2, 840.7), (131.8, 865.0), (163.3, 879.3), (196.1, 877.9), (228.3, 860.8), (270, 825)]}},
# Júlio de Castilho: contorno e setas sobre foto, alinhada pelas 2 plataformas (band6.py)
'terminal-julio-de-castilho':{'M':[[1.28796, 0.01495, 577.60314], [-1e-05, 1.27046, 590.377]],'vias':{
 'entrada pela Júlio de Castilho':[(1180,1120),(1130,1117),(1085,1101),(1040,1064),(1005,1032),(972,1008),(940,992)],
 'pista leste, para o sul':[(590,158),(632,173),(664,210),(697,268),(998,788),(1046,860),(1072,905),(1079,935)],
 'retorno sul':[(1079,935),(1077,968),(1060,996),(1028,1012),(985,1012)],
 'pista entre as plataformas, para o norte':[(985,1012),(940,992),(908,962),(894,920),(892,880),(788,700),(593,365),(556,300),(535,262),(526,235),(532,203),(552,174),(590,158)],
 'pista oeste, para o norte':[(908,962),(868,942),(826,925),(796,895),(777,870),(545,470),(482,362),(446,300),(438,265),(447,237),(470,211),(506,186),(548,165),(590,158)],
 'saída oeste para a Júlio de Castilho':[(985,1012),(925,1023),(863,1037),(776,1062),(700,1085),(630,1098)],
 'saída leste para a Júlio de Castilho':[(1079,935),(1091,970),(1112,1015),(1140,1058),(1175,1110),(1220,1158),(1268,1177)],
 'saída para a Rua Gravatá':[(1112,1015),(1122,1045),(1126,1085),(1126,1120),(1127,1150),(1130,1180)]}},
# Morenão: contorno, setas e duas rotatórias sobre foto, alinhada pela plataforma (band8.py)
'terminal-morenao':{'M':[[1.65066, 0.00092, 656.47718], [-0.00092, 1.65066, 817.90978]],'vias':{
 'rotatória norte':[(148.0, 120.0), (146.1, 110.4), (140.7, 102.3), (132.6, 96.9), (123.0, 95.0), (113.4, 96.9), (105.3, 102.3), (99.9, 110.4), (98.0, 120.0), (99.9, 129.6), (105.3, 137.7), (113.4, 143.1), (123.0, 145.0), (132.6, 143.1), (140.7, 137.7), (146.1, 129.6), (148.0, 120.0)],
 'rotatória sul':[(293.0, 917.0), (291.1, 907.4), (285.7, 899.3), (277.6, 893.9), (268.0, 892.0), (258.4, 893.9), (250.3, 899.3), (244.9, 907.4), (243.0, 917.0), (244.9, 926.6), (250.3, 934.7), (258.4, 940.1), (268.0, 942.0), (277.6, 940.1), (285.7, 934.7), (291.1, 926.6), (293.0, 917.0)],
 'pista oeste, para o norte':[(285.7, 899.3), (271, 881), (256, 867), (242, 852), (230, 828), (116.5, 212), (119, 196), (127, 175), (136, 157), (140.7, 137.7)],
 'pista leste, para o sul':[(123.0, 145.0), (140, 158), (153, 182), (165, 215), (278, 830), (275, 850), (268, 865), (258, 881), (250.3, 899.3)],
 'norte: saída para a Costa e Silva, sentido norte':[(148.0, 120.0), (153, 102), (162, 82), (168, 55), (164, 10)],
 'norte: entrada pela Costa e Silva, sentido norte':[(199, 205), (190, 165), (171, 132), (157, 114), (140.7, 102.3)],
 'norte: saída para a Costa e Silva, sentido sul':[(98.0, 120.0), (94, 137), (84, 153), (77, 178), (79, 215)],
 'norte: entrada pelo corredor':[(12, -165), (33, -140), (70, 38), (74, 68), (80, 89), (89, 106), (98.0, 120.0)],
 'norte: entrada pela Costa e Silva, sentido sul':[(42, 5), (50, 45), (62, 72), (80, 89)],
 'sul: entrada pela Costa e Silva, sentido sul':[(194, 860), (206, 888), (228, 909), (238, 922), (250.3, 934.7)],
 'sul: saída para a Costa e Silva, sentido sul':[(243.0, 917.0), (241, 932), (233, 948), (222, 972), (219, 1000)],
 'sul: saída para a Costa e Silva, sentido norte':[(293.0, 917.0), (298, 902), (310, 886), (319, 865), (317, 838)],
 'sul: entrada pela Costa e Silva, sentido norte':[(341, 975), (334, 953), (319, 938), (302, 929), (293.0, 917.0)]}},
# Guaicurus: contorno, setas e duas rotatórias sobre foto, alinhada pela plataforma (band4.py)
'terminal-guaicurus':{'M':[[2.60906, 0.01427, 398.91015], [-0.01427, 2.60906, 244.5906]],'vias':{
 'rotatória norte':[(149, 122), (147, 100), (139, 76), (122, 58), (97, 51), (73, 59), (58, 76), (53, 100), (55, 122), (62, 143), (76, 163), (93, 177), (112, 182), (130, 177), (143, 160), (149, 140), (149, 122)],
 'rotatória sul':[(363.0, 823.0), (360.9, 812.3), (354.8, 803.2), (345.7, 797.1), (335.0, 795.0), (324.3, 797.1), (315.2, 803.2), (309.1, 812.3), (307.0, 823.0), (309.1, 833.7), (315.2, 842.8), (324.3, 848.9), (335.0, 851.0), (345.7, 848.9), (354.8, 842.8), (360.9, 833.7), (363.0, 823.0)],
 'pista oeste, para o norte':[(345.7, 797.1), (328, 790), (311, 785), (296, 780), (284, 769), (276, 752), (111, 240), (113, 223), (121, 207), (134, 188), (143, 160)],
 'pista leste, para o sul':[(112, 182), (131, 187), (150, 198), (165, 213), (177, 240), (341, 731), (347, 752), (343, 772), (331, 789), (315.2, 803.2)],
 'norte: saída para a Gury Marques, sentido norte':[(147, 100), (149, 80), (147, 58), (141, 22)],
 'norte: entrada pela Gury Marques, sentido norte':[(212, 192), (196, 168), (179, 146), (163, 126), (147, 100)],
 'norte: saída para a Gury Marques, sentido sul':[(73, 59), (56, 73), (47, 98), (46, 130), (50, 175)],
 'norte: entrada pela Gury Marques, sentido sul':[(43, 115), (48, 135), (59, 154), (75, 169), (93, 177)],
 'sul: entrada pela Gury Marques, sentido sul':[(247, 812), (260, 832), (279, 847), (301, 856), (319, 856), (335.0, 851.0)],
 'sul: saída para a Gury Marques, sentido sul':[(309.1, 812.3), (301, 823), (287, 832), (274, 845), (272, 868)],
 'sul: saída para a Gury Marques, sentido norte':[(345.7, 848.9), (363, 848), (380, 838), (392, 821), (395, 800), (389, 780)],
 'sul: entrada pela Gury Marques, sentido norte':[(411, 855), (402, 829), (390, 811), (377, 806), (366, 806), (354.8, 803.2)],
 'norte: saída para a pista da direita da Gury Marques, sentido norte':[(149, 140), (160.2, 119.2), (174.1, 96.1), (181.4, 70.1), (183.0, 44.8), (178.5, 19.5), (171.7, -3.7)],
 'sul: saída para a pista da direita da Gury Marques, sentido sul':[(309.1, 812.3), (301, 823), (274.1, 838.1), (265.7, 859.0), (258.7, 880.7), (254.2, 902.4), (256.7, 924.1), (263.0, 945.8)]}},
# Moreninha: contorno, setas e duas rotatórias sobre foto, alinhada pela plataforma (band7.py)
'terminal-moreninha':{'M':[[2.0014, -0.00502, 406.73112], [0.00502, 2.0014, 468.6283]],'vias':{
 'rotatória norte':[(479.0, 368.0), (476.7, 356.5), (470.2, 346.8), (460.5, 340.3), (449.0, 338.0), (437.5, 340.3), (427.8, 346.8), (421.3, 356.5), (419.0, 368.0), (421.3, 379.5), (427.8, 389.2), (437.5, 395.7), (449.0, 398.0), (460.5, 395.7), (470.2, 389.2), (476.7, 379.5), (479.0, 368.0)],
 'rotatória sul':[(210.0, 843.0), (207.7, 831.5), (201.2, 821.8), (191.5, 815.3), (180.0, 813.0), (168.5, 815.3), (158.8, 821.8), (152.3, 831.5), (150.0, 843.0), (152.3, 854.5), (158.8, 864.2), (168.5, 870.7), (180.0, 873.0), (191.5, 870.7), (201.2, 864.2), (207.7, 854.5), (210.0, 843.0)],
 'pista oeste, para o norte':[(207.7, 831.5), (199, 815), (191, 800), (189, 784), (197, 761), (372, 450), (384, 428), (396, 409), (410, 399), (427, 397), (449.0, 398.0)],
 'pista leste, para o sul':[(421.3, 379.5), (430, 394), (439, 408), (443, 421), (438, 439), (421, 470), (256, 760), (246, 778), (237, 795), (225, 806), (208, 812), (180.0, 813.0)],
 'norte: entrada pela Barreiras':[(436, 282), (432, 303), (431, 320), (431, 335), (427.8, 346.8)],
 'norte: saída para a Barreiras':[(421.3, 356.5), (414, 367), (403, 372), (390, 376), (379, 386), (366, 403)],
 'norte: entrada pela Tambaíba':[(461, 459), (467, 443), (471, 425), (471, 407), (470.2, 389.2)],
 'norte: saída para a Tambaíba':[(476.7, 379.5), (484, 373), (498, 368), (510, 359), (522, 345)],
 'sul: entrada pela Tambaíba':[(183, 930), (194, 910), (199, 892), (200, 878), (201.2, 864.2)],
 'sul: saída para a Tambaíba':[(207.7, 854.5), (214, 844), (225, 834), (239, 827), (252, 819), (266, 803)],
 'sul: entrada pela Barreiras':[(175, 730), (167, 752), (164, 770), (164, 787), (163, 806), (158.8, 821.8)],
 'sul: saída para a Barreiras':[(152.3, 831.5), (144, 836), (131, 838), (117, 844), (107, 855), (97, 868)]}},
# Hércules Maymone: contorno e setas sobre foto, alinhada pelas duas coberturas (band5.py)
'terminal-hercules-maymone':{'M':[[1.58818, 0.00585, 477.88817], [-0.00585, 1.58818, 679.76686]],'vias':{
 'pista leste, para o sul':[(395, 254), (430, 280), (456, 318), (480, 357), (511, 410), (592, 560), (671, 700), (696, 743), (710, 783), (707, 818), (697, 845), (684, 868), (669, 895), (652, 930), (636, 965), (619, 1010)],
 'pista oeste, para o norte':[(815, 957), (775, 935), (731, 906), (700, 882), (668, 862), (637, 846), (612, 828), (592, 800), (572, 760), (543, 700), (512, 640), (445, 525), (393, 440), (350, 368), (337, 325), (332, 290), (331, 258), (324, 222), (307, 190), (278, 158), (235, 132), (182, 116), (147, 95), (112, 63), (72, 22), (37, -13)],
 'norte: entrada pela Joaquim Murtinho':[(131, 160), (165, 192), (200, 211), (237, 221), (290, 231), (345, 238), (395, 254)],
 'norte: volta para a pista leste':[(332, 290), (337, 262), (354, 245), (376, 244), (395, 254)],
 'sul: volta para a pista oeste':[(707, 818), (694, 844), (670, 856), (640, 849), (612, 828)]}}}
ABRE='asfalto: '
def curva(p,n=8):   # Catmull-Rom centrípeta: passa por todos os pontos, sem laços
    P=[np.array(q,float) for q in p]; P=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o=[P[1]]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        t0=0; t1=t0+np.linalg.norm(b-a)**.5; t2=t1+np.linalg.norm(c-b)**.5; t3=t2+np.linalg.norm(d-c)**.5
        for t in np.linspace(t1,t2,n+1)[1:]:
            a1=(t1-t)/(t1-t0)*a+(t-t0)/(t1-t0)*b; a2=(t2-t)/(t2-t1)*b+(t-t1)/(t2-t1)*c; a3=(t3-t)/(t3-t2)*c+(t-t2)/(t3-t2)*d
            b1=(t2-t)/(t2-t0)*a1+(t-t0)/(t2-t0)*a2; b2=(t3-t)/(t3-t1)*a2+(t-t1)/(t3-t1)*a3; o.append((t2-t)/(t2-t1)*b1+(t-t1)/(t2-t1)*b2)
    return o
def todas():
    o=[]
    for s,t in V.items():
        r=R[s]; m=t.get('M') or [[t['f'],0,0],[0,t['f'],0]]
        for n,p in [*t['vias'].items(),*((ABRE+n,p) for n,p in t.get('abre',{}).items())]:
            g=[(m[0][0]*x+m[0][1]*y+m[0][2],m[1][0]*x+m[1][1]*y+m[1][2]) for x,y in curva(p)]
            g=[((x-r['mx'])/r['escala']+r['x0'],r['y1']-(y-r['my'])/r['escala']) for x,y in g]
            k=[shapely.LineString(g[i:i+9]).simplify(.05).coords for i in range(0,len(g)-1,8)]   # guarda os pontos do desenho: é neles que as pistas se ligam
            g=shapely.LineString([k[0][0]]+[c for q in k for c in q[1:]]); o.append((r['nome'],n,shapely.LineString([(r['lon0']+x/r['kx'],r['lat0']+y/r['ky']) for x,y in g.coords])))
    if os.path.exists(A+'/asfalto.json'):   # canteiros que ele apagou nas prévias (asfalto.py)
        for n,ls in json.load(open(A+'/asfalto.json')).items(): o+=[(n,ABRE+'apagado',shapely.LineString(l)) for l in ls]
    return o
if __name__=='__main__':
    o=todas()+[(n,k,shapely.LineString(l)) for n,k,l in json.load(open(A+'/ruas.json'))]   # ruas vizinhas com o traçado corrigido pela foto
    geo={"version":"1.1.0","primary_column":"geometry","columns":{"geometry":{"encoding":"WKB","geometry_types":[]}}}
    s=pa.schema([('id',pa.string()),('tipo',pa.string()),('terminal',pa.string()),('via',pa.string()),('geometry',pa.binary())],metadata={'geo':json.dumps(geo)})
    pq.write_table(pa.table({'id':[f'v{i}' for i in range(len(o))],'tipo':['asfalto' if x[1].startswith(ABRE) else x[1] if x[1].startswith('rua:') else 'via' for x in o],'terminal':[x[0] for x in o],'via':[x[1] for x in o],'geometry':[shapely.to_wkb(x[2]) for x in o]},s),sys.argv[1]); print([(x[1],round(x[2].length*108000)) for x in o])
