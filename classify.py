"""Classement par mots-clés : pays / régions et thèmes.

Syntaxe des mots-clés :
  - insensible à la casse et aux accents ;
  - "mot*"  = préfixe (mot, mots, motif...) ;
  - "=MOT"  = sensible à la casse (pour les sigles : US, UE, UN...) ;
  - thèmes seulement : "~mot" = mot faible, "!expr" = leurre (voir plus bas).
Les mots-clés les plus longs sont testés en premier : "Corée du Nord" l'emporte sur "Corée".
Un leurre (pays "_" ou "!expr") consomme le texte sans rien compter : "France 24" ne vaut pas "France".
"""
import re
import unicodedata

REGIONS = ["Europe", "Moyen-Orient", "Afrique", "Asie-Pacifique", "Amériques", "Monde"]

# Pays : (région, mots-clés séparés par des virgules)
COUNTRIES = {
    # ---------------- Europe ----------------
    "France": ("Europe", "france, francais, francaise, francais, francaises, french, elysee, quai d'orsay, macron, jordan bardella, bardella"),
    "Allemagne": ("Europe", "allemagne, allemand, allemande, allemands, allemandes, germany, german, germans, berlin, bundeswehr"),
    "Royaume-Uni": ("Europe", "royaume-uni, britannique*, grande-bretagne, british, britain, =UK, londres, london, downing street"),
    "Italie": ("Europe", "italie, italien*, italy, italian*, rome"),
    "Espagne": ("Europe", "espagne, espagnol*, spain, spanish, madrid"),
    "Portugal": ("Europe", "portugal, portugais*, portuguese, lisbonne, lisbon"),
    "Belgique": ("Europe", "belgique, belge*, belgium, belgian*"),
    "Pays-Bas": ("Europe", "pays-bas, neerlandais*, netherlands, dutch, la haye, the hague, amsterdam"),
    "Suisse": ("Europe", "suisse*, switzerland, swiss, geneve, geneva, berne"),
    # "vienne" seul attraperait le subjonctif ("qu'il vienne") : on exige "à/de Vienne"
    "Autriche": ("Europe", "autriche, autrichien*, austria, austrian*, a vienne, de vienne, vienna"),
    "Pologne": ("Europe", "pologne, polonais*, poland, polish, varsovie, warsaw"),
    "Tchéquie": ("Europe", "tchequie, republique tcheque, tcheque*, czech*, prague"),
    "Slovaquie": ("Europe", "slovaquie, slovaque*, slovakia, slovak"),
    "Hongrie": ("Europe", "hongrie, hongrois*, hungary, hungarian*, budapest, orban"),
    "Roumanie": ("Europe", "roumanie, roumain*, romania, romanian*, bucarest, bucharest"),
    "Bulgarie": ("Europe", "bulgarie, bulgare*, bulgaria, bulgarian*, sofia"),
    "Grèce": ("Europe", "grece, grec, grecs, grecque*, greece, greek*, athenes, athens"),
    "Serbie": ("Europe", "serbie, serbe*, serbia, serbian*, belgrade"),
    "Kosovo": ("Europe", "kosovo, kosovar*, pristina"),
    "Bosnie-Herzégovine": ("Europe", "bosnie, bosnia*, sarajevo"),
    "Croatie": ("Europe", "croatie, croate*, croatia*, zagreb"),
    "Slovénie": ("Europe", "slovenie, slovene*, slovenia*"),
    "Albanie": ("Europe", "albanie, albanais*, albania*, tirana"),
    "Macédoine du Nord": ("Europe", "macedoine du nord, north macedonia*, skopje"),
    "Monténégro": ("Europe", "montenegro*"),
    "Moldavie": ("Europe", "moldavie, moldave*, moldova*, chisinau, transnistrie, transnistria"),
    "Ukraine": ("Europe", "ukraine, ukrainien*, ukrainian*, kiev, kyiv, kharkiv, odessa, zaporijia, zaporizhzhia, donbass, donbas, donetsk, louhansk, luhansk, kherson, crimee, crimea, zelensky*, zelenskyy"),
    "Biélorussie": ("Europe", "bielorussie, bielorusse*, belarus*, minsk, loukachenko, lukashenko"),
    "Russie": ("Europe", "russie, russe, russes, russian*, russia, moscou, moscow, kremlin, poutine, putin, lavrov, kaliningrad"),
    "Lituanie": ("Europe", "lituanie, lituanien*, lithuania*, vilnius"),
    "Lettonie": ("Europe", "lettonie, letton*, latvia*, riga"),
    "Estonie": ("Europe", "estonie, estonien*, estonia*, tallinn"),
    "Finlande": ("Europe", "finlande, finlandais*, finland, finnish, helsinki"),
    "Suède": ("Europe", "suede, suedois*, sweden, swedish, stockholm"),
    "Norvège": ("Europe", "norvege, norvegien*, norway, norwegian*, oslo"),
    "Danemark": ("Europe", "danemark, danois*, denmark, danish, copenhague, copenhagen"),
    "Groenland": ("Europe", "groenland*, greenland*, nuuk"),
    "Islande": ("Europe", "islande, islandais*, iceland*, reykjavik"),
    "Irlande": ("Europe", "irlande, irlandais*, ireland, irish, dublin"),
    "Turquie": ("Europe", "turquie, turc, turcs, turque*, turkey, turkish, turkiye, ankara, istanbul, erdogan"),
    "Géorgie": ("Europe", "georgie, georgien*, tbilissi, tbilisi"),
    "Arménie": ("Europe", "armenie, armenien*, armenia*, erevan, yerevan"),
    "Azerbaïdjan": ("Europe", "azerbaidjan*, azerbaijan*, azeri*, bakou, baku, haut-karabakh, karabakh"),
    "Chypre": ("Europe", "chypre, chypriote*, cyprus, cypriot*"),
    "Vatican": ("Europe", "vatican, saint-siege, holy see, pape, pope, souverain pontife, pontiff"),
    "Union européenne": ("Europe", "union europeenne, european union, =UE, =EU, commission europeenne, european commission, parlement europeen, european parliament, bruxelles, brussels"),
    # ---------------- Moyen-Orient ----------------
    "Israël": ("Moyen-Orient", "israel*, tel-aviv, tel aviv, jerusalem, tsahal, =IDF, netanyahu, netanyahou"),
    "Palestine": ("Moyen-Orient", "palestin*, gaza*, cisjordanie, west bank, hamas, ramallah"),
    "Liban": ("Moyen-Orient", "liban, libanais*, lebanon, lebanese, beyrouth, beirut, hezbollah"),
    "Syrie": ("Moyen-Orient", "syrie, syrien*, syria, syrian*, damas, damascus, alep, aleppo"),
    "Jordanie": ("Moyen-Orient", "jordanie, jordanien*, jordan, jordanian*, amman"),
    "Irak": ("Moyen-Orient", "irak, iraq, irakien*, iraqi*, bagdad, baghdad, kurdistan irakien, erbil"),
    "Iran": ("Moyen-Orient", "iran, iranien*, iranian*, teheran, tehran, khamenei, gardiens de la revolution, revolutionary guard*"),
    "Arabie saoudite": ("Moyen-Orient", "arabie saoudite, saoudien*, saudi*, riyad, riyadh"),
    "Yémen": ("Moyen-Orient", "yemen*, houthi*, sanaa, aden"),
    "Oman": ("Moyen-Orient", "oman, omanais*, omani*, mascate, muscat"),
    "Émirats arabes unis": ("Moyen-Orient", "emirats, emirati*, =UAE, abou dhabi, abu dhabi, dubai"),
    "Qatar": ("Moyen-Orient", "qatar*, doha"),
    "Bahreïn": ("Moyen-Orient", "bahrein*, bahrain*"),
    "Koweït": ("Moyen-Orient", "koweit*, kuwait*"),
    # ---------------- Afrique ----------------
    "Égypte": ("Afrique", "egypte, egyptien*, egypt, egyptian*, le caire, cairo, sissi, sisi"),
    "Libye": ("Afrique", "libye, libyen*, libya*, tripoli, benghazi"),
    "Tunisie": ("Afrique", "tunisie, tunisien*, tunisia*, tunis"),
    "Algérie": ("Afrique", "algerie, algerien*, algeria*, alger, algiers"),
    "Maroc": ("Afrique", "maroc, marocain*, morocco, moroccan*, rabat, sahara occidental, western sahara"),
    "Mauritanie": ("Afrique", "mauritanie, mauritanien*, mauritania*, nouakchott"),
    "Sénégal": ("Afrique", "senegal*, dakar"),
    "Mali": ("Afrique", "mali, malien*, malian*, bamako"),
    "Burkina Faso": ("Afrique", "burkina*, ouagadougou"),
    "Niger": ("Afrique", "niger, nigerien, nigerienne, nigeriens, nigeriennes, niamey"),
    "Tchad": ("Afrique", "tchad*, chad, chadian*, ndjamena, n'djamena"),
    "Soudan du Sud": ("Afrique", "soudan du sud, sud-soudan*, south sudan*, juba"),
    "Soudan": ("Afrique", "soudan, soudanais*, sudan, sudanese, khartoum, darfour, darfur, fsr, =RSF"),
    "Éthiopie": ("Afrique", "ethiopie, ethiopien*, ethiopia*, addis-abeba, addis ababa, tigray"),
    "Érythrée": ("Afrique", "erythree, erythreen*, eritrea*, asmara"),
    "Somalie": ("Afrique", "somalie, somalien*, somalia*, mogadiscio, mogadishu, shebab, al-shabab, somaliland"),
    "Djibouti": ("Afrique", "djibouti*"),
    "Kenya": ("Afrique", "kenya*, nairobi"),
    "Ouganda": ("Afrique", "ouganda*, uganda*, kampala"),
    "Tanzanie": ("Afrique", "tanzanie, tanzanien*, tanzania*, dodoma"),
    "Rwanda": ("Afrique", "rwanda*, kigali"),
    "Burundi": ("Afrique", "burundi*, gitega, bujumbura"),
    "RD Congo": ("Afrique", "republique democratique du congo, democratic republic of congo, democratic republic of the congo, =RDC, =DRC, rd congo, congo-kinshasa, kinshasa, goma, m23, congo, congolais*, congolese"),
    "Congo-Brazzaville": ("Afrique", "congo-brazzaville, republique du congo, brazzaville"),
    "Gabon": ("Afrique", "gabon*, libreville"),
    "Cameroun": ("Afrique", "cameroun*, cameroon*, yaounde"),
    "Centrafrique": ("Afrique", "centrafrique, centrafricain*, central african republic, bangui"),
    "Nigeria": ("Afrique", "nigeria, nigerian, nigerians, nigerian*, abuja, lagos, boko haram"),
    "Ghana": ("Afrique", "ghana*, accra"),
    "Côte d'Ivoire": ("Afrique", "cote d'ivoire, ivoirien*, ivory coast, ivorian*, abidjan"),
    "Guinée-Bissau": ("Afrique", "guinee-bissau, guinea-bissau, bissau"),
    "Guinée équatoriale": ("Afrique", "guinee equatoriale, equatorial guinea, malabo"),
    "Guinée": ("Afrique", "guinee, guineen*, guinea, guinean*, conakry"),
    "Sierra Leone": ("Afrique", "sierra leone*, freetown"),
    "Liberia": ("Afrique", "liberia*, monrovia"),
    "Togo": ("Afrique", "togo*, lome"),
    "Bénin": ("Afrique", "benin*, cotonou, porto-novo"),
    "Gambie": ("Afrique", "gambie, gambia*, banjul"),
    "Angola": ("Afrique", "angola*, luanda"),
    "Mozambique": ("Afrique", "mozambique, mozambicain*, mozambican*, maputo, cabo delgado"),
    "Zambie": ("Afrique", "zambie, zambia*, lusaka"),
    "Zimbabwe": ("Afrique", "zimbabwe*, harare"),
    "Malawi": ("Afrique", "malawi*, lilongwe"),
    "Namibie": ("Afrique", "namibie, namibia*, windhoek"),
    "Botswana": ("Afrique", "botswana*, gaborone"),
    "Afrique du Sud": ("Afrique", "afrique du sud, sud-africain*, south africa*, pretoria, johannesburg, le cap, cape town"),
    "Madagascar": ("Afrique", "madagascar, malgache*, malagasy, antananarivo"),
    # ---------------- Asie-Pacifique ----------------
    "Chine": ("Asie-Pacifique", "chine, chinois*, china, chinese, pekin, beijing, xi jinping, hong kong, shanghai, xinjiang, tibet*, ouighour*, uyghur*"),
    "Taïwan": ("Asie-Pacifique", "taiwan*, taipei"),
    "Japon": ("Asie-Pacifique", "japon, japonais*, japan, japanese, tokyo"),
    "Corée du Nord": ("Asie-Pacifique", "coree du nord, nord-coree*, nord-coreen*, north korea*, pyongyang, kim jong"),
    "Corée du Sud": ("Asie-Pacifique", "coree du sud, sud-coree*, sud-coreen*, south korea*, seoul"),
    "Mongolie": ("Asie-Pacifique", "mongolie, mongol*"),
    "Inde": ("Asie-Pacifique", "inde, indien, indienne, indiens, indiennes, india, indian, indians, new delhi, delhi, modi, cachemire, kashmir*"),
    "Pakistan": ("Asie-Pacifique", "pakistan*, islamabad, karachi, lahore"),
    "Afghanistan": ("Asie-Pacifique", "afghan*, kaboul, kabul, taliban*, talibans"),
    "Bangladesh": ("Asie-Pacifique", "bangladesh*, dacca, dhaka"),
    "Sri Lanka": ("Asie-Pacifique", "sri lanka*, colombo"),
    "Népal": ("Asie-Pacifique", "nepal*, katmandou, kathmandu"),
    "Birmanie": ("Asie-Pacifique", "birmanie, birman*, myanmar, burma*, naypyidaw, rangoun, yangon, junte birmane"),
    "Thaïlande": ("Asie-Pacifique", "thailande, thailandais*, thailand, thai, bangkok"),
    "Cambodge": ("Asie-Pacifique", "cambodge, cambodgien*, cambodia*, phnom penh"),
    "Laos": ("Asie-Pacifique", "laos, laotien*, vientiane"),
    "Vietnam": ("Asie-Pacifique", "vietnam*, viet nam, hanoi"),
    "Malaisie": ("Asie-Pacifique", "malaisie, malaisien*, malaysia*, kuala lumpur"),
    "Singapour": ("Asie-Pacifique", "singapour, singapore*"),
    "Indonésie": ("Asie-Pacifique", "indonesie, indonesien*, indonesia*, jakarta"),
    "Philippines": ("Asie-Pacifique", "philippines, philippin*, filipino*, manille, manila"),
    "Australie": ("Asie-Pacifique", "australie, australien*, australia*, canberra, sydney"),
    "Nouvelle-Zélande": ("Asie-Pacifique", "nouvelle-zelande, new zealand*, wellington"),
    "Papouasie-Nouvelle-Guinée": ("Asie-Pacifique", "papouasie-nouvelle-guinee, papua new guinea"),
    "Kazakhstan": ("Asie-Pacifique", "kazakhstan*, kazakh*, astana"),
    "Ouzbékistan": ("Asie-Pacifique", "ouzbekistan, uzbekistan, ouzbek*, uzbek*, tachkent, tashkent"),
    "Kirghizistan": ("Asie-Pacifique", "kirghizistan, kyrgyzstan, bichkek, bishkek"),
    "Tadjikistan": ("Asie-Pacifique", "tadjikistan, tajikistan, douchanbe, dushanbe"),
    "Turkménistan": ("Asie-Pacifique", "turkmenistan, achgabat, ashgabat"),
    # ---------------- Amériques ----------------
    "États-Unis": ("Amériques", "etats-unis, etats unis, united states, =US, =USA, =U.S., americain, americaine, americains, americaines, american, americans, washington, maison blanche, white house, pentagone, pentagon, trump, rubio, hegseth, congres americain, us congress, new mexico, nouveau-mexique"),
    "Canada": ("Amériques", "canada, canadien*, canadian*, ottawa"),
    "Mexique": ("Amériques", "mexique, mexicain*, mexico, mexican*"),
    "Cuba": ("Amériques", "cuba, cubain*, cuban*, la havane, havana"),
    "Haïti": ("Amériques", "haiti*, port-au-prince"),
    "Venezuela": ("Amériques", "venezuela*, caracas, maduro"),
    "Colombie": ("Amériques", "colombie, colombien*, colombia*, bogota"),
    "Équateur": ("Amériques", "equateur, equatorien*, ecuador*, quito"),
    "Pérou": ("Amériques", "perou, peruvien*, peru, peruvian*, lima"),
    "Bolivie": ("Amériques", "bolivie, bolivien*, bolivia*, la paz"),
    "Brésil": ("Amériques", "bresil, bresilien*, brazil*, brasilia, lula"),
    "Argentine": ("Amériques", "argentine*, argentin, argentins, argentina, buenos aires, milei"),
    "Chili": ("Amériques", "chili, chilien*, chile, chilean*, santiago du chili"),
    "Paraguay": ("Amériques", "paraguay*, asuncion"),
    "Uruguay": ("Amériques", "uruguay*, montevideo"),
    "Panama": ("Amériques", "panama*"),
    "Nicaragua": ("Amériques", "nicaragua*, managua"),
    "Honduras": ("Amériques", "honduras, hondurien*, honduran*"),
    "Guatemala": ("Amériques", "guatemala*"),
    "Salvador": ("Amériques", "el salvador, salvador, salvadorien*, salvadoran*, bukele"),
    "République dominicaine": ("Amériques", "republique dominicaine, dominican republic"),
    # Leurres : expressions qui contiennent un mot-clé de pays sans désigner ce pays
    # ("latino-américain" n'est pas les États-Unis, "France 24" n'est pas la France...).
    "_": ("Monde", "latin america*, amerique latine, latino-americain*, sud-americain*, south america*, amerique du sud, central america*, amerique centrale, "
          "france 24, radio france, france inter, france culture, france info, franceinfo, france televisions, agence france-presse, france-presse, "
          "michael jordan, air jordan, guinea pig*, cochon d'inde, cochons d'inde, thanksgiving turkey, roast turkey, turkey dinner, "
          "ocean indien, indian ocean"),
    # ---------------- Monde (organisations) ----------------
    "ONU": ("Monde", "onu, nations unies, united nations, =UN, conseil de securite, security council, guterres, unesco, unicef, =OMS, =WHO, casques bleus, peacekeep*"),
    "OTAN": ("Monde", "otan, nato, alliance atlantique, rutte"),
}

