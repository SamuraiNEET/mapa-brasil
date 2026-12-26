import com.onthegomap.planetiler.*;
import com.onthegomap.planetiler.config.Arguments;
import com.onthegomap.planetiler.reader.*;
import com.onthegomap.planetiler.geo.*;
import java.nio.file.Path;
import java.util.*;

/** Mapa do Brasil para GPS: gera base.pmtiles (z0-14) e locais.pmtiles (z12-15) a partir do Overture Maps. */
public class Mapa implements Profile {
  final boolean pois;
  /** mapa visto de longe (zoom 0 a 9): as estradas saem inteiras, sem descartar os trechos curtos */
  final boolean longe;
  Mapa(boolean pois, boolean longe){ this.pois = pois; this.longe = longe; }

  static final Map<String,Integer> ROADZ = Map.ofEntries(
    Map.entry("motorway",4), Map.entry("trunk",5), Map.entry("primary",7), Map.entry("secondary",9), Map.entry("tertiary",11),
    Map.entry("unclassified",13), Map.entry("residential",13), Map.entry("living_street",13), Map.entry("unknown",13), Map.entry("busway",12),
    Map.entry("service",14), Map.entry("track",14), Map.entry("pedestrian",14), Map.entry("footway",14), Map.entry("cycleway",14), Map.entry("path",14), Map.entry("steps",14), Map.entry("bridleway",14));

  /** a restrição vale para ônibus e carros? */
  static boolean motor(Struct when){
    Struct using = when.get("using"), rec = when.get("recognized"), veh = when.get("vehicle");
    if(!when.get("during").isNull() || !using.asList().isEmpty() || !rec.asList().isEmpty() || !veh.asList().isEmpty()) return false;
    var modes = when.get("mode").asList();
    if(modes.isEmpty()) return true;
    for(var m : modes) if(Set.of("vehicle","motor_vehicle","car").contains(String.valueOf(m.asString()))) return true;
    return false;
  }
  interface Do { void run(double a, double b); }
  static void range(Struct r, Do d){
    var b = r.get("between").asList();
    if(b.size() < 2) d.run(0, 1); else d.run(b.get(0).asDouble() == null ? 0 : b.get(0).asDouble(), b.get(1).asDouble() == null ? 1 : b.get(1).asDouble());
  }
  static void set(FeatureCollector.Feature f, double a, double b, int z, String k, Object v){
    Object val = z > 0 ? com.onthegomap.planetiler.util.ZoomFunction.minZoom(z, v) : v;
    if(a <= 0 && b >= 1) f.setAttr(k, val); else f.linearRange(a, b).setAttr(k, val);
  }

