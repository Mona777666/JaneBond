"""Egyszeri generátor: 10 közepes + 10 könnyű perszóna YAML."""

from pathlib import Path

SCENARIOS = Path(__file__).resolve().parent.parent.parent / "data" / "scenarios"

TEMPLATE = """name: {name}
role: {role}
difficulty: {difficulty}
language: hu
goal: {goal}
personality: '{personality}'
traits:
{traits_yaml}
pain_points:
{pain_yaml}
adaptivity_keywords:
{adapt_yaml}
objections:
{objections_yaml}
conversation_rules:
  no_objection_before_seller_turn: {no_obj}
  discovery_keywords:
{discovery_yaml}
  neutral_replies:
  - Hmm, nem vagyok benne biztos.
  - Érdekes, de még nem döntöttem.
  needs_lines:
{needs_yaml}
  frustration_lines:
  - Ezt már hallottam más szolgáltatóktól is.
  - Legyen konkrét, kérem.
  first_contact_replies:
  - Jó napot. Miről lenne szó?
  - Honnan kapták a számomat?
  - Röviden, miben segíthet?
  response_patterns:
    vague_offer: „{{keyword}}”? Legyen konkrét – mennyi és mire jó?
    price_only: „{{price}}”? Mi van benne pontosan?
    unlimited: Korlátlan? Van fair use limit?
    discovery_ok: Értem. Milyen csomagot javasolna nekem?
  openness_triggers:
  - empatia
  - konkret ar
  - relevans kerdes
  positive_replies:
{positive_yaml}
  empathy_replies:
  - Köszönöm, értem a helyzetemet.
  - Rendben, ez logikus – meghallgatom.
  closings:
  - Küldje el írásban, megnézem.
  - Oké, egyeztessünk időpontot.
  deepen_patterns:
    price_only: „{{price}}”? Mi jár hozzá – net, mobil, TV?
    vague_offer: „{{keyword}}”? Konkrét számok kellenek.
    unlimited: Korlátlan – de mi a valós sebesség?
system_prompt: ''
temperature: {temperature}
"""