# Mots désignant une région sans pays précis
REGION_WORDS = {
    "Europe": "europe, europeen, europeenne, europeens, europeennes, european*, balkans, pays baltes, baltic*, baltique",
    "Moyen-Orient": "moyen-orient, proche-orient, middle east*, mideast, golfe persique, persian gulf, mer rouge, red sea",
    "Afrique": "afrique, africain*, africa*, sahel*, maghreb, corne de l'afrique, horn of africa",
    "Asie-Pacifique": "asie, asiatique*, asia*, indo-pacifique, indo-pacific, ocean pacifique, pacific, mer de chine, south china sea, asie centrale, central asia",
    "Amériques": "amerique latine, latin america*, amerique du sud, south america*, caraibes, caribbean, amerique centrale, central america*",
    "Monde": "=G7, =G20, =BRICS, brics",
}

# ---------------------------------------------------------------- thèmes
# Syntaxe en plus de celle des pays :
#   "~mot" = mot faible (poids 1 au lieu de 2) : ne suffit pas seul dans le chapô ;
#   "!expr" = leurre : expression qui neutralise un mot-clé ("trade war" n'est pas une guerre).
# Un thème est retenu si son score atteint THEME_MIN ; un mot du titre compte TITLE_WEIGHT fois.
THEME_MIN = 2
TITLE_WEIGHT = 1.5