  Object valor(String ref){ return longe ? com.onthegomap.planetiler.util.ZoomFunction.minZoom(8, ref) : ref; }
  void refRodovia(SourceFeature s, FeatureCollector.Feature f){
    for(var r : s.getStruct("routes").asList()){ var ref = r.get("ref").asString(); if(ref != null){ var net = r.get("network").asString(); f.setAttr("r", valor(net != null && net.startsWith("BR:") && net.length() == 5 && !ref.contains("-") ? net.substring(3) + "-" + ref : "BR".equals(net) && !ref.contains("-") ? "BR-" + ref : ref)); break; } }
  }
  void road(SourceFeature s, FeatureCollector out){
    String st = s.getString("subtype"), cl = s.getString("class"); 
    if("rail".equals(st)){ if(!"subway".equals(cl)) out.line("trilhos").setMinZoom(11).setAttr("k", cl).setMinPixelSize(0); return; }
    if("water".equals(st)){ out.line("ruas").setMinZoom(9).setAttr("k", "ferry").setAttr("n", s.getStruct("names").get("primary").asString()); return; }
    if(cl == null) cl = "unknown";
    int z = ROADZ.getOrDefault(cl, 14); String sub = s.getString("subclass");
    if("link".equals(sub)) z = Math.max(z, 10);
    if("sidewalk".equals(sub) || "crosswalk".equals(sub)) return;
    if("parking_aisle".equals(sub) || "driveway".equals(sub)) z = 14;
    var f = out.line("ruas").setMinZoom(z).setMinPixelSize(0).setBufferPixels(8).setPixelToleranceAtMaxZoom(.1)
      .setAttr("k", cl).setAttr("n", com.onthegomap.planetiler.util.ZoomFunction.minZoom(z >= 13 ? 14 : 12, s.getStruct("names").get("primary").asString()));
    int d = z >= 13 ? 14 : 12;
    if(longe){ if("link".equals(sub)) f.setAttr("l", 1); refRodovia(s, f); return; }
    if("link".equals(sub)) f.setAttr("l", 1);
    if("alley".equals(sub) || "parking_aisle".equals(sub) || "driveway".equals(sub)) f.setAttr("l", 2);
    refRodovia(s, f);
    // sentido: 1 = mão única no sentido do traçado, -1 = no sentido contrário; sem o atributo = mão dupla
    for(var a : s.getStruct("access_restrictions").asList()){
      var w = a.get("when"); if(!"denied".equals(a.get("access_type").asString()) || !motor(w)) continue;
      String h = w.get("heading").asString();
      range(a, (x, y) -> { if("backward".equals(h)) set(f, x, y, d, "o", 1); else if("forward".equals(h)) set(f, x, y, d, "o", -1); else set(f, x, y, 14, "x", 1); });
    }
    for(var a : s.getStruct("speed_limits").asList()){
      var m = a.get("max_speed"); if(m.isNull() || m.get("value").asInt() == null || !a.get("when").isNull() && !motor(a.get("when"))) continue;
      int v = "mph".equals(m.get("unit").asString()) ? (int)Math.round(m.get("value").asInt()*1.609) : m.get("value").asInt();
      String h = a.get("when").get("heading").asString();
      range(a, (x, y) -> set(f, x, y, 14, "backward".equals(h) ? "vb" : "v", v));
    }
    for(var a : s.getStruct("road_flags").asList()) for(var v : a.get("values").asList()){
      if("is_bridge".equals(v.asString())) range(a, (x, y) -> set(f, x, y, d, "b", 1));
      if("is_tunnel".equals(v.asString())) range(a, (x, y) -> set(f, x, y, d, "t", 1));
    }
    for(var a : s.getStruct("road_surface").asList()) if(Set.of("unpaved","gravel","dirt").contains(String.valueOf(a.get("value").asString()))) range(a, (x, y) -> set(f, x, y, 14, "s", 1));
  }

