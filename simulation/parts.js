/* Czech names and explanations of the parts, with live values, and what usually goes wrong there on this type of car.
   PARTS: [pattern, name, what it does, live value (car, match) or null, origin of the live value]. General knowledge
   about the VAZ-21122 with the 2111 engine only, nothing about one particular car. */
'use strict';
{
  const n = (x, d = 0) => (+x || 0).toLocaleString('cs-CZ', { minimumFractionDigits: d, maximumFractionDigits: d });
  const cy = (c, m) => c.cyl[+m[1] - 1], bar = p => n(p / 1e5, 1) + ' bar', C = k => n(k - 273) + ' °C';
  const phase = q => q.deg < 180 ? 'rozpíná (pracuje)' : q.deg < 360 ? 'vytlačuje spaliny' : q.deg < 540 ? 'nasává' : 'stlačuje';
  const calc = 'Hodnota z výpočtu.', est = 'Hodnota z výpočtu, některé vstupy jsou odhad.', gearN = g => g < 0 ? 'zpátečka' : g ? g + '. stupeň' : 'neutrál';
  window.fmt = n; window.phase = phase;
  window.PARTS = [
    [/^Piston_(\d)/, 'Píst $1', 'Tlak hořícího plynu ho tlačí dolů, ojnice z toho dělá otáčení kliky. Ve dně má prohlubně pro ventily.', (c, m) => `Tlak nad pístem ${bar(cy(c, m).p)}, válec ${phase(cy(c, m))}`, calc],
    [/^Ring_set_piston_(\d)/, 'Pístní kroužky válce $1', 'Těsní píst ve válci a stírají olej ze stěn.', (c, m) => `Těsní proti tlaku ${bar(cy(c, m).p)}`, calc],
    [/^Piston_pin_(\d)/, 'Pístní čep $1', 'Kloub mezi pístem a ojnicí.', null, ''],
    [/^Connecting_rod_(\d)/, 'Ojnice $1', 'Spojuje píst s klikou.', (c, m) => `Moment tohoto válce na klice ${n(cy(c, m).M || 0)} Nm`, calc],
    [/^Crankshaft/, 'Kliková hřídel', 'Mění pohyb pístů nahoru a dolů na otáčení. Za dvě otáčky zapálí každý válec jednou, v pořadí 1, 3, 4, 2. První válec je u rozvodového řemene.', c => `${n(c.rpm)} ot./min, ${n(c.tq)} Nm`, calc],
    [/^Camshaft/, 'Vačková hřídel', 'Leží přímo nad ventily. Každá vačka stlačí hrníček a ten otevře jeden ventil, vahadla tu nejsou. Točí se poloviční rychlostí než klika.', c => `${n(c.rpm / 2)} ot./min`, calc + ' Tvar vaček mezi známými body je odhad.'],
    [/^Valves_intake_(\d)/, 'Sací ventil válce $1', 'Pouští do válce vzduch s benzinem. Na každý válec je jen jeden.', (c, m) => `Otevřený o ${n(cy(c, m).li * 1000, 1)} mm, proudí ${n(cy(c, m).fi * 1000, 1)} g/s`, calc],
    [/^Valves_exhaust_(\d)/, 'Výfukový ventil válce $1', 'Pouští spaliny z válce do svodů.', (c, m) => `Otevřený o ${n(cy(c, m).le * 1000, 1)} mm, proudí ${n(cy(c, m).fe * 1000, 1)} g/s`, calc],
    [/^(Tappet|Shim)_(intake|exhaust)_\d/, 'Hrníčkové zdvihátko s podložkou', 'Přenáší tlak vačky na ventil. Tloušťkou podložky se nastavuje vůle: za studena asi 0,2 mm u sacích a 0,35 mm u výfukových ventilů. Nic hydraulického tu není.', null, ''],
    [/^Springs_valve/, 'Ventilové pružiny', 'Zavřou ventil, jakmile ho vačka pustí. Každý ventil má dvě, jednu v druhé.', null, ''],
    [/^(Valve_guide|Oil_seals_valve)/, 'Vedení ventilu a gufero', 'Vedou dřík ventilu a drží olej venku ze spalovacího prostoru.', null, ''],
    [/^Cylinder_block|^Main_bearing/, 'Blok motoru', 'Drží válce a kliku. Kolem válců proudí chladicí kapalina.', c => `Kapalina ${C(c.cool)}`, calc],
    [/^Cylinder_head|^Gasket_head/, 'Hlava válců', 'Jsou v ní kanály, osm ventilů, vačková hřídel a svíčky. Vlevo na ni navazuje termostat.', null, ''],
    [/^Spark_plug_(\d)/, 'Zapalovací svíčka válce $1', 'Jiskrou zapálí stlačenou směs. U tohoto motoru je vpředu a dostaneš se k ní snadno.', c => `Předstih ${n(c.adv, 1)}° před horní úvratí`, est],
    [/^HT_lead_(\d)/, 'Zapalovací kabel válce $1', 'Vede vysoké napětí z modulu do svíčky.', c => c.running ? `${n(c.rpm / 60, 1)} jiskry za sekundu` : 'Bez napětí', calc],
    [/^Module_ignition|^Bracket_ignition/, 'Zapalovací modul', 'Dvě cívky v jedné krabičce. Z 12 voltů udělají desítky tisíc. Jiskří po dvojicích 1 a 4, 2 a 3: jedna jiskra zapálí, druhá přijde naprázdno do výfuku.', c => `Předstih ${n(c.adv, 1)}°`, est],
    [/^Injector_(\d)/, 'Vstřikovač válce $1', 'Vstříkne benzin před zavřený sací ventil. Dávku určuje doba, po kterou je otevřený.', (c, m) => c.cut ? 'Vypnutý, motor brzdí' : `Otevřený ${n(c.inj, 1)} ms, dávka ${n(cy(c, m).target * 1e6, 1)} mg`, calc + ' Čas obsahuje i chvilku, než se jehla zvedne.'],
    [/^Fuel_pump/, 'Palivové čerpadlo', 'Elektrické čerpadlo v nádrži. Dává vždy víc benzinu, než motor spotřebuje, zbytek se vrací. Po zapnutí klíčku má asi dvě sekundy bzučet.', c => c.pump ? `Běží, tlak ${n(c.railP, 1)} bar` : 'Stojí', calc],
    [/^Fuel_tank/, 'Palivová nádrž', 'Zásoba 43 litrů benzinu, uvnitř je čerpadlo.', null, ''],
    [/^Regulator_pressure_fuel/, 'Regulátor tlaku benzinu', 'Pouští přebytek zpátky do nádrže. Hadičkou cítí podtlak v sání a drží tlak vždy o stejný kus vyšší, proto je při volnoběhu tlak nižší než při plném plynu.', c => `V liště ${n(c.railP, 2)} bar, v sání ${n(c.map)} kPa`, 'Výpočet. V dílně má být při volnoběhu 2,8 až 3,2 bar a po sejmutí hadičky o 0,2 až 0,7 víc.'],
    [/^Fuel_return_line|^Hose_fuel_return/, 'Vratka benzinu', 'Vrací do nádrže benzin, který motor nespotřeboval.', c => c.pump ? 'Teče zpět do nádrže' : 'Stojí', calc],
    [/^Fuel_(rail|line|filter)|^Hose_fuel_supply/, 'Přívod benzinu', 'Vede benzin od čerpadla přes filtr ke vstřikovačům.', c => `Tlak ${n(c.railP, 1)} bar`, calc],
    [/^Hose_vacuum_reg/, 'Podtlaková hadička regulátoru', 'Přenáší podtlak ze sání k regulátoru tlaku benzinu.', c => `Podtlak ${n(c.amb.p / 1000 - c.map)} kPa`, calc],
    [/^(Canister|Hoses_canister|Hose_purge|Bracket_canister)/, 'Nádobka na benzinové páry', 'Aktivní uhlí zachytí výpary z nádrže. Za jízdy je ventil pustí do sání a motor je spálí.', c => c.fPurge > 1e-8 ? `Ventil otevřený asi na ${n(c.purge * 100)} %` : 'Ventil zavřený', est],
    [/^Throttle_|^Bracket_throttle/, 'Škrticí klapka', 'Pouští do motoru vzduch. S pedálem ji spojuje lanko: jak šlápneš, tak se otevře. Žádný motorek ani počítač mezi tím není. Tělesem protéká teplá voda, aby nenamrzalo.', c => `Otevřená na ${n(c.thr)} %`, calc],
    [/^Cable_throttle/, 'Lanko plynu', 'Táhne od pedálu za škrticí klapku.', c => `Povytažené na ${n(c.pedal * 100)} %`, ''],
    [/^Regulator_idle/, 'Ventil volnoběhu', 'Krokový motorek posouvá kuželku v obtoku kolem zavřené klapky. Když nesešlapuješ plyn, všechen vzduch jde tudy a jednotka jím drží otáčky.', c => `${n(c.steps)} kroků z 255, ${n(c.fIdle * 3600, 1)} kg vzduchu za hodinu`, 'Výpočet. Zdravý teplý motor mívá 20 až 55 kroků.'],
    [/^Sensor_position_throttle/, 'Snímač polohy klapky', 'Řekne jednotce, jak moc je klapka otevřená a jestli je noha z plynu dole.', c => `Ukazuje ${n(c.tps)} %`, calc],
    [/^Sensor_flow_air/, 'Váha vzduchu', 'Tenký horký film, který proudící vzduch ochlazuje. Jednotka z toho ví, kolik vzduchu motor nasál, a podle toho počítá benzin. Snímač tlaku v sání tohle auto nemá.', c => `${n(c.maf * 3600, 1)} kg za hodinu`, 'Výpočet. Při teplém volnoběhu je běžné asi 6,5 až 11,5 kg/h.'],
    [/^Intake_resonator/, 'Sací potrubí', 'Společný prostor za klapkou. Čím víc je klapka zavřená, tím je v něm větší podtlak. Bere si ho odtud i posilovač brzd.', c => `Tlak ${n(c.map)} kPa (venku ${n(c.amb.p / 1000)})`, calc],
    [/^Intake_runner_(\d)/, 'Sací kanál válce $1', 'Vede vzduch z potrubí k sacímu ventilu. Sloupec vzduchu má setrvačnost a při správných otáčkách válec doplní.', c => `Tlak v potrubí ${n(c.map)} kPa`, calc],
    [/^(Air_filter|Intake_inlet)/, 'Vzduchový filtr a nasávání', 'Čistí vzduch, který motor nasaje zepředu.', c => `${n(c.airRate * 3600)} kg vzduchu za hodinu`, calc],
    [/^Bellows/, 'Gumový vlnovec sání', 'Spojuje váhu vzduchu s klapkou. Musí být těsný, protože vzduch, který přijde až za váhou, jednotka nevidí.', c => `${n(c.airRate * 3600)} kg vzduchu za hodinu`, calc],
    [/^(Hose_breather|Breather_block)/, 'Odvětrání motoru', 'Vrací olejové páry z motoru do sání, kde shoří.', null, ''],
    [/^(Exhaust_manifold|Manifold_outlet|Flange_manifold|Shield_exhaust)/, 'Výfukové svody', 'Sbírají spaliny ze čtyř válců do jedné trubky. Jsou vzadu za motorem.', c => `Spaliny ${C(c.Te)}`, calc],
    [/^Catalyst|^Flange_cat/, 'Katalyzátor', 'Dočistí spaliny, když je horký. Ukládá si při tom kyslík. U tohoto auta je pod podlahou.', c => `${C(c.Tcat)}${c.Tcat < 573 ? ', zatím studený' : ', pracuje'}`, est],
    [/^Lambda_probe_after/, 'Zadní lambda sonda', 'Kontroluje práci katalyzátoru. Za zdravým katalyzátorem má napětí stát skoro na místě.', c => `${n(c.lamR, 2)} V`, calc],
    [/^Lambda_/, 'Přední lambda sonda', 'Hlídá, jestli je ve spalinách kyslík. Jednotka podle ní stále přidává a ubírá benzin.', c => `${n(c.lamS, 2)} V, oprava benzinu ${n(c.trim * 100, 1)} %`, calc],
    [/^(Front_pipe|Middle_pipe|Resonator|Rear_silencer|Tailpipe|Hanger)/, 'Výfuk', 'Odvádí spaliny dozadu a tlumí hluk.', c => `${n(Math.max(c.fExh, 0) * 3600)} kg spalin za hodinu`, calc],
    [/^Battery_tray/, 'Držák baterie', 'Drží baterii na levé straně motorového prostoru.', null, ''],
    [/^Battery/, 'Baterie a její kabely', 'Dává proud startéru. Za jízdy ji dobíjí alternátor.', c => `${n(c.V, 1)} V, ${c.I.bat >= 0 ? 'nabíjí se' : 'vybíjí se'} ${n(Math.abs(c.I.bat || 0))} A`, est],
    [/^Alternator_belt|^Pulley_crankshaft$/, 'Řemen alternátoru', 'Od kliky pohání jen alternátor. Posilovač řízení ani klimatizaci tohle auto nemá.', c => `Klika ${n(c.rpm)} ot./min`, calc],
    [/^Alternator|^Bracket_alt/, 'Alternátor', 'Klika ho točí řemenem, vyrábí proud pro celé auto. Motoru tím ubírá trochu síly.', c => `${n(c.I.alt)} A při ${n(c.V, 1)} V`, est],
    [/^Starter/, 'Startér', 'Elektromotor, který roztočí kliku přes ozubený věnec setrvačníku.', c => c.cranking ? `Bere ${n(c.I.start)} A` : 'Odpojený', est],
    [/^Tensioner/, 'Napínací kladka', 'Drží rozvodový řemen napnutý. Tlačí na jeho hladký hřbet, proto se točí opačně.', c => `${n(c.rpm * 1.1667)} ot./min`, calc],
    [/^(Timing_belt|Pulley_cam|Pulley_crankshaft_t|Cover_timing)/, 'Rozvodový řemen', 'Drží vačkovou hřídel a kliku ve správném natočení a točí i vodní pumpou. Má 111 zubů. Vede od kliky přes pumpu a kladku nahoru na vačku. Světlé značky na něm jsou jen v této simulaci, aby bylo vidět, jak běží.', c => `Klika ${n(c.rpm)}, vačka ${n(c.rpm / 2)} ot./min`, calc],
    [/^(Water_pump|Pulley_water)/, 'Vodní pumpa', 'Točí jí rozvodový řemen. Žene chladicí kapalinu motorem, topením a chladičem.', c => `${n(c.rpm * .95)} ot./min, kapalina ${C(c.cool)}`, calc],
    [/^(Control_unit_ECU|ECU_|Connector_ECU|Bracket_ECU)/, 'Řídicí jednotka motoru', 'Počítač Bosch MP7.0 pod středem palubní desky. Čte snímače a rozhoduje o benzinu, jiskře a volnoběhu. Klapku neovládá.', c => c.key ? `Vstřik ${n(c.inj, 1)} ms, předstih ${n(c.adv, 1)}°, volnoběh ${n(c.steps)} kroků` : 'Bez napětí', calc],
    [/^Sensor_crankshaft|^Wire_crank/, 'Snímač kliky', 'Počítá zuby na řemenici kliky. Je jich 58, dva chybějí, a podle té mezery jednotka pozná polohu pístů. Bez jeho signálu motor zhasne.', c => `${n(c.rpm)} ot./min`, calc],
    [/^Sensor_camshaft/, 'Snímač fáze na vačce', 'Řekne jednotce, který ze dvou válců právě nasává. Díky tomu vstřikuje každému válci zvlášť.', c => `${n(c.rpm / 2)} ot./min`, calc],
    [/^Sensor_knock/, 'Snímač klepání', 'Poslouchá blok motoru. Když směs klepe, jednotka zpozdí jiskru.', null, 'Klepání tato simulace nepočítá.'],
    [/^(Sensor_oil|Oil_|Dipstick)/, 'Mazání motoru', 'Čerpadlo na konci kliky saje olej z vany a tlačí ho přes filtr k ložiskům.', c => `Asi ${n(c.oilP, 1)} bar, olej ${C(c.oil)}`, 'Odhad.'],
    [/^Sensor_temperature_coolant/, 'Snímač teploty pro jednotku', 'Studenému motoru podle něj jednotka přidá benzin i otáčky. Ručička na palubce má svůj vlastní snímač.', c => C(c.cool), calc],
    [/^Sensor_temperature_gauge/, 'Snímač teploty pro budík', 'Posílá teplotu jen do přístrojovky. Jednotka motoru používá jiný.', c => C(c.cool), calc],
    [/^Sensor_speed/, 'Snímač rychlosti', 'Sedí na převodovce. Rychlost z něj bere tachometr i jednotka motoru.', c => `${n(c.kmh)} km/h`, calc],
    [/^Sensor_rough/, 'Snímač hrbolaté cesty', 'Řekne jednotce, že se auto třese od silnice. Bez něj by si to spletla s vynecháváním motoru.', null, ''],
    [/^Connector_immobiliser|^Wire_immo_(09|18)/, 'Diagnostická linka přes imobilizér', 'Vodič mezi jednotkou motoru a diagnostickou zásuvkou nevede přímo. Vchází do imobilizéru vývodem 18 a vychází vývodem 9. Když je jednotka imobilizéru odpojená, čtečka chyb se nespojí, i když motor třeba běží. K diagnostice pak pomůže propojka mezi 9 a 18.', c => c.key ? 'Pod napětím, čeká na čtečku' : 'Bez napětí', 'Zapojení podle dílenských schémat APS-4.'],
    [/^(Immobiliser|APS4)/, 'Imobilizér APS-4', 'Pozná čip v klíčku. Když klíček nesedí, jednotka motoru nepustí čerpadlo ani jiskru. Zároveň přes něj prochází diagnostická linka: vývodem 18 k jednotce motoru, vývodem 9 k zásuvce.', c => c.key ? 'Klíček poznán' : 'Hlídá', 'V simulaci vždy uzná klíček.'],
    [/^Wire_immo|^Wire_K/, 'Vodič imobilizéru', 'Napájení, kontrolka, anténa kolem spínací skříňky nebo diagnostická linka.', null, ''],
    [/^OBD_/, 'Diagnostická zásuvka', 'Sem se připojí čtečka chyb. Její linka vede k jednotce motoru přes imobilizér.', c => c.key ? 'Pod napětím' : 'Bez napětí', ''],
    [/^Relay_fuel/, 'Relé palivového čerpadla', 'Spíná čerpadlo, když mu to jednotka dovolí.', c => c.pump ? 'Sepnuté' : 'Rozepnuté', calc],
    [/^Relay_fan/, 'Relé ventilátoru', 'Spíná ventilátor chladiče na pokyn jednotky.', c => c.fan ? 'Sepnuté' : 'Rozepnuté', est],
    [/^(Relay|Fuse|Ground)/, 'Pojistky, relé a kostra', 'Napájejí jednotku motoru, čerpadlo a ventilátor.', c => c.key ? 'Pod napětím' : 'Bez napětí', ''],
    [/^(Harness|Main_harness|Connector|Hose_loom)/, 'Svazek kabelů', 'Vede signály a proud mezi snímači, jednotkou a motorem.', c => c.key ? 'Pod napětím' : 'Bez napětí', ''],
    [/^Radiator/, 'Chladič', 'Předává teplo z kapaliny vzduchu.', c => `Teplo jde do chladiče na ${n(c.stat * 100)} %`, calc],
    [/^Fan/, 'Ventilátor chladiče', 'Zapíná ho jednotka motoru, když za pomalé jízdy nestačí proud vzduchu.', c => c.fan ? 'Běží' : 'Stojí', 'Zapíná při 104 °C, to je odhad.'],
    [/^(Thermostat|Temperature_housing)/, 'Termostat', 'Dokud je motor studený, nepustí kapalinu do chladiče. Začíná otevírat asi při 87 °C a celý je otevřený při 102 °C.', c => `Otevřený na ${n(c.stat * 100)} %`, calc],
    [/^Hose_throttle_heating/, 'Vyhřívání klapky', 'Teplá voda brání namrzání klapky a ventilu volnoběhu.', c => C(c.cool), calc],
    [/^(Hose_(upper|lower|heater|exp)|Hoses_expansion|Heater_hoses|Expansion_tank|Pipe_to_pump)/, 'Okruh chlazení', 'Kapalina teče motorem, topením a po zahřátí i chladičem.', c => C(c.cool), calc],
    // brakes, steering, suspension, heater, starter, wipers: values from systems.js
    [/^(Booster_|Spring_booster|Boots_booster|Boot_booster|Rod_booster)/, 'Vnitřek posilovače brzd', 'Před membránou je podtlak ze sání. Po sešlápnutí pustí ventil za membránu vzduch a ten tlačí na písty spolu s nohou.', c => `Noha tlačí ${n(c.footF)} N, posilovač přidává ${n(c.assist)} N`, est],
    [/^Piston_master|^Spring_master/, 'Písty hlavního brzdového válce', 'Dva písty za sebou, každý pro jeden okruh. Když jeden okruh přijde o kapalinu, druhý brzdí dál.', c => `Posunuly se o ${n(c.stroke * 1000, 1)} mm, tlak ${bar(c.pMC)}`, est],
    [/^Brake_master/, 'Hlavní brzdový válec', 'Mění tlak nohy na tlak kapaliny ve dvou oddělených okruzích.', c => `Tlak ${bar(c.pMC)}`, est],
    [/^Brake_piping_(FL|FR|rear)|^Brake_hose_(FL|FR|RL|RR)/, 'Brzdová trubka nebo hadice', 'Vede kapalinu ke kolu. Okruhy jsou do kříže: levé přední s pravým zadním a pravé přední s levým zadním.', (c, m) => { const k = m[1] || m[2], i = ['FL', 'FR', 'RL', 'RR'].indexOf(k); return i < 0 ? `Dozadu jde ${bar(c.wh[2].p)}` : `Tlak ${bar(c.wh[i].p)}`; }, est],
    [/^(Regulator_pressure_rear|Piston_regulator|Valve_regulator|Spring_valve_regulator|Spring_lever_regulator|Rod_lever_regulator|Shackle_regulator|Fork_lever_regulator)/, 'Regulátor tlaku zadních brzd', 'Podle toho, jak nízko je zadek auta, pustí dozadu víc nebo míň tlaku. Prázdný zadek by se jinak zablokoval.', c => `Ubírá od ${bar(c.regOpen)}, dozadu jde ${bar(c.wh[2].p)}`, est],
    [/^(?:Brake_disc|Brake_pad_inner|Brake_pad_outer|Caliper|Cylinder_caliper|Piston_caliper|Seal_piston_caliper|Boot_piston_caliper)_(FL|FR)$/, 'Přední kotoučová brzda', 'Píst přitlačí vnitřní destičku, třmen se posune a přitáhne i vnější. Těsnění pístu ho po uvolnění o kousek vrátí.', (c, m) => { const q = c.wh[m[1] === 'FL' ? 0 : 1]; return `Tlak ${bar(q.p)}, kotouč ${C(q.T)}`; }, est],
    [/^(?:Brake_drum|Brake_shoe_front|Brake_shoe_rear|Brake_wheel_cylinder|Piston_wheel_cylinder_front|Piston_wheel_cylinder_rear|Spring_wheel_cylinder|Spreader_plate)_(RL|RR)$/, 'Zadní bubnová brzda', 'Váleček roztáhne dvě čelisti uvnitř bubnu.', (c, m) => { const q = c.wh[m[1] === 'RL' ? 2 : 3]; return `Tlak ${bar(q.p)}, buben ${C(q.T)}`; }, est],
    [/^Ring_adjuster/, 'Kroužek samočinného seřízení', 'Pružný kroužek drží píst jen s malou vůlí. Jak se čelist opotřebuje, píst si kroužek posune, a pedál tak zůstane vysoko.', null, 'Opotřebení se v simulaci nepočítá.'],
    [/^(Lever_handbrake|Cable_handbrake|Cable_end_handbrake|Equaliser_handbrake|Link_handbrake|Lugs_handbrake)/, 'Ruční brzda', 'Páka táhne rozdělovač a ten dvě lanka k zadním bubnům.', c => c.hand ? `Zatažená, drží silou ${n((c.wh[2].B + c.wh[3].B) / CarSim.G.wheel)} N` : 'Povolená', est],
    [/^(Steering_wheel|Shaft_steering|Yoke_steering|Cross_steering|Intermediate_shaft|Universal_joint)/, 'Volant a hřídel řízení', 'Hřídel s kloubem vede otáčení volantu k pastorku. Řízení nemá posilovač.', c => `Otočený o ${n(c.sw * 57.3)}°, ruce drží ${n(c.swT)} N`, est],
    [/^(Rack_|Pinion_|Carrier_rods|Boot_seal_rack|Boot_rack|Clamp_boot_rack|Bush_rack|Stop_rack)/, 'Hřeben řízení', 'Pastorek na konci hřídele posouvá ozubenou tyč do stran a ta táhne spojovací tyče.', c => `Posunutý o ${n(Math.abs(c.rack) * 1000)} mm`, est],
    [/^(Tie_rod|Rod_end|Ball_joint_rod|Steering_arm|Steering_knuckle)_(FL|FR)/, 'Natáčení předního kola', 'Spojovací tyč tlačí nebo táhne rameno na kole. Vnitřní kolo v zatáčce se natočí víc.', (c, m) => `Kolo natočené o ${n(Math.abs(c.dl[m[2] === 'FL' ? 0 : 1]) * 57.3, 1)}°`, est],
    [/^(?:Spring|Damper|Piston_rod|Boot_strut|Bump_stop|Boot_damper)_?(?:front|rear)?_(FL|FR|L|R)$/, 'Pružina a tlumič', 'Pružina nese auto, tlumič brzdí její kmitání.', (c, m) => { const i = ['FL', 'FR', 'L', 'R'].indexOf(m[1]), q = c.wh[i]; return `Stlačení proti klidu ${n(q.u * 1000)} mm, kolo tlačí na silnici ${n(q.N)} N`; }, est],
    [/^Anti_roll_bar$|^Link_rod_anti/, 'Stabilizátor', 'Zkroucená tyč brání náklonu v zatáčce. Když se stlačí jen jedna strana, pomůže jí druhá.', c => `Náklon ${n(Math.abs(c.rol) * 57.3, 1)}°`, est],
    [/^(Heater_core|Heater_housing|Heater_unit|Pipes_heater|Flap_heater|Motor_blower|Rotor_blower|Micromotor_heater|Filter_cabin)/, 'Topení', 'Větrák fouká vzduch přes malý chladič s horkou kapalinou. Klapka určí, kolik vzduchu jím projde.', c => c.blower ? `Fouká ${C(c.Tout)}, bere motoru ${n(c.Qheat / 1000, 1)} kW` : 'Větrák stojí', est],
    [/^(Valve_oil_pressure|Spring_oil_pressure|Housing_valve_oil)/, 'Přetlakový ventil oleje', 'Při velkém tlaku pustí přebytek oleje zpátky, aby netlačil na těsnění.', c => c.oilBy > 0 ? `Pouští zpátky ${n(c.oilBy * 100)} % oleje` : `Zavřený, tlak ${n(c.oilP, 1)} bar`, est],
    [/^(Oil_filter_bypass|Spring_oil_filter)/, 'Obtokový ventil filtru', 'Když je olej studený a hustý nebo filtr ucpaný, pustí olej kolem vložky. Radši neprofiltrovaný olej než žádný.', c => c.oilDp > 1 ? 'Otevřený, olej jde kolem filtru' : 'Zavřený', est],
    [/^(Rotor_alternator|Pulley_alternator|Regulator_brushes)/, 'Vnitřek alternátoru', 'Řemen točí magnetem uvnitř cívek a ty dávají proud. Regulátor hlídá napětí.', c => `${n(c.rpm * 1.93)} ot./min, ${n(c.I.alt || 0)} A`, calc],
    [/^(Plunger_starter|Fork_starter|Drive_starter|Contact_starter|Armature_starter|Shaft_starter|Planet_starter|Spring_plunger_starter)/, 'Vnitřek startéru', 'Elektromagnet vidličkou vysune pastorek do věnce setrvačníku a teprve pak sepne proud do motorku.', c => c.cranking ? `Točí, bere ${n(c.I.start || 0)} A` : 'Stojí, pastorek je zasunutý', calc],
    [/^(Rotor_fuel_pump)/, 'Motorek čerpadla paliva', 'Točí se v benzinu, který ho zároveň chladí.', c => c.pump ? 'Běží' : 'Stojí', calc],
    [/^Float_fuel/, 'Plovák palivoměru', 'Leží na hladině a jeho páčka mění odpor, podle kterého jde ručička.', null, 'Hladina se v simulaci nemění.'],
    [/^(Wiper_front|Wiper_linkage|Spindle_wiper|Rod_wiper|Crank_wiper|Wheel_wiper|Armature_wiper)/, 'Stěrače', 'Motorek točí klikou, táhla z toho dělají kývání ramínek.', c => c.wipA ? 'Stírají' : 'Stojí', est],
    [/^(Horn|Diaphragm_horn)/, 'Klakson', 'Elektromagnet rozkmitá membránu.', null, 'V této simulaci nemá vlastní výpočet.'],
    [/^Headlamp_[LR]|^Light_|^Indicator|^Side_repeater/, 'Světla', 'Žárovky berou proud, který musí vyrobit alternátor.', c => `Světla a blinkry teď berou ${n(c.sysA, 1)} A i s větrákem a stěrači`, est],
    [/^Pedal_acc/, 'Plynový pedál', 'Táhne lankem přímo za škrticí klapku.', c => `Sešlápnutý na ${n(c.pedal * 100)} %`, ''],
    [/^(Pedal_brake|Pushrod)/, 'Brzdový pedál', 'Přes posilovač tlačí kapalinu k brzdám všech kol.', c => `Sešlápnutý na ${n(c.brake * 100)} %`, ''],
    [/^(Pedal_clutch|Cable_clutch|Release_)/, 'Ovládání spojky', 'Pedál táhne lanko, vidlička zatlačí na ložisko a to oddělí motor od převodovky. Tady spojku sešlapuje automat za tebe.', c => c.grip > .98 ? 'Spojeno' : c.grip > .02 ? `Prokluzuje (${n(c.grip * 100)} %)` : 'Rozpojeno', calc],
    [/^(Flywheel|Friction_disc|Pressure_plate)/, 'Setrvačník a spojka', 'Setrvačník vyhladí rázy válců, spojka připojí motor k převodovce.', c => `Přenáší ${n(c.TC || 0)} Nm`, calc],
    [/^Gearbox_gear_(\d)/, 'Ozubené kolo $1. stupně', 'Točí se stále. Sílu přenáší, jen když ho objímka spojí s hřídelí.', (c, m) => c.gear === +m[1] ? `Zařazeno, převod ${n(CarSim.G.gears[m[1]], 2)}` : 'Točí se naprázdno', 'Převody podle katalogu, počty zubů jsou odhad.'],
    [/^Gearbox_reverse|^Gearbox_idler/, 'Kolo zpátečky', 'Vsune se mezi hřídele jako třetí kolo a tím obrátí směr. Nemá synchronizaci, proto se řadí jen ve stoje.', c => c.gear < 0 ? 'Zařazeno' : 'Vysunuté', 'Tvar je odhad.'],
    [/^(Gearbox|Housing_|Plate_clutch)/, 'Převodovka', 'Mění otáčky za sílu. Vnitřek v modelu je odhad podle převodů.', c => gearN(c.gear), ''],
    [/^Differential/, 'Diferenciál', 'Rozdělí sílu na obě přední kola a dovolí jim v zatáčce různou rychlost. Stálý převod je 3,7.', c => `${n(c.ww * 30 / Math.PI)} ot./min`, calc + ' Převod 3,7 je předpoklad.'],
    [/^(Driveshaft|Inner_joint|Outer_joint)/, 'Hnací hřídel', 'Vede sílu z převodovky do předního kola.', c => `Kola táhnou silou ${n(c.Fx || 0)} N`, calc],
    [/^(Tyre|Wheel_rim|Wheel_bolts)/, 'Kolo', 'Přední kola táhnou, zadní se jen točí. Pneumatiky jsou 175/70 R13.', c => `${n(Math.abs(c.kmh))} km/h, prokluz předních ${n(Math.abs(c.slip || 0) * 100, 1)} %`, calc],
    [/booster/, 'Posilovač brzd', 'Hadicí si bere podtlak ze sání a zesiluje jím sílu nohy. Uvnitř je zásoba podtlaku i na pár sešlápnutí po zhasnutí motoru.', c => `Podtlak ${n(c.vac / 1000)} kPa`, est],
    [/^Brake_drum|^Brake_shoe|^Brake_wheel/, 'Zadní bubnová brzda', 'Dvě čelisti se roztáhnou uvnitř bubnu.', c => c.brake ? 'Brzdí' : 'Odbrzděno', ''],
    [/^(Brake_(disc|pad)|Caliper|Cylinder_cal|Piston_cal|Bracket_cal)/, 'Přední kotoučová brzda', 'Třmen sevře kotouč mezi destičkami.', c => c.brake ? 'Brzdí' : 'Odbrzděno', ''],
    [/^Ignition_lock|^Key/, 'Spínací skříňka', 'Klíčkem připojí napětí a spustí startér. Kolem ní je anténa, která čte čip v klíčku.', c => c.cranking ? 'Startuje' : c.key ? 'Zapnuto' : 'Vypnuto', ''],
    [/^Instrument_cl/, 'Přístrojovka', 'Její budíky jsou dole na obrazovce.', c => `${n(c.rpm)} ot./min, ${n(Math.abs(c.kmh))} km/h`, calc],
    [/^(Gear_lever|Link_shift|Tunnel_cover)/, 'Řadicí páka a táhlo', 'Tyčí pod autem řadí stupně v převodovce.', c => gearN(c.gear), ''],
  ];

  // what usually goes wrong there on this type of car (general, first fit counts)
  window.FAULTS = [
    [/^Piston_\d|^Ring_set/, 'Opotřebené kroužky: modrý kouř a spotřeba oleje. Prasklý řemen rozvodu tyhle písty podle zkušeností majitelů obvykle přežijí, protože mají prohlubně pro ventily.'],
    [/^Valves_exhaust/, 'Bez kontroly vůlí se ventil přestane dovírat a propálí se. Válec pak vynechává a nemá kompresi.'],
    [/^(Valves_intake|Tappet|Shim|Camshaft)/, 'Klepání hlavně za studena znamená velkou vůli ventilů. Seřizuje se výměnou podložek.'],
    [/^(Oil_seals|Valve_guide)/, 'Ztvrdlá gufera: po delším stání modrý obláček při startu.'],
    [/^(Cylinder_head|Gasket_head)/, 'Po přehřátí se může spálit těsnění pod hlavou: bílý kouř, ubývá kapaliny, olej s vodou.'],
    [/^Cam_cover/, 'Prosakující těsnění: olej stéká na svíčky a kabely a motor pak ve vlhku vynechává.'],
    [/^(Head_end|Oil_sump|Oil_pump)/, 'Olej tu často prosakuje přes těsnění.'],
    [/^Sensor_oil/, 'Vadný spínač rozsvítí olejovou kontrolku, i když je tlak v pořádku. Tlak je ale lepší nejdřív změřit.'],
    [/^Spark_plug/, 'Zanesená nebo opotřebená svíčka: válec vynechává. Mění se po 30 000 km.'],
    [/^HT_lead/, 'Popraskaná izolace: za deště jiskra přeskakuje na kostru a motor škube.'],
    [/^Module_ign/, 'Častá závada tohoto motoru. Prasklý nebo mokrý modul vypne vždy dva válce najednou: 1 a 4, nebo 2 a 3. Je nízko vpředu, kam stříká voda.'],
    [/^Injector_/, 'Zanesený vstřikovač: chudá směs a neklidný chod. Zkorodovaný konektor: válec nejede vůbec.'],
    [/^(Fuel_pump|Relay_fuel)/, 'Slabé čerpadlo nebo ucpané sítko: motor nemá sílu a zhasíná při plném plynu nebo za horka. Pomůže změřit tlak v liště.'],
    [/^Fuel_filter/, 'Ucpaný filtr snižuje tlak, motor pak nejede naplno.'],
    [/^(Regulator_pressure_fuel|Hose_vacuum_reg)/, 'Prasklá membrána pouští benzin do hadičky a směs je bohatá. Netěsná hadička přidá vzduch, o kterém jednotka neví, a zvedne tlak při volnoběhu.'],
    [/^(Fuel_line|Fuel_return|Hose_fuel)/, 'Trubky pod podlahou rezaví, hadice stárnou. Zápach benzinu nikdy neodkládej.'],
    [/^(Canister|Hoses_canister|Hose_purge)/, 'Ventil zaseknutý v otevřené poloze: neklidný volnoběh a špatný start po tankování.'],
    [/^Throttle_/, 'Usazeniny na klapce: volnoběh kolísá a motor zhasne při dojezdu ke křižovatce. Pomáhá vyčištění.'],
    [/^Cable_throttle/, 'Zadřené nebo zauzlené lanko: plyn jde ztuha nebo se nevrací úplně.'],
    [/^Regulator_idle/, 'Zanesený nebo vadný ventil: otáčky kolísají a motor zhasíná, když sundáš nohu z plynu. Jedna z nejčastějších závad.'],
    [/^Sensor_position_thr/, 'Opotřebená dráha uvnitř: škubání a zhasínání při puštění plynu.'],
    [/^Sensor_flow_air/, 'Znečištěný nebo starý film ukazuje špatně: slabý tah, vyšší spotřeba, neklidný volnoběh. Filmu se nedotýkej.'],
    [/^(Bellows|Intake_|Hose_breather|Hose_vacuum_plug)/, 'Prasklina pustí vzduch mimo váhu vzduchu. Směs je chudá, volnoběh kolísá.'],
    [/^Air_filter/, 'Ucpaný filtr dusí motor při plném plynu.'],
    [/^(Exhaust_manifold|Manifold)/, 'Prasklina nebo spálené těsnění: tikání za studena a nepravdivý údaj lambda sondy.'],
    [/^Catalyst/, 'Dlouhé vynechávání motoru ho zničí. Rozpadlá vložka ucpe výfuk a auto nejede.'],
    [/^Lambda/, 'Stará sonda reaguje pomalu: vyšší spotřeba a kontrolka motoru. Motor kvůli ní většinou nezhasne.'],
    [/^(Middle|Front_pipe|Resonator|Rear_sil|Tailpipe|Hanger)/, 'Koroze a utržené závěsy: hluk a rachot pod autem.'],
    [/^Battery/, 'Bílé nebo zelené usazeniny na svorkách: špatný kontakt a slabý start. V klidu má mít aspoň 12,4 V.'],
    [/^Alternator_belt/, 'Opotřebený řemen za mokra píská, prasklý znamená konec dobíjení.'],
    [/^Alternator/, 'Opotřebené uhlíky nebo regulátor: svítí kontrolka dobíjení. Dobíjet má asi 13,2 až 14,7 V.'],
    [/^Starter/, 'Opotřebené uhlíky, bendix nebo špatná kostra: startér jen cvakne nebo točí pomalu.'],
    [/^(Timing_belt|Pulley_cam|Tensioner|Cover_timing)/, 'Prasklý řemen motor hned zastaví. Hučící kladka se mění spolu s ním.'],
    [/^(Water_pump|Pulley_water)/, 'Teče nebo hučí ložisko. Zadřená pumpa strhne rozvodový řemen, proto se mění spolu s ním.'],
    [/^(Control_unit|Connector_ECU|ECU_)/, 'Leží pod topením. Když topení teče, voda se dostane do konektoru.'],
    [/^Sensor_crank|^Wire_crank/, 'Zkorodovaný konektor nebo vadné vinutí: motor za jízdy zhasne a nejde nastartovat, často za deště nebo za horka.'],
    [/^Sensor_cam/, 'Bez něj jednotka vstřikuje oběma válcům z dvojice najednou. Motor běží dál, svítí kontrolka.'],
    [/^Sensor_temperature_coolant/, 'Když hlásí mráz i u teplého motoru, směs je moc bohatá a motor se přelije.'],
    [/^Sensor_speed/, 'Nejde tachometr a motor může zhasínat při dojezdu.'],
    [/^Sensor_knock/, 'Uvolněný snímač: jednotka pro jistotu zpozdí jiskru a ubude síly.'],
    [/^(Immobiliser|APS4|Wire_immo|Connector_immo|Wire_K)/, 'Odpojená nebo vadná jednotka přeruší diagnostickou linku. Čtečka se nespojí a přitom motor může běžet. Starou jednotku nezkoušej jen tak připojit, naučená může motor zablokovat.'],
    [/^OBD_/, 'Když čtečka nenavazuje spojení, zkontroluj pojistku, kostru a cestu linky přes imobilizér.'],
    [/^(Relay|Fuse|Ground)/, 'Zkorodované patice: motor náhle zhasne nebo nejde nastartovat.'],
    [/^(Harness|Main_harness|Connector|Hose_loom)/, 'Zelené kontakty a prodřená izolace: závady, které přicházejí a mizí.'],
    [/^Fan|^Relay_fan/, 'Neběží: motor se přehřívá v koloně. Zkontroluj pojistku, relé a motorek.'],
    [/^(Thermostat|Temperature_housing)/, 'Zaseknutý otevřený: motor se nezahřeje a topení je vlažné. Zaseknutý zavřený: motor se rychle přehřeje.'],
    [/^Radiator/, 'Plastové bočnice praskají u hrdel, lamely se zanášejí.'],
    [/^Expansion/, 'Prasklý šev nebo zatuhlé víčko: tlak v okruhu není správný a kapalina ubývá.'],
    [/^(Hose_(upper|lower|heater|exp|throttle_h)|Hoses_exp|Heater_hoses|Pipe_to_pump)/, 'Praskliny a netěsné spony: ubývá kapalina, pod kapotou je sladký zápach.'],
    [/^(Cable_clutch|Pedal_clutch)/, 'Zadřené nebo špatně seřízené lanko: tuhý pedál a posunutý záběr.'],
    [/^(Friction_disc|Pressure_plate|Flywheel)/, 'Opotřebená lamela: záběr je vysoko a do kopce motor točí, ale auto nezrychluje.'],
    [/^Release_/, 'Ložisko hučí při sešlápnuté spojce.'],
    [/^(Gearbox|Housing_)/, 'Opotřebené synchrony skřípou nejčastěji u dvojky, olej prosakuje kolem poloos.'],
    [/^(Driveshaft|Inner_joint|Outer_joint)/, 'Prasklá manžeta vyhodí tuk a kloub se rychle zničí. Cvakání v zatáčce pod plynem je vnější kloub.'],
    [/^Regulator_pressure_rear/, 'Zatuhlý píst: zadní brzdy nebrzdí, nebo se blokují moc brzy.'],
    [/booster/, 'Netěsná hadice nebo membrána: tvrdý pedál, syčení a vyšší volnoběh.'],
    [/^Brake_(disc|pad)|^(Caliper|Cylinder_cal|Piston_cal)/, 'Zatuhlý píst: kolo se hřeje a destičky se sjedou nerovnoměrně. Kotouč pod 10,8 mm patří vyměnit.'],
    [/^Brake_(drum|shoe|wheel)/, 'Teče brzdový váleček nebo je sjetý buben, největší dovolený průměr je 201,5 mm.'],
    [/^Brake_(piping|hose)/, 'Trubky pod autem rezaví, hadice praskají. Jakákoli vlhkost znamená hned opravit.'],
    [/^(Cable_handbrake|Lever_handbrake|Link_hand|Equal)/, 'Lanka v zimě zatuhnou a brzda zůstane zatažená.'],
    [/^Mount_engine/, 'Prasklá guma: rána při rozjezdu a chvění při volnoběhu.'],
    [/^(Ball_joint|Rod_end|Tie_rod)/, 'Vůle v kloubu: klepání na hrbolech a neklidné řízení.'],
    [/^(Damper|Upper_mount|Spring_(front|rear)|Piston_rod)/, 'Olej na tlumiči, houpání auta nebo prasklá pružina.'],
    [/^(Bearing_hub|Hub_)/, 'Hučení, které roste s rychlostí: ložisko kola.'],
    [/^(Sill|Floor|Wing|Wheel_house|Wheel_arch|Side_member)/, 'Tady tenhle typ nejčastěji rezaví.'],
    [/^(Thermo|Heater)/, 'Tekoucí topení nebo jeho kohout smáčí koberec i elektroniku pod ním.'],
  ];

  window.SYSTEM = { Body: 'karoserie', Glass: 'okna', Interior: 'interiér', Lighting: 'světla', Engine: 'motor', Cooling: 'chlazení', Fuel_Intake: 'palivo a sání', Ignition_Electrics: 'zapalování a elektrika', Clutch_Gearbox: 'spojka a převodovka', Exhaust: 'výfuk', Front_axle: 'přední náprava', Rear_axle: 'zadní náprava', Brakes: 'brzdy', Steering: 'řízení', Wheels: 'kola', Immobiliser: 'imobilizér a řídicí jednotka' };
  // the rest of the car: pattern|name|what it is for; these parts have no calculation of their own
  window.PLAIN = `
^Regulator_pressure_rear|Regulátor tlaku zadních brzd|Podle zatížení zadku ubere tlak, aby se zadní kola nezablokovala.
handbrake|Ruční brzda|Lankem přitáhne čelisti v zadních bubnech.
brake_fluid|Nádobka brzdové kapaliny|Zásoba kapaliny pro brzdy.
master_cyl|Hlavní brzdový válec|Mění tlak nohy na tlak kapaliny ve dvou oddělených okruzích.
^Brake_(piping|hose)|Brzdové potrubí|Vede tlak kapaliny ke kolům.
^(Bonnet|Cable_bonnet|Seal_bonnet)|Kapota a její díly|Kryje motorový prostor.
^Bumper|Nárazník|Chrání karoserii při menším nárazu.
^(Door_fifth|Seal_tailgate|Garnish)|Páté dveře|Zavírají zavazadlový prostor.
^(Door|Seals_door|Seals_window|Trim_window)|Dveře|Vstup do kabiny.
^Spare_wheel|Rezervní kolo|Leží v prohlubni pod kobercem kufru.
^Jack|Zvedák|Na výměnu kola.
^Tow_bar|Tažné zařízení|Připojí přívěs.
^Roof|Střecha|Vršek karoserie.
^(Floor|Tunnel|Side_member|Sill|Well_spare)|Podlaha karoserie|Nosná spodní část auta.
scuttle|Prostor pod čelním sklem|Sbírá vodu z okna a vede vzduch do topení.
^(Tower|Cap_strut)|Uložení tlumiče v karoserii|Sem se opírá pružina a tlumič.
^Grille_radiator|Mřížka chladiče|Propouští vzduch k chladiči.
^Mirror|Zpětné zrcátko|Výhled dozadu.
^(Wing|Inner_wing|Liner|Mud_flap|Side_panel|Rear_panel|Front_panel|Wall_engine|Frame_side|Wheel_house|Wheel_arch)|Plech karoserie|Vnější nebo nosný plech.
^Insulation|Izolace přepážky|Tlumí hluk a teplo motoru.
^(Flap_tank|Filler|Cap_tank)|Plnicí hrdlo nádrže|Tudy se tankuje.
^Washer|Nádobka ostřikovače|Voda na čelní sklo.
^Pipe_white|Hadička ostřikovače|Vede vodu ke sklu.
^Mount_engine|Uložení motoru|Pryžové uložení drží motor a tlumí chvění.
^Cam_cover|Víko hlavy válců|Kryje vačkovou hřídel a drží olej uvnitř.
^Head_end|Víko na konci hlavy|Uzavírá konec vačkové hřídele.
^Cylinder_bore|Stěna válce|Po ní klouže píst.
^Hose_vacuum_plug|Zaslepený vývod sání|Musí těsnit, jinak motor saje vzduch navíc.
^Holder_HT|Držák zapalovacích kabelů|Drží kabely od sebe a od horkých dílů.
^Switch_reverse|Spínač zpátečky|Rozsvítí couvací světla.
^Wiper|Stěrače|Stírají vodu z oken.
^(Damper|Strut|Boot_strut|Bump|Upper_mount|Piston_rod|Boot_damper|Bracket_damper)|Tlumič a jeho uložení|Uklidňuje kmitání kola.
^(Spring_front|Spring_rear|Cup_spring)|Pružina nápravy|Nese váhu auta.
^Spring_brake_shoe|Vratná pružina čelistí|Po uvolnění brzdy stáhne čelisti od bubnu.
^End_cable|Konec lanka ruční brzdy|Zahákne se za páku na zadní čelisti.
^Rotor_washer|Čerpadlo ostřikovače|Tlačí vodu na sklo.
roll_bar|Stabilizátor|Brání naklánění auta v zatáčce.
^(Ball_joint_F|Lower_arm|Bush|Arm_rear|Mount_arm|Mount_strut|Flange_arm|Trailing)|Rameno nápravy|Vede kolo a dovolí mu pohyb nahoru a dolů.
^(Bearing|Hub|Flange_hub|Steering_knuckle|Pin_hub)|Náboj a ložisko kola|V ložisku se kolo otáčí.
^(Front_axle_cross|Rear_beam|Mount_regulator)|Nosník nápravy|Nese ramena kol.
^Glass|Sklo|Okno auta.
^(Dash|Glovebox|Instrument_hood|Console|Radio|Clock|Hazard|Onboard)|Palubní deska a konzola|Kryje topení, kabely a přístroje.
^(Heater_controls|Heater_unit|Duct)|Topení|Ohřívá vzduch pro kabinu teplem z motoru.
^Lamp_check|Kontrolka motoru|Svítí, když řídicí jednotka najde závadu.
^Seat|Sedadlo|Místo pro posádku.
^Rear_bench|Zadní lavice|Místo pro posádku.
^Parcel|Plato kufru|Kryje zavazadlový prostor.
^Pedal_block|Držák pedálů|Nese pedály na přepážce.
^Grommet|Průchodka|Těsní průchod přepážkou.
^(Tie_rod|Rod_end|Ball_joint_rod|Carrier)|Spojovací tyč řízení|Natáčí přední kolo.
steering|Řízení|Přenáší otočení volantu na přední kola. Posilovač nemá.
^(Rack|Boot_seal_rack|Clip_rack)|Hřeben řízení|Mění otáčení volantu na pohyb do stran.
^(Headlamp|Level)|Přední světlomet|Svítí na cestu.
^(Light|Licence|Side_repeater|Indicator|Interior_lamp|Switch_lev)|Světlo|Osvětlení auta.
^(Splash|Shield_brake|Bracket|Support|Spreader|Lever|Spring_lever|Piston_wheel)|Drobný díl brzdy nebo držák|Drží nebo kryje okolní díly.`.trim().split('\n').map(l => { const a = l.split('|'), d = a.pop(), t = a.pop(); return [new RegExp(a.join('|'), 'i'), t, d]; });
}