THEMES = ["Diplomatie", "Défense", "Conflits", "Nucléaire", "Économie", "Énergie",
          "Politique", "Migrations", "Humanitaire", "Cyber & tech"]

THEME_WORDS = {
    "Diplomatie": {
        "fr": "diplomat*, ~visite, ~delegation*, ambassad*, ~sommet, ~sommets, negociation*, negocier, negocie, pourparlers, ~accord, ~accords, traite de paix, traite international, traites internationaux, "
              "accord de paix, plan de paix, processus de paix, chef de la diplomatie, affaires etrangeres, secretaire d'etat, mediation*, mediateur*, emissaire*, envoye special, "
              "consul, consuls, consulat*, visite officielle, visite d'etat, bilateral*, multilateral*, relations internationales, geopoliti*, ~alliance*, onu, nations unies, "
              "conseil de securite, ~union europeenne, =UE, =G7, =G20, brics, otan, ~entretien telephonique, ~rencontre avec, partenariat strategique, reconnaissance de l'etat, "
              "!accord commercial, !accord de libre-echange",
        "en": "diplomat*, diplomacy, foreign affairs, ~visit*, ~delegation*, embass*, ambassador*, ~summit*, negotiat*, ~talks, peace talks, peace deal, peace plan, peace process, ~agreement*, ~accord, ~accords, treaty, treaties, "
              "foreign minister*, foreign ministry, foreign policy, secretary of state, state department, mediat*, envoy*, consul, consulate*, state visit, bilateral*, multilateral*, "
              "geopoliti*, ~alliance*, united nations, =UN, security council, ~european union, =EU, =G7, =G20, brics, nato, ~phone call, strategic partnership, recognition of, "
              "!trade agreement*, !trade deal*, !honda accord, !of its own accord, !plea agreement, !plea deal",
    },
    "Défense": {
        "fr": "armee, armees, militaire*, ~defense, ministre des armees, ministere des armees, otan, missile*, drone*, fregate*, sous-marin*, porte-avions, avion de combat, avions de combat, "
              "avions de chasse, rafale, f-35, f-16, munition*, armement*, ~arme, ~armes, arme nucleaire, dissuasion, pentagone, etat-major, marine nationale, armee de l'air, forces speciales, "
              "soldat*, ~troupes, exercice militaire, exercices militaires, navire de guerre, navires de guerre, industrie de defense, budget de la defense, conscription, service militaire, "
              "~mobilisation, hypersonique*, ~renseignement*, espion*, espionnage, cyberdefense, dgse, =CIA, mossad, tsahal, bundeswehr, ~char, ~chars, blinde*, artillerie, obus, "
              "base militaire, base navale, legion etrangere, opex, barkhane, "
              "!avocat de la defense, !avocats de la defense, !legitime defense, !defense des droits, !defense de l'environnement, !char de carnaval, !armes a feu",
        "en": "army, armies, armed forces, military, militar*, ~defense, ~defence, pentagon, nato, missile*, drone*, frigate*, submarine*, aircraft carrier*, warship*, fighter jet*, "
              "fighter aircraft, combat aircraft, f-35, f-16, rafale, munition*, ammunition, weapon*, ~arms, nuclear deterrent, deterrence, navy, naval, air force, special forces, "
              "soldier*, troop*, military exercise*, ~drills, defense industry, defence industry, defense budget, defence budget, conscription, ~mobilization, ~mobilisation, hypersonic*, "
              "intelligence agenc*, ~spy, ~spies, espionage, cyber defense, =CIA, mossad, =IDF, bundeswehr, battle tank*, artillery, ~shells, air defense, air defence, ~procurement, "
              "~marines, hegseth, "
              "!defense attorney*, !defense lawyer*, !defence lawyer*, !self-defense, !self-defence, !legal defense, !legal defence, !arms race of, !open arms",
    },
    "Conflits": {
        "fr": "guerre*, ~frappe*, bombardement*, bombarde*, ~bombe*, ~attaque*, ~offensive*, ~combat, ~combats, combattant*, affrontement*, rebelle*, insurge*, djihad*, jihad*, "
              "terroris*, attentat*, otage*, cessez-le-feu, treve, invasion, envahi*, coup d'etat, putsch*, putschiste*, junte, milice*, genocide, massacre*, ~bataille, ~tue, ~tues, "
              "~tuee, ~tuees, ~tuer, morts civils, victimes civiles, conflit*, ~violences, annexion, occupation militaire, front ukrainien, ligne de front, insurrection, enlevement*, "
              "embuscade*, ~explosion*, frappe aerienne, frappes aeriennes, frappe de drone, frappes de drones, "
              "!guerre commerciale, !guerre des prix, !guerre des chefs, !guerre des droits de douane, !guerre culturelle, !seconde guerre mondiale, !premiere guerre mondiale, "
              "!frappe par, !frappes par, !frappee par, !frappees par, !bataille juridique, !bataille judiciaire, !bataille politique, !combat contre le cancer, !crise cardiaque, "
              "!attaque cardiaque, !bombe a retardement, !conflit d'interets, !conflits d'interets",
        "en": "war, wars, warfare, wartime, ~strike*, airstrike*, air strike*, drone strike*, ~bomb*, bombing*, ~attack*, ~offensive*, ~combat, ~fighting, ~fighters, ~clash*, rebel*, "
              "insurgen*, jihad*, terror*, hostage*, ceasefire, cease-fire, truce, invasion, invad*, coup, putsch, junta, militia*, genocide, massacre*, ~battle*, shelling, ~killed, "
              "~killing*, civilian casualties, conflict*, ~violence, annex*, ~occupation, frontline, front line, insurgency, abduct*, kidnap*, ambush*, ~explosion*, gunmen, armed group*, "
              "!trade war*, !price war*, !culture war*, !war of words, !tariff war*, !world war ii, !world war two, !second world war, !heart attack*, !panic attack*, !asthma attack*, "
              "!shark attack*, !dog attack*, !on strike, !strike action, !general strike, !workers strike, !rail strike, !hunger strike, !strike a deal, !strikes a deal, !struck a deal, "
              "!box office bomb, !photobomb*, !bath bomb*, !conflict of interest*, !legal battle*, !court battle*, !battle with cancer, !battleground state*",
    },
    "Nucléaire": {
        "fr": "nucleaire*, atomique*, uranium, plutonium, ~enrichissement, centrifugeuse*, =AIEA, aiea, dissuasion nucleaire, ogive*, essai nucleaire, non-proliferation, new start",
        "en": "nuclear, atomic, uranium, plutonium, ~enrichment, centrifuge*, =IAEA, warhead*, non-proliferation, nonproliferation, new start",
    },
    "Économie": {
        "fr": "economie*, economique*, commerce exterieur, ~commercial*, guerre commerciale, accord commercial, accord de libre-echange, libre-echange, droits de douane, douane*, "
              "surtaxe*, tarifs douaniers, sanction*, embargo*, exportation*, importation*, =FMI, banque mondiale, =OMC, organisation mondiale du commerce, inflation, =PIB, recession, "
              "~dette, ~budget, investissement*, chaine d'approvisionnement, chaines d'approvisionnement, terres rares, minerais critiques, metaux critiques, banque centrale, "
              "taux d'interet, ~bourse, ~monnaie, ~croissance, !centre commercial, !centres commerciaux",
        "en": "econom*, ~trade, trade war*, trade deal*, trade agreement*, free trade, tariff*, sanction*, embargo*, export*, imports, importing, =IMF, world bank, =WTO, inflation, "
              "=GDP, recession, ~debt, ~budget, investment*, supply chain*, rare earth*, critical minerals, central bank*, interest rate*, ~stock market*, ~currency, ~growth",
    },
    "Énergie": {
        "fr": "energie*, energetique*, petrole*, petrolier*, ~gaz, gazier*, gazoduc*, oleoduc*, ~pipeline*, =GNL, gaz naturel liquefie, opep, =OPEP, electricite, centrale nucleaire, "
              "centrales nucleaires, ~renouvelable*, eolien*, ~solaire, hydrogene, charbon, raffinerie*, baril*, carburant*, hydrocarbure*, nord stream, transition energetique, "
              "flotte fantome, !gaz lacrymogene*, !gaz lacrymogenes",
        "en": "energy, ~oil, crude, petroleum, ~gas, natural gas, =LNG, opec, =OPEC, ~pipeline*, refiner*, barrel*, electricity, power grid*, power plant*, nuclear plant*, nuclear power, "
              "~renewable*, wind farm*, ~solar, hydrogen, coal, ~fuel*, hydrocarbon*, nord stream, shadow fleet, oil tanker*, "
              "!tear gas, !palm oil, !olive oil, !gas station*, !gaslight*",
    },
    "Politique": {
        "fr": "election*, electoral*, scrutin*, presidentielle*, legislative*, referendum*, ~vote, ~votes, ~voter, candidat*, campagne electorale, premier ministre, ~gouvernement, "
              "parlement*, coalition*, ~opposition, ~manifestation*, ~manifestant*, destitution, constitution*, constitutionnel*, investiture, ~democratie, ~democratique, "
              "dissolution, motion de censure, chef de l'etat, president elu, presidente elue, ~parti, !manifestation sportive",
        "en": "election*, electoral, ~vote*, ~voter*, ballot*, ~poll, ~polls, ~polling, referendum*, candidate*, ~campaign*, prime minister, parliament*, coalition*, ~opposition, ~protest*, "
              "impeach*, constitution*, ~inaugurat*, ~democra*, president-elect, no-confidence, snap election*, ~party",
    },
    "Migrations": {
        "fr": "migrant*, migratoire*, migration*, immigration, immigre*, emigr*, demandeur d'asile, demandeurs d'asile, demande d'asile, demandes d'asile, droit d'asile, ~asile, "
              "refugie*, sans-papiers, ~expulsion*, ~frontiere*, passeur*, traversee de la manche, lampedusa, frontex, regularisation*",
        "en": "migrant*, migration, immigra*, emigra*, asylum, refugee*, deport*, ~border*, ~smuggl*, frontex, lampedusa, undocumented",
    },
    "Humanitaire": {
        "fr": "humanitaire*, famine, ~faim, malnutrition, epidemie*, ebola, cholera, mpox, =OMS, refugie*, ~deplace*, camp de refugies, =HCR, =PAM, unicef, croix-rouge, =MSF, "
              "medecins sans frontieres, seisme*, tremblement de terre, ~inondation*, cyclone*, ouragan*, ~secheresse*, catastrophe naturelle, crise humanitaire, "
              "coulee de boue, coulees de boue, glissement de terrain, glissements de terrain, pluies torrentielles, pluies diluviennes, "
              "typhon*, tornade*, tsunami*, eruption volcanique, ~avalanche*, incendie de foret, incendies de foret, feux de foret, ~canicule*, "
              "catastrophe climatique",
        "en": "humanitarian, ~aid, famine, ~hunger, malnutrition, epidemic*, ~outbreak*, ebola, cholera, mpox, refugee*, displaced, =UNHCR, =WFP, unicef, red cross, red crescent, =MSF, "
              "doctors without borders, earthquake*, ~flood*, cyclone*, hurricane*, typhoon*, ~drought*, "
              "landslide*, mudslide*, torrential rain*, tropical storm*, tornado*, tsunami*, volcanic eruption*, ~avalanche*, wildfire*, bushfire*, "
              "~heatwave*, natural disaster*, "
              "!hunger strike, !landslide victory, !landslide win, !electoral landslide, !landslide election",
    },
    "Cyber & tech": {
        "fr": "cyber*, piratage, pirate informatique, pirates informatiques, hacker*, rancongiciel*, intelligence artificielle, =IA, semi-conducteur*, puces electroniques, ~puces, "
              "~satellite*, ~spatial*, starlink, desinformation, ingerence numerique, tiktok, =5G, huawei, donnees personnelles, quantique*",
        "en": "cyber*, ~hack*, ransomware, artificial intelligence, =AI, semiconductor*, ~chip*, ~satellite*, starlink, spacex, disinformation, misinformation, tiktok, huawei, =5G, "
              "quantum, !chip in, !chipped in",
    },
}