  static final Map<String,String> G = new HashMap<>();
  static void g(String k, String... cs){ for(var c : cs) G.put(c, k); }
  static {
    g("comida","restaurant","casual_eatery","bar","fast_food_restaurant","cafe","coffee_shop","smoothie_juice_bar","food_and_drink","food_service","food_truck_stand","brewery","lounge","alcoholic_beverage_venue","bakery");
    g("mercado","food_and_beverage_store","convenience_store","warehouse_club_store","farmers_market","grocery_store","supermarket");
    g("combustivel","gas_station","fueling_station","ev_charging_station");
    g("farmacia","pharmacy_and_drug_store","pharmacy");
    g("saude","hospital","primary_care_or_general_clinic","dental_clinic","diagnostics_imaging_or_lab_service","behavioral_or_mental_health_clinic","physical_medicine_and_rehabilitation","health_care","specialized_health_care","outpatient_care_facility","medical_service","complementary_and_alternative_medicine","surgery","vision_or_eye_care_clinic","reproductive_perinatal_and_womens_care","pediatric_clinic","emergency_or_urgent_care_facility");
    g("banco","bank_or_credit_union","atm");
    g("hotel","hotel","lodging","inn","bed_and_breakfast","private_lodging","motel","resort","hostel","campground");
    g("escola","place_of_learning","elementary_school","specialty_school","college_university","education","preschool","high_school","middle_school","library","campus_building","educational_service","tutoring_service");
    g("oficina","automotive_service","vehicle_parts_store","vehicle_service","auto_dealer","vehicle_dealer","car_wash");
    g("igreja","christian_place_of_worship","religious_organization","place_of_worship");
    g("lazer","gym","park","beach","fitness_studio","sport_or_fitness_facility","arts_and_entertainment","music_venue","historic_site","sport_or_recreation_club","stadium_arena","sports_and_recreation","sport_field","museum","art_gallery","movie_theater","cultural_center","dance_club","public_plaza","swimming_pool","gaming_venue","event_venue","zoo","theatre_venue","amusement_attraction");
    g("governo","government_office","government_department","community_and_government","courthouse","public_utility","post_office","fire_station");
    g("policia","police_station");
    g("transporte","airport","public_transit_facility_or_service","parking","taxi_or_ride_share_service","bus_station","train_station","travel_and_transportation");
  }
  static final Set<String> NOT = Set.of("river","lake","mountain","b2b_service","b2b_industrial_and_machine_service");
  void place(SourceFeature s, FeatureCollector out){
    String n = s.getStruct("names").get("primary").asString(), b = s.getString("basic_category"); 
    Double cf = s.getStruct("confidence").asDouble(); if(n == null || cf == null || cf < .6) return;
    if(b != null && NOT.contains(b) || "permanently_closed".equals(s.getString("operating_status"))) return;
    String k = b == null ? "outro" : G.getOrDefault(b, b.endsWith("_store") || b.equals("shopping") || b.equals("shopping_mall") ? "loja" : b.endsWith("_restaurant") ? "comida" : "servico");
    boolean big = Set.of("hospital","shopping_mall","airport","police_station","college_university","stadium_arena","gas_station","department_store","courthouse").contains(String.valueOf(b));
    int sort = (big ? 0 : k.equals("servico") || k.equals("outro") ? 2000 : 1000) + (int)Math.round((1 - cf)*900);
    out.point("locais").setMinZoom(big && cf > .75 ? 13 : 15).setSortKey(sort).setBufferPixels(0).setPointLabelGridSizeAndLimit(14, 32, 1)
      .setAttr("k", k).setAttr("n", n.length() > 60 ? n.substring(0, 60) : n).setAttr("g", big ? 1 : null);
  }
  /** plataformas do Terminal General Osório marcadas como se fossem outros terminais */
  static final Set<String> PLATAFORMAS = Set.of("3ad4a9f2-d8d9-38d0-a729-ce89be5c5ec4","84ccfcd9-0d4a-341a-9ef7-59f3e67e37b6");
  /** pontos e locais repetidos dentro dos terminais */
  static final Set<String> IGNORAR = new HashSet<>();
  static { try { IGNORAR.addAll(java.nio.file.Files.readAllLines(Path.of("ov", "ignorar.txt"))); } catch(java.io.IOException e){ throw new RuntimeException(e); } }
  void infra(SourceFeature s, FeatureCollector out){
    String c = s.getString("class"); if(c == null || !s.isPoint() && !c.equals("bus_station")) return;
    String k = switch(c){ case "bus_stop" -> "ponto"; case "bus_station" -> "terminal"; case "traffic_signals" -> "semaforo"; case "toll_booth" -> "pedagio"; default -> null; };
    if(k == null || PLATAFORMAS.contains(String.valueOf(s.getString("id")))) return;
    String nome = s.getStruct("names").get("primary").asString(); if(nome != null){ if(nome.startsWith("Terrminal Rodov")) return; nome = nome.replace("Guiacurus", "Guaicurus"); }
    var f = s.isPoint() ? out.point("onibus") : out.pointOnSurface("onibus");
    f.setMinZoom(k.equals("terminal") ? 12 : 14).setBufferPixels(0).setAttr("k", k).setAttr("n", k.equals("semaforo") ? null : nome);
  }