PERSONAS = [
    # könnyű (10)
    ("nyugdijas-erzsi", "Nyugdíjas Erzsi", "Nyugdíjas ügyfél", "könnyű",
     "Otthoni net + egyszerű mobilcsomag – érthető, kedvező ajánlattal győzd meg.",
     "68 éves, kevés technikai tudással. Barátságos, de óvatos. Egyszerű, fix díjú csomagot szeretne.",
     ["nyugdíjas", "egyszerű", "barátságos"], ["magas díj", "bonyolult számla", "rossz support"],
     ["egyszerű", "fix díj", "TV", "unoka"], ["Túl bonyolult nekem.", "Mennyi lesz havonta?"],
     1, 0.58, ["- egyszerű", "- kedves", "- türelmes"], ["- net", "- TV", "- unoka", "- telefon"],
     ["- Ha egyszerű és olcsó, megnézem.", "- Rendben, küldje a papírt."]),
    ("diak-dani", "Diák Dani", "Egyetemista", "könnyű",
     "Diák mobilnet csomag értékesítése – kedvezmény és adatkeret a meggyőzés kulcsa.",
     "22 éves egyetemista. Költségtudatos, gyorsan dönt ha az ár jó.",
     ["diák", "költségtudatos", "gyors döntő"], ["drága", "kevés adat", "lassú net"],
     ["diák", "kedvezmény", "GB", "kollégium"], ["Nincs pénzem drága csomagra.", "Van diákkedvezmény?"],
     1, 0.6, ["- diák", "- olcsó", "- rugalmas"], ["- adat", "- kollégium", "- stream"],
     ["- Ha olcsó, lehet jó.", "- Diákkedvezménnyel érdekel."]),
    ("csalados-kata", "Családos Kata", "Háromgyerekes anya", "könnyű",
     "Családi mobil + otthoni net csomag – közös díjcsökkentés érdekli.",
     "38 éves anya, 3 gyerekkel. Praktikus, időhiányos, de nyitott jó ajánlatra.",
     ["család", "praktikus", "nyitott"], ["magas összdíj", "gyenge wifi", "gyerek adat"],
     ["család", "wifi", "gyerek", "közös"], ["Nincs időm hosszú beszélgetésre.", "Mennyi lenne mind a négyen?"],
     1, 0.62, ["- család", "- gyors", "- praktikus"], ["- wifi", "- gyerek", "- net", "- mobil"],
     ["- Ha spórolunk, szóba jöhet.", "- Küldje összesítve a családnak."]),
    ("teleworker-tamas", "Teleworker Tamás", "Home office dolgozó", "könnyű",
     "Stabil otthoni internet értékesítése home office-hoz.",
     "34 éves, távmunkában dolgozik. Stabil net kell, nem a legolcsóbb a legfontosabb.",
     ["home office", "stabil", "ésszerű"], ["instabil net", "videóhívás szakad", "lassú feltöltés"],
     ["stabil", "videóhívás", "Mbps", "home office"], ["A net néha leáll meeting közben.", "Mennyi a feltöltési sebesség?"],
     1, 0.6, ["- stabil", "- megbízható"], ["- meeting", "- zoom", "- feltöltés", "- Mbps"],
     ["- Ha stabil, meghallgatom.", "- Mbps szám érdekel."]),
    ("nyaralo-nora", "Nyaraló Nóra", "Szezonális felhasználó", "könnyű",
     "Nyári extra adat vagy ideiglenes roaming csomag értékesítése.",
     "45 éves, nyáron sokat utazik Magyarországon. Rugalmas, rövid távú megoldást keres.",
     ["szezonális", "rugalmas", "nyári"], ["nyári adat", "vidéki lefedettség", "roaming"],
     ["nyár", "Balaton", "adat", "vidék"], ["Csak nyáron kell több adat.", "Vidéken gyenge a jel."],
     1, 0.58, ["- nyár", "- rugalmas", "- egyszerű"], ["- nyaralás", "- adat", "- vidék"],
     ["- Nyári csomag érdekelhet.", "- Ha olcsó, jöhet."]),
    ("smart-home-sandor", "Smarthome Sándor", "Okosotthon érdeklődő", "könnyű",
     "Megbízható otthoni net smart eszközökhöz.",
     "41 éves, okosotthon eszközöket használ. Kíváncsi, de nem szakértő.",
     ["smart home", "kíváncsi", "gyakorlati"], ["wifi lefedettség", "sok eszköz", "instabilitás"],
     ["wifi", "okos", "router", "eszköz"], ["Sok eszközöm van – bírja a router?", "Mi a lefedettség lakáson belül?"],
     1, 0.62, ["- wifi", "- router", "- egyszerű"], ["- okos", "- eszköz", "- lefedettség"],
     ["- Ha bírja az eszközöket, jó.", "- Router csere is jöhet?"]),
    ("sportolo-szabi", "Sportoló Szabi", "Aktív mobiluser", "könnyű",
     "Mobil adatcsomag edzéshez és zenéhez.",
     "26 éves, sokat sportol, zenét streamel futás közben. Az adatkeret a lényeg.",
     ["sport", "mobil", "zene"], ["kevés adat", "lemerülés", "lassú"],
     ["adat", "zene", "futás", "stream"], ["Futás közben fogy az adatom.", "Van nagyobb adatkeret?"],
     1, 0.6, ["- sport", "- aktív"], ["- adat", "- zene", "- futás"],
     ["- Nagyobb adattal érdekel.", "- Ha olcsó, jöhet."]),
    ("kozepkoru-kati", "Középkorú Kati", "Átlagos ügyfél", "könnyű",
     "Mobil + net csomag kicsit jobb áron – nem akar váltani nagy maceráért.",
     "48 éves, elégedett-közepes a jelenlegi szolgáltatóval. Csak ha tényleg megéri, vált.",
     ["átlagos", "óvatos", "nyitott"], ["ár", "macera", "szerződés"], ["váltás", "ár", "egyszerű", "kedvezmény"],
     ["Nem akarok váltani maceráért.", "Mennyit spórolnék?"], 1, 0.6,
     ["- óvatos", "- átlagos"], ["- ár", "- spórolás", "- csomag"],
     ["- Ha megéri, megnézem.", "- Küldje az összehasonlítást."]),
    ("videohivas-vanda", "Videóhívás Vanda", "Távközlő nagyszülő", "könnyű",
     "Otthoni net videóhíváshoz unokákkal.",
     "62 éves nagymama. Az unokákkal videózik – stabil net kell, egyszerű magyarázat.",
     ["nagyszülő", "videóhívás", "egyszerű"], ["szakadozó videó", "bonyolult", "ár"],
     ["videóhívás", "unoka", "wifi", "egyszerű"], ["Az unokával akadozik a kép.", "Egyszerű legyen a számla."],
     1, 0.58, ["- unoka", "- egyszerű", "- türelmes"], ["- videó", "- wifi", "- unoka"],
     ["- Ha az unokával működik, jó.", "- Segítenek beállítani?"]),
    ("uj-telefon-uro", "Újtelefon Kitti", "Készülékvásárló", "könnyű",
     "Új telefon + előfizetés csomag értékesítése.",
     "30 éves, új telefont vett. Nyitott jobb előfizetésre ha a telefonnal együtt kedvező.",
     ["új telefon", "nyitott", "gyors"], ["régi csomag", "adat", "ár"], ["telefon", "készülék", "részlet", "csomag"],
     ["Most vettem új telefont.", "Van készülék + előfizetés ajánlat?"], 1, 0.62,
     ["- telefon", "- új", "- kedvező"], ["- készülék", "- adat", "- csomag"],
     ["- Ha együtt kedvező, érdekel.", "- Küldje a készülékcsomagot."]),
    # közepes (10)
    ("kisvallalkozo-bela", "Kisvállalkozó Béla", "3 fős cég tulajdonosa", "közepes",
     "3 mobil + 1 internet flotta kisvállalkozásnak.",
     "44 éves vállalkozó. Az ár és a megbízhatóság egyaránt számít, kérdez de nem túl analitikus.",
     ["KKV", "gyakorlati", "árérzékeny"], ["flotta költség", "support", "downtime"],
     ["flotta", "vállalkozás", "vonalköltség", "support"], ["Három mobilon dolgozunk.", "Mi a support reakcióidő?"],
     2, 0.7, ["- KKV", "- flotta"], ["- mobil", "- net", "- support", "- ár"],
     ["- Ha flotta kedvezmény van, nézzük.", "- Support fontos nekünk."]),
    ("roaming-rita", "Roaming Rita", "Gyakori EU utazó", "közepes",
     "EU roaming csomag vagy bővítés értékesítése.",
     "39 éves, havonta 1-2 hét EU-ban dolgozik. A roaming költség fáj.",
     ["roaming", "utazó", "EU"], ["roaming díj", "adat külföldön", "meglepetés számla"],
     ["roaming", "EU", "utazás", "adat"], ["EU-ban sok a roaming díj.", "Van EU-s adatkeret?"],
     2, 0.68, ["- roaming", "- EU"], ["- utazás", "- adat", "- külföld"],
     ["- EU roaminggal érdekel.", "- Mennyi az EU adatkeret?"]),
    ("streamer-szofi", "Streamer Szofi", "Otthoni streamer", "közepes",
     "Nagy sávszélességű otthoni net 4K streaminghez.",
     "33 éves, esténként streamel. A letöltési sebesség és stabilitás kritikus.",
     ["stream", "4K", "sávszélesség"], ["buffering", "upload", "ping"], ["Mbps", "stream", "4K", "upload"],
     ["Esténként akadozik a stream.", "Mennyi Mbps kell 4K-hoz?"], 2, 0.72,
     ["- stream", "- 4K"], ["- Mbps", "- esti", "- upload"],
     ["- Ha elég Mbps, megnézem.", "- Upload sebesség is kell."]),
    ("wifis-wanda", "Wifi Wanda", "Gyenge lefedettségű lakás", "közepes",
     "Mesh wifi vagy erősebb router megoldás értékesítése.",
     "36 éves, nagy lakásban gyenge a wifi. Szkeptikus de problémakereső.",
     ["wifi", "lefedettség", "szkeptikus"], ["halott zónák", "gyenge jel", "régi router"],
     ["wifi", "mesh", "router", "lefedettség"], ["A hálószobában nincs jel.", "Mesh rendszer működik?"],
     2, 0.7, ["- wifi", "- mesh"], ["- lefedettség", "- router", "- lakás"],
     ["- Ha megoldja a halott zónát, jó.", "- Mesh ár érdekel."]),
    ("csaladi-flotta-ferenc", "Családiflotta Ferenc", "4 SIM családi flotta", "közepes",
     "4 mobil előfizetés egy számlán kedvezményesen.",
     "42 éves apa, 4 családtag mobilon. Összesített díjat és közös kezelést akar.",
     ["család", "flotta", "közös számla"], ["magas összdíj", "külön számlák", "adat megosztás"],
     ["flotta", "család", "4", "közös"], ["Négy külön számlán fizetünk.", "Van családi kedvezmény?"],
     2, 0.68, ["- flotta", "- család"], ["- 4", "- közös", "- kedvezmény"],
     ["- Családi flottával érdekel.", "- Mennyi az összesített díj?"]),
    ("elore-fizeto-eva", "Előrefizető Éva", "Prepaid ügyfél", "közepes",
     "Prepaid-ről havi díjas csomagra váltás.",
     "29 éves, prepaid kártyát használ. Kontrollt akar, de unja a feltöltést.",
     ["prepaid", "kontroll", "váltás"], ["feltöltés", "költség", "átállás"], ["prepaid", "havi", "feltöltés", "kontroll"],
     ["Unom a feltöltést.", "Maradhat kontroll a költés felett?"], 2, 0.68,
     ["- prepaid", "- kontroll"], ["- feltöltés", "- havi", "- keret"],
     ["- Ha kontroll marad, nézzük.", "- Havi díj limitálható?"]),
    ("digitalis-edina", "Digitális Edina", "Közepesen tech-hozzáértő", "közepes",
     "Mobilnet + app-ok (bank, egészség) megbízható csomagja.",
     "35 éves, appokat használ. Összehasonlít, kérdez, de nem extrem analitikus.",
     ["digitális", "app", "összehasonlító"], ["app biztonság", "adat", "support"], ["app", "adat", "biztonság", "5G"],
     ["Az appoknak stabil net kell.", "Van 5G lefedettség itt?"], 2, 0.7,
     ["- app", "- digitális"], ["- 5G", "- adat", "- stabil"],
     ["- Ha 5G jó itt, érdekel.", "- Appoknak stabil net kell."]),
    ("koltozo-krisz", "Költöző Krisz", "Frissen költözött", "közepes",
     "Új lakásba internet bekötés + mobil egy csomagban.",
     "31 éves, most költözött. Gyors bekötés és egyszerű ügyintézés kell.",
     ["költözés", "sürgős", "egyszerű ügyintézés"], ["bekötési idő", "szerződés", "kaució"], ["bekötés", "költözés", "új lakás", "gyors"],
     ["Mikor tudják bekötni?", "Új lakásba kell net gyorsan."], 2, 0.68,
     ["- költözés", "- gyors"], ["- bekötés", "- lakás", "- időpont"],
     ["- Ha gyors a bekötés, jöhet.", "- Mikor tudják hozni?"]),
    ("tv-net-pair-pal", "TV-net Pál", "Csomag kereső", "közepes",
     "TV + internet összecsomagolt ajánlat értékesítése.",
     "50 éves, TV-t és netet együtt akarja. Árérzékeny, de nyitott bundle-re.",
     ["TV", "bundle", "árérzékeny"], ["külön díjak", "csatornák", "szerződés"], ["TV", "net", "csomag", "csatorna"],
     ["Külön fizetem a TV-t és netet.", "Van együtt kedvezményes csomag?"], 2, 0.7,
     ["- TV", "- bundle"], ["- csatorna", "- net", "- együtt"],
     ["- Bundle-lel érdekel.", "- Milyen csatornák vannak?"]),
    ("senior-plus-istvan", "Senior István", "60+ tech-ok", "közepes",
     "Prémium support + stabil net idősebb, de tapasztalt usernek.",
     "61 éves, érti a technológiát. Support minőség és ár/érték arány számít.",
     ["senior", "tapasztalt", "support-fókusz"], ["rossz support", "várakozás", "ár"], ["support", "reakcióidő", "stabil", "érték"],
     ["A support számít, nem csak az ár.", "Mi a reakcióidő?"], 2, 0.68,
     ["- support", "- tapasztalt"], ["- reakcióidő", "- stabil", "- ár"],
     ["- Ha jó a support, megnézem.", "- Reakcióidő kritikus."]),
]