# Hors sujet (sport, culture, people...) : signalé, masqué par défaut dans la page.
# Retenu si ce score atteint THEME_MIN et dépasse celui du meilleur thème géopolitique.
OFFTOPIC_WORDS = {
    "fr": "football*, ligue des champions, ligue 1, coupe du monde de football, mondial de football, =PSG, rugby, tennis, cyclisme, formule 1, jeux olympiques, =JO, handball, "
          "~basket*, ~match, ~buteur, ~acteur, ~actrice, comedien*, chanteur, chanteuse, cineaste, realisateur, realisatrice, ~film, ~films, cinema, festival de cannes, cesar, "
          "oscar*, hollywood, serie televisee, ~album, ~concert*, telerealite, recette*, gastronomie, horoscope, "
          # Noël / Christmas seuls ne comptent pas (« trêve de Noël », « Noël à Bethléem » relèvent de l'actualité) :
          # seulement des expressions festives
          "pere noel, repas de noel, menu de noel, cadeaux de noel, decorations de noel, sapin de noel, marche de noel, marches de noel, "
          "fetes de noel, reveillon*",
    "en": "football*, soccer, premier league, champions league, world cup, rugby, tennis, cricket*, golf, formula one, =F1, olympic*, =NBA, =NFL, ~match, ~actor, ~actress, ~singer, "
          "~film, ~films, ~movie*, cinema, hollywood, oscar*, box office, ~album, ~concert*, celebrit*, recipe*, fashion week, "
          "santa claus, christmas dinner, christmas shopping, christmas market*, christmas gift*, white christmas, "
          "christmas eve bargain*",
}