  @Override public void processFeature(SourceFeature s, FeatureCollector out){
    String src = s.getSource();
    if(IGNORAR.contains(String.valueOf(s.getString("id")))) return;
    if(pois){ if(src.equals("place")) place(s, out); return; }
    switch(src){
      case "segment" -> road(s, out);
      case "infrastructure" -> infra(s, out);
      case "pontos" -> { if(s.isPoint()) out.point("onibus").setMinZoom(14).setBufferPixels(0).setAttr("k", "ponto").setAttr("n", s.getString("nome")).setAttr("l", s.getString("linhas")); }
      case "terminais" -> { if(s.canBePolygon()) out.polygon("terminais").setMinZoom(14).setSortKey(List.of("patio","grama","plataforma","predio").indexOf(s.getString("k"))).setMinPixelSize(0).setPixelToleranceAtMaxZoom(0).setBufferPixels(4).setAttr("k", s.getString("k")); }
      /* pistas de dentro dos terminais, desenhadas pelo Renato (vias.py): mão única no sentido do traçado, 5,6 m de largura */
      case "vias" -> { if(s.canBeLine() && String.valueOf(s.getString("tipo")).startsWith("rua:")) out.line("ruas").setMinZoom(14).setMinPixelSize(0).setBufferPixels(8).setPixelToleranceAtMaxZoom(0).setAttr("k", s.getString("tipo").substring(4)).setAttr("o", 1).setAttr("n", s.getString("terminal"));   /* rua de mão única com o traçado corrigido pela foto */
        else if(s.canBeLine()){ boolean via = !"asfalto".equals(s.getString("tipo")); var f = out.line("ruas").setMinZoom(14).setMinPixelSize(0).setBufferPixels(8).setPixelToleranceAtMaxZoom(0).setAttr("k", via ? "busway" : "service"); if(!via) f.setAttr("l", 1).setAttr("a", 1); else f.setAttr("l", 2).setAttr("o", 1).setAttr("n", s.getString("terminal")); } }
      case "ocean" -> { if(s.canBePolygon()) out.polygon("agua").setMinZoom(0).setMinPixelSize(2).setBufferPixels(4).setPixelToleranceAtMaxZoom(.35).setPixelTolerance(.35); }
      case "water" -> {
        String c = s.getString("class"), st = s.getString("subtype"), n = s.getStruct("names").get("primary").asString();
        if(s.canBePolygon()) { if(!"swimming_pool".equals(c) && !"ocean".equals(st)) out.polygon("agua").setMinZoom(4).setMinPixelSize(2).setBufferPixels(4).setPixelToleranceAtMaxZoom(.35).setPixelTolerance(.35); }
        else if(s.canBeLine() && (n != null || !"stream".equals(st))) out.line("rios").setMinZoom("river".equals(st) || "river".equals(c) ? 9 : "canal".equals(st) ? 13 : 14).setMinPixelSize(4).setPixelToleranceAtMaxZoom(.35).setPixelTolerance(.35).setAttr("n", com.onthegomap.planetiler.util.ZoomFunction.minZoom(12, n)).setAttr("k", "river".equals(st) ? 1 : null);
      }
      case "land_use" -> {
        String c = String.valueOf(s.getString("class")), st = String.valueOf(s.getString("subtype"));
        String k = switch(st){ case "park","recreation","golf","protected","horticulture" -> st.equals("protected") ? null : "verde"; case "residential" -> "urbano"; case "developed" -> "comercio"; case "education" -> "escola"; case "medical" -> "saude"; case "cemetery" -> "cemiterio"; case "military" -> "militar"; case "pedestrian" -> "praca"; default -> null; };
        if(k != null && s.canBePolygon()) out.polygon("areas").setMinZoom(k.equals("urbano") ? 8 : 11).setMinPixelSize(3).setPixelToleranceAtMaxZoom(.3).setPixelTolerance(.3).setAttr("k", k).setAttr("n", k.equals("verde") || k.equals("escola") || k.equals("saude") ? com.onthegomap.planetiler.util.ZoomFunction.minZoom(14, s.getStruct("names").get("primary").asString()) : null);
      }
      case "division_boundary" -> { String st = s.getString("subtype"); if(s.canBeLine() && ("country".equals(st) || "region".equals(st))) out.line("limites").setMinZoom("country".equals(st) ? 0 : 3).setMinPixelSize(0).setAttr("k", st); }
      case "division" -> {
        String st = String.valueOf(s.getString("subtype")), n = s.getStruct("names").get("primary").asString(); if(n == null || !"BR".equals(s.getString("country"))) return;
        Integer p = s.getStruct("population").asInt(); int pop = p == null ? 0 : p;
        String c = String.valueOf(s.getString("class"));
        if(st.equals("region")) out.point("nomes").setMinZoom(3).setMaxZoom(6).setAttr("k", "estado").setAttr("n", n).setBufferPixels(64);
        else if(st.equals("locality")) { boolean city = c.equals("city") || c.equals("town"); int z = pop > 1000000 ? 4 : pop > 300000 ? 6 : pop > 100000 ? 7 : pop > 30000 ? 8 : city ? 9 : 11; out.point("nomes").setMinZoom(z).setSortKeyDescending(Math.min(pop/100, 900000)).setAttr("k", city || pop > 30000 ? "cidade" : "vila").setAttr("n", n).setAttr("p", pop > 0 ? pop : null).setBufferPixels(city ? 32 : 8); }
        else if(Set.of("neighborhood","macrohood","microhood","borough").contains(st)) out.point("nomes").setMinZoom(st.equals("microhood") ? 14 : 12).setAttr("k", "bairro").setAttr("n", n).setBufferPixels(8);
      }
      default -> {}
    }
  }
  /** une trechos seguidos com os mesmos atributos sem nunca inverter o sentido (fim de um = começo do outro) */
  static List<VectorTile.Feature> unirNoSentido(List<VectorTile.Feature> in){
    Map<Map<String,Object>, List<VectorTile.Feature>> by = new LinkedHashMap<>();
    for(var f : in) by.computeIfAbsent(f.tags(), k -> new ArrayList<>()).add(f);
    List<VectorTile.Feature> out = new ArrayList<>();
    for(var g : by.values()){
      List<org.locationtech.jts.geom.Coordinate[]> ls = new ArrayList<>();
      for(var f : g){
        try {
          var geo = f.geometry().decode();
          for(int i = 0; i < geo.getNumGeometries(); i++) if(geo.getGeometryN(i) instanceof org.locationtech.jts.geom.LineString l && l.getNumPoints() > 1) ls.add(l.getCoordinates());
        } catch(GeometryException e){ /* trecho menor que a resolução do bloco */ }
      }
      Map<org.locationtech.jts.geom.Coordinate, ArrayDeque<Integer>> start = new HashMap<>(); Map<org.locationtech.jts.geom.Coordinate, Integer> ends = new HashMap<>();
      for(int i = 0; i < ls.size(); i++){ start.computeIfAbsent(ls.get(i)[0], k -> new ArrayDeque<>()).add(i); ends.merge(ls.get(i)[ls.get(i).length-1], 1, Integer::sum); }
      boolean[] used = new boolean[ls.size()]; List<org.locationtech.jts.geom.LineString> done = new ArrayList<>();
      for(int pass = 0; pass < 2; pass++) for(int i = 0; i < ls.size(); i++){
        if(used[i] || pass == 0 && ends.containsKey(ls.get(i)[0])) continue;   // primeiro os que não continuam outro trecho
        List<org.locationtech.jts.geom.Coordinate> c = new ArrayList<>(); int cur = i;
        while(cur >= 0){
          used[cur] = true; var a = ls.get(cur); for(int j = c.isEmpty() ? 0 : 1; j < a.length; j++) c.add(a[j]);
          var q = start.get(a[a.length-1]); cur = -1; while(q != null && !q.isEmpty()){ int n = q.poll(); if(!used[n]){ cur = n; break; } }
        }
        done.add(GeoUtils.JTS_FACTORY.createLineString(c.toArray(new org.locationtech.jts.geom.Coordinate[0])));
      }
      if(!done.isEmpty()) out.add(g.get(0).copyWithNewGeometry(done.size() == 1 ? done.get(0) : GeoUtils.createMultiLineString(done)));
    }
    return out;
  }
  @Override public List<VectorTile.Feature> postProcessLayerFeatures(String layer, int z, List<VectorTile.Feature> items) throws GeometryException {
    if(layer.equals("ruas")){
      // as ruas de mão única não podem ser unidas: a união pode inverter o sentido do traçado
      List<VectorTile.Feature> one = new ArrayList<>(), two = new ArrayList<>();
      for(var i : items) (i.tags().containsKey("o") || i.tags().containsKey("vb") ? one : two).add(i);
      var r = new ArrayList<>(FeatureMerge.mergeLineStrings(two, longe || z >= 13 ? 0 : z >= 11 ? .5 : 2, z >= 14 ? .1 : .25, 8)); r.addAll(unirNoSentido(one)); return r;
    }
    if(layer.equals("rios") || layer.equals("limites") || layer.equals("trilhos")) return FeatureMerge.mergeLineStrings(items, z >= 13 ? 0 : 1, .25, 4);
    if(layer.equals("agua") || layer.equals("areas")) return z >= 14 ? FeatureMerge.mergeMultiPolygon(items) : FeatureMerge.mergeOverlappingPolygons(items, 1);
    return items;
  }
  @Override public String name(){ return pois ? "Locais do Brasil" : "Mapa do Brasil"; }
  @Override public String attribution(){ return "<a href=\"https://www.openstreetmap.org/copyright\">© OpenStreetMap</a>, <a href=\"https://overturemaps.org\">Overture Maps Foundation</a>"; }

  public static void main(String[] a) throws Exception {
    boolean pois = a[0].equals("locais"), longe = a[0].equals("longe");
    String mz = pois ? "15" : longe ? "9" : "14";
    // de longe aparecem mar e névoa em volta do Brasil: a área é maior
    var args = Arguments.fromArgsOrConfigFile("--minzoom=" + (pois ? 13 : 0), "--maxzoom=" + mz, "--render_maxzoom=" + mz, "--force", longe ? "--bounds=-84,-42,-20,14" : "--bounds=-74.1,-33.9,-28.6,5.4");
    var p = Planetiler.create(args).setProfile(new Mapa(pois, longe));
    for(var s : pois ? List.of("place") : longe ? List.of("segment","water","land_use","division_boundary","division","ocean") : List.of("segment","water","land_use","division_boundary","division","infrastructure","ocean","terminais","vias","pontos")) p.addParquetSource(s, List.of(Path.of(longe ? "ovl" : "ov", s + ".parquet")));
    p.overwriteOutput(Path.of("out/" + a[0] + ".pmtiles")).run();
  }
}