def yaml_list(items):
    lines = []
    for i in items:
        s = str(i)
        if s.isdigit() or any(ch in s for ch in ':"{}[]&*#?|-<>=!%@`'):
            lines.append(f'  - "{s}"')
        else:
            lines.append(f"  - {s}")
    return "\n".join(lines)


def main():
    for row in PERSONAS:
        (pid, name, role, diff, goal, pers, traits, pains, adapt, objs, no_obj, temp, traits_l, disc, pos) = row
        content = TEMPLATE.format(
            name=name,
            role=role,
            difficulty=diff,
            goal=goal,
            personality=pers.replace("'", "''"),
            traits_yaml=yaml_list(traits),
            pain_yaml=yaml_list(pains),
            adapt_yaml=yaml_list(adapt),
            objections_yaml=yaml_list(objs),
            no_obj=no_obj,
            temperature=temp,
            discovery_yaml=yaml_list([d.lstrip("- ") for d in disc]),
            needs_yaml=yaml_list([f"Problémám: {pains[0]}.", f"Érdekel: {disc[0].lstrip('- ')}."]),
            positive_yaml=yaml_list([p.lstrip("- ") for p in pos]),
        )
        path = SCENARIOS / f"{pid}-role-play.yml"
        path.write_text(content, encoding="utf-8")
        print("Wrote", path.name)


if __name__ == "__main__":
    main()