def norm(s: str) -> str:
    """Retire les accents ; garde la casse."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.replace("’", "'").replace("‘", "'").replace("‑", "-").replace("–", "-")


def _compile(mapping):
    """mapping: {label: "kw1, kw2"} -> (regex insensible, regex sensible), chaque regex avec sa table [(label, poids)].
    Les leurres ("!expr") reçoivent le label "_" ; les mots faibles ("~mot") le poids 1, les autres 2."""
    ci, cs = [], []
    for label, words in mapping.items():
        for w in words.split(","):
            w = w.strip()
            if not w:
                continue
            lab, weight = label, 2
            if w.startswith("!"):
                lab, w = "_", w[1:]
            elif w.startswith("~"):
                weight, w = 1, w[1:]
            sensitive = w.startswith("=")
            if sensitive:
                w = w[1:]
            else:
                w = norm(w).lower()
            prefix = w.endswith("*")
            w = w.rstrip("*")
            (cs if sensitive else ci).append((w, prefix, lab, weight))

    def build(entries, flags):
        if not entries:
            return None, []
        entries = sorted(entries, key=lambda e: -len(e[0]))
        parts = []
        for i, (w, prefix, _, _) in enumerate(entries):
            body = re.escape(w).replace(r"\ ", r"\s+")
            tail = r"[\w-]*" if prefix else r"(?![\w])"
            parts.append(rf"(?P<k{i}>{body}{tail})")
        # pas précédé d'une lettre ni d'un trait d'union ("latino-americain" != "americain") ;
        # testé une seule fois en tête : bien plus rapide qu'une condition par mot-clé
        rx = re.compile(r"(?<![\w-])(?:" + "|".join(parts) + ")", flags)
        return rx, [(e[2], e[3]) for e in entries]

    return build(ci, re.IGNORECASE), build(cs, 0)


def _find(compiled, text):
    """Liste des (label, poids) trouvés, leurres exclus."""
    found = []
    if not text:
        return found
    t = norm(text)
    for (rx, table), src in ((compiled[0], t.lower()), (compiled[1], t)):
        if rx is None:
            continue
        for m in rx.finditer(src):
            label, weight = table[int(m.lastgroup[1:])]
            if label != "_":
                found.append((label, weight))
    return found


def _score(compiled, title, summary):
    """Score par label : mots du titre x TITLE_WEIGHT, mots du chapô x 1."""
    scores = {}
    for text, mult in ((title, TITLE_WEIGHT), (summary, 1)):
        for label, weight in _find(compiled, text):
            scores[label] = scores.get(label, 0) + weight * mult
    return scores


_COUNTRY_RX = _compile({k: v[1] for k, v in COUNTRIES.items()})
_REGION_RX = _compile(REGION_WORDS)
# Un regex par thème : un même mot peut servir à deux thèmes (ex. "OTAN" : Diplomatie et Défense)
_THEME_RX = {lang: {t: _compile({t: THEME_WORDS[t][lang]}) for t in THEMES} for lang in ("fr", "en")}
_OFFTOPIC_RX = {lang: _compile({"off": OFFTOPIC_WORDS[lang]}) for lang in ("fr", "en")}


def detect_places(title: str, summary: str = ""):
    """Retourne (pays principaux, pays secondaires, régions).

    Un pays est principal s'il est cité dans le titre, cité au moins deux fois dans le chapô,
    ou s'il est le plus cité de l'article. Les autres sont secondaires : affichés en étiquette
    discrète, mais sans faire apparaître l'article dans leur pays ni leur région."""
    title_list = [c for c, _ in _find(_COUNTRY_RX, title)]
    summary_list = [c for c, _ in _find(_COUNTRY_RX, summary)]
    title_hits = set(title_list)
    counts = {}
    for c in summary_list:
        counts[c] = counts.get(c, 0) + 1
    first = {}                                   # ordre d'apparition : départage les égalités
    for c in title_list + summary_list:
        first.setdefault(c, len(first))
    score = {c: counts.get(c, 0) + (3 if c in title_hits else 0) for c in first}
    ranked = sorted(score, key=lambda c: (-score[c], first[c]))
    main = [c for c in ranked if c in title_hits or counts.get(c, 0) >= 2]
    if not main and ranked:
        main = [ranked[0]]
    minor = [c for c in ranked if c not in main]
    regions = []
    for c in main:
        r = COUNTRIES[c][0]
        if r not in regions:
            regions.append(r)
    for r, _ in _find(_REGION_RX, f"{title} . {summary}"):
        if r not in regions:
            regions.append(r)
    return main, minor, regions


def detect_themes(title: str, summary: str, lang: str):
    """Retourne (thèmes retenus, dans l'ordre de THEMES ; meilleur score géopolitique)."""
    rx = _THEME_RX.get(lang, _THEME_RX["en"])
    scores = {t: _score(rx[t], title, summary).get(t, 0) for t in THEMES}
    themes = [t for t in THEMES if scores[t] >= THEME_MIN]
    return themes, max(scores.values(), default=0)


def is_offtopic(title: str, summary: str, lang: str, geo_score: float):
    off = _score(_OFFTOPIC_RX.get(lang, _OFFTOPIC_RX["en"]), title, summary).get("off", 0)
    return off >= THEME_MIN and off > geo_score
