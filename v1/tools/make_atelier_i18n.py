"""Build the EN and AR kids workshop pages from docs/atelier_enfants_fr.html.

The French page is the source. Every French text piece is listed below with its
English and Arabic translation; the script stops if a piece is no longer found,
so edit the French page first, then update this table.
Run:  python tools/make_atelier_i18n.py
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")
SRC = os.path.join(DOCS, "atelier_enfants_fr.html")

# (French, English, Arabic). Longest pieces first so a short piece never cuts a long one.
T = [
# ---- enrichment: torch, LED circuit, ADC ruler, quiz
('<div class="card" style="margin-top:12px;padding:10px 12px">\n        <h3 style="font-size:18px">La lampe de poche Morse</h3>\n        <div class="torch"><div id="torch"></div></div>\n        <p class="note">La nuit, les marins envoyaient le Morse d’un bateau à l’autre avec une grosse lampe. Joue un mot et regarde la lampe clignoter.</p>\n      </div>\n      ',
 '<div class="card" style="margin-top:12px;padding:10px 12px">\n        <h3 style="font-size:18px">The Morse flashlight</h3>\n        <div class="torch"><div id="torch"></div></div>\n        <p class="note">At night, sailors sent Morse from ship to ship with a big lamp. Play a word and watch the lamp blink.</p>\n      </div>\n      ',
 '<div class="card" style="margin-top:12px;padding:10px 12px">\n        <h3 style="font-size:18px">مصباح مورس</h3>\n        <div class="torch"><div id="torch"></div></div>\n        <p class="note">في الليل، كان البحّارة يرسلون شفرة مورس من سفينة إلى أخرى بمصباح كبير. شغّل كلمة وشاهد المصباح يومض.</p>\n      </div>\n      '),
('<div class="card" style="margin-bottom:20px">\n    <h3>D’abord : comment s’allume une LED ?</h3>\n    <div class="two">\n      <svg id="ledc" viewBox="0 0 400 230" role="img" aria-label="Pile, résistance et LED en boucle"></svg>\n      <div>\n        <p>Le courant part du <b>+</b> de la pile, traverse la <b>résistance</b> puis la <b>LED</b>, et revient au <b>−</b>. Une LED est une <b>porte à sens unique</b> : retournée, plus rien ne passe.</p>\n        <div class="row"><button id="ledflip">Retourner la LED</button></div>\n        <div class="row" style="margin-top:8px"><label for="ledr"><b>Résistance</b></label><input id="ledr" type="range" min="100" max="2000" step="10" value="330" style="flex:1"></div>\n        <p class="big" id="ledi" style="font-size:26px" aria-live="polite"></p>\n        <p class="note">Petite résistance : beaucoup de courant, la LED brille fort. Grande résistance : peu de courant. C’est pour ça qu’un fil <b>H</b> et un fil <b>L</b> suffisent : le courant va seulement du H vers le L.</p>\n      </div>\n    </div>\n  </div>\n  ',
 '<div class="card" style="margin-bottom:20px">\n    <h3>First: how does an LED light up?</h3>\n    <div class="two">\n      <svg id="ledc" viewBox="0 0 400 230" role="img" aria-label="Battery, resistor and LED in a loop"></svg>\n      <div>\n        <p>The current leaves the <b>+</b> of the battery, goes through the <b>resistor</b> then the <b>LED</b>, and comes back to the <b>−</b>. An LED is a <b>one-way door</b>: turned around, nothing gets through.</p>\n        <div class="row"><button id="ledflip">Turn the LED around</button></div>\n        <div class="row" style="margin-top:8px"><label for="ledr"><b>Resistor</b></label><input id="ledr" type="range" min="100" max="2000" step="10" value="330" style="flex:1"></div>\n        <p class="big" id="ledi" style="font-size:26px" aria-live="polite"></p>\n        <p class="note">Small resistor: lots of current, the LED shines brightly. Big resistor: little current. That is why one <b>H</b> wire and one <b>L</b> wire are enough: the current only goes from H to L.</p>\n      </div>\n    </div>\n  </div>\n  ',
 '<div class="card" style="margin-bottom:20px">\n    <h3>أولًا: كيف يُضيء مصباح LED؟</h3>\n    <div class="two">\n      <svg id="ledc" viewBox="0 0 400 230" role="img" aria-label="بطارية ومقاومة ومصباح LED في دائرة"></svg>\n      <div>\n        <p>يخرج التيار من قطب <b>+</b> للبطارية، ويمرّ عبر <b>المقاومة</b> ثم <b>مصباح LED</b>، ويعود إلى القطب <b>−</b>. مصباح LED <b>باب باتجاه واحد</b>: إذا قلبناه لا يمرّ شيء.</p>\n        <div class="row"><button id="ledflip">اقلب مصباح LED</button></div>\n        <div class="row" style="margin-top:8px"><label for="ledr"><b>المقاومة</b></label><input id="ledr" type="range" min="100" max="2000" step="10" value="330" style="flex:1"></div>\n        <p class="big" id="ledi" style="font-size:26px" aria-live="polite"></p>\n        <p class="note">مقاومة صغيرة: تيار كبير ويُضيء المصباح بقوة. مقاومة كبيرة: تيار قليل. لهذا يكفي سلك <b>H</b> وسلك <b>L</b>: التيار يذهب فقط من H إلى L.</p>\n      </div>\n    </div>\n  </div>\n  '),
('<div class="card" style="margin-top:14px">\n        <h3>Comment je mesure : l’ADC</h3>\n        <p>Ma puce transforme la tension en <b>nombre</b>, de 0 à 4095 : une règle à 4096 graduations, jusqu’à 2,5 V. Bouge la tension et regarde le nombre.</p>\n        <input id="adcv" type="range" min="0" max="3300" step="5" value="1200" aria-label="Tension">\n        <svg id="adcsvg" viewBox="0 0 420 96" role="img" aria-label="Règle de l’ADC avec les marches des touches"></svg>\n        <div class="row"><span class="big" id="adcn" style="font-size:30px"></span><span id="adck" style="font-size:18px"></span></div>\n      </div>\n      ',
 '<div class="card" style="margin-top:14px">\n        <h3>How I measure: the ADC</h3>\n        <p>My chip turns the voltage into a <b>number</b> from 0 to 4095: a ruler with 4096 marks, up to 2.5 V. Move the voltage and watch the number.</p>\n        <input id="adcv" type="range" min="0" max="3300" step="5" value="1200" aria-label="Voltage">\n        <svg id="adcsvg" viewBox="0 0 420 96" role="img" aria-label="ADC ruler with the key steps"></svg>\n        <div class="row"><span class="big" id="adcn" style="font-size:30px"></span><span id="adck" style="font-size:18px"></span></div>\n      </div>\n      ',
 '<div class="card" style="margin-top:14px">\n        <h3>كيف أقيس: محوّل ADC</h3>\n        <p>تحوّل شريحتي الجهد إلى <b>عدد</b> من 0 إلى 4095: مسطرة فيها 4096 تدريجة، حتى 2.5 فولت. حرّك الجهد وشاهد العدد.</p>\n        <input id="adcv" type="range" min="0" max="3300" step="5" value="1200" aria-label="الجهد">\n        <svg id="adcsvg" viewBox="0 0 420 96" role="img" aria-label="مسطرة ADC مع درجات الأزرار"></svg>\n        <div class="row"><span class="big" id="adcn" style="font-size:30px"></span><span id="adck" style="font-size:18px"></span></div>\n      </div>\n      '),
('<div class="card" style="margin-bottom:18px">\n    <h3>Le quiz express de Bip</h3>\n    <div class="row" style="align-items:flex-start;gap:16px"><svg viewBox="0 0 64 64" class="robot" id="qbot" style="width:72px;height:72px;flex:none"></svg><div style="flex:1;min-width:220px"><p id="qq" style="font-size:20px;font-weight:600;margin:0 0 10px"></p><div class="row" id="qa"></div><p id="qr" aria-live="polite" style="min-height:1.6em"></p></div></div>\n    <div class="row"><button id="qnext">Question suivante</button><span class="big" id="qs" style="font-size:24px"></span></div>\n  </div>\n  ',
 '<div class="card" style="margin-bottom:18px">\n    <h3>Bip\'s quick quiz</h3>\n    <div class="row" style="align-items:flex-start;gap:16px"><svg viewBox="0 0 64 64" class="robot" id="qbot" style="width:72px;height:72px;flex:none"></svg><div style="flex:1;min-width:220px"><p id="qq" style="font-size:20px;font-weight:600;margin:0 0 10px"></p><div class="row" id="qa"></div><p id="qr" aria-live="polite" style="min-height:1.6em"></p></div></div>\n    <div class="row"><button id="qnext">Next question</button><span class="big" id="qs" style="font-size:24px"></span></div>\n  </div>\n  ',
 '<div class="card" style="margin-bottom:18px">\n    <h3>اختبار بيب السريع</h3>\n    <div class="row" style="align-items:flex-start;gap:16px"><svg viewBox="0 0 64 64" class="robot" id="qbot" style="width:72px;height:72px;flex:none"></svg><div style="flex:1;min-width:220px"><p id="qq" style="font-size:20px;font-weight:600;margin:0 0 10px"></p><div class="row" id="qa"></div><p id="qr" aria-live="polite" style="min-height:1.6em"></p></div></div>\n    <div class="row"><button id="qnext">السؤال التالي</button><span class="big" id="qs" style="font-size:24px"></span></div>\n  </div>\n  '),
# ---- head, hero, nav
('<html lang="fr">', '<html lang="en">', '<html lang="ar" dir="rtl">'),
("<title>Mission Morse : l'atelier</title>", "<title>Mission Morse: the workshop</title>", "<title>مهمة مورس: الورشة</title>"),
('aria-label="S O S en Morse"', 'aria-label="S O S in Morse"', 'aria-label="S O S بشفرة مورس"'),
('<nav class="langs" aria-label="Langue">', '<nav class="langs" aria-label="Language">', '<nav class="langs" aria-label="اللغة">'),
("Tu vas apprendre un code secret, découvrir comment une petite puce allume 27 lampes avec seulement 6 fils, puis faire marcher la carte dans son simulateur.",
 "You will learn a secret code, find out how a tiny chip lights 27 lamps with only 6 wires, then run the board in its simulator.",
 "ستتعلّم شفرة سرّية، وتكتشف كيف تُضيء شريحة صغيرة 27 مصباحًا بستة أسلاك فقط، ثم تُشغّل اللوحة في المحاكي."),
("<button>Commencer la mission</button>", "<button>Start the mission</button>", "<button>ابدأ المهمة</button>"),
('<a href="../simulator/index.html?lang=fr"><button>Ouvrir le simulateur de la carte</button></a>',
 '<a href="../simulator/index.html?lang=en"><button>Open the board simulator</button></a>',
 '<a href="../simulator/index.html?lang=ar"><button>افتح محاكي اللوحة</button></a>'),
('alt="La carte Learn Morse"', 'alt="The Learn Morse board"', 'alt="لوحة Learn Morse"'),
('<nav class="scroll" aria-label="Missions">', '<nav class="scroll" aria-label="Missions">', '<nav class="scroll" aria-label="المهام">'),
('<a href="#m0">0. Le voyage</a><a href="#m1">1. Le code secret</a><a href="#m2">2. 27 lampes, 6 fils</a><a href="#m3">3. 10 touches, 1 fil</a><a href="#m4">4. Les autres secrets</a><a href="#m5">5. Le simulateur</a><a href="#m6">6. Défis</a><a href="#dl">Télécharger</a><a href="#anim">Pour l\'animateur</a>',
 '<a href="#m0">0. The journey</a><a href="#m1">1. The secret code</a><a href="#m2">2. 27 lamps, 6 wires</a><a href="#m3">3. 10 keys, 1 wire</a><a href="#m4">4. More secrets</a><a href="#m5">5. The simulator</a><a href="#m6">6. Challenges</a><a href="#dl">Download</a><a href="#anim">For the leader</a>',
 '<a href="#m0">0. الرحلة</a><a href="#m1">1. الشفرة السرّية</a><a href="#m2">2. 27 مصباحًا، 6 أسلاك</a><a href="#m3">3. 10 أزرار، سلك واحد</a><a href="#m4">4. أسرار أخرى</a><a href="#m5">5. المحاكي</a><a href="#m6">6. التحدّيات</a><a href="#dl">تنزيل</a><a href="#anim">للمنشّط</a>'),
('<span class="sub">Mission Morse</span>', '<span class="sub">Mission Morse</span>', '<span class="sub">مهمة مورس</span>'),
("<h1>Mission Morse</h1>", "<h1>Mission Morse</h1>", "<h1>مهمة مورس</h1>"),
("<br>Mission Morse · WORKSHOP DIY</footer>", "<br>Mission Morse · WORKSHOP DIY</footer>", "<br>مهمة مورس · WORKSHOP DIY</footer>"),
# ---- mission tags
("Mission 1 · 20 min", "Mission 1 · 20 min", "المهمة 1 · 20 دقيقة"),
("Mission 2 · 25 min", "Mission 2 · 25 min", "المهمة 2 · 25 دقيقة"),
("Mission 3 · 25 min", "Mission 3 · 25 min", "المهمة 3 · 25 دقيقة"),
("Mission 4 · 20 min", "Mission 4 · 20 min", "المهمة 4 · 20 دقيقة"),
("Mission 5 · 30 min", "Mission 5 · 30 min", "المهمة 5 · 30 دقيقة"),
("Mission 6 · 40 min", "Mission 6 · 40 min", "المهمة 6 · 40 دقيقة"),
# ---- mission 1
("<h2>Le code secret</h2>", "<h2>The secret code</h2>", "<h2>الشفرة السرّية</h2>"),
("Salut, je suis <b>Bip</b> ! En Morse, chaque lettre est faite de <b>points</b> (courts) et de <b>traits</b> (longs). Sur la carte, chaque lettre est au bout d'un <b>chemin</b>. Une lampe <b style=\"color:#11a83a\">verte</b> = un point, une lampe <b style=\"color:#e5281c\">rouge</b> = un trait. Clique sur une lettre !",
 "Hi, I am <b>Bip</b>! In Morse, every letter is made of <b>dots</b> (short) and <b>dashes</b> (long). On the board, each letter sits at the end of a <b>path</b>. A <b style=\"color:#11a83a\">green</b> lamp = a dot, a <b style=\"color:#e5281c\">red</b> lamp = a dash. Click a letter!",
 "مرحبًا، أنا <b>بيب</b>! في شفرة مورس، كل حرف مكوَّن من <b>نقاط</b> (قصيرة) و<b>شرطات</b> (طويلة). على اللوحة، كل حرف موجود في نهاية <b>مسار</b>. المصباح <b style=\"color:#11a83a\">الأخضر</b> = نقطة، والمصباح <b style=\"color:#e5281c\">الأحمر</b> = شرطة. اضغط على حرف!"),
('aria-label="Arbre Morse de la carte"', 'aria-label="The board\'s Morse tree"', 'aria-label="شجرة مورس على اللوحة"'),
("Clique une lettre<br>ou tape avec les touches", "Click a letter<br>or tap the keys", "اضغط على حرف<br>أو استعمل الأزرار"),
('aria-label="Point">POINT ·</button>', 'aria-label="Dot">DOT ·</button>', 'aria-label="نقطة">نقطة ·</button>'),
('aria-label="Trait">TRAIT —</button>', 'aria-label="Dash">DASH —</button>', 'aria-label="شرطة">شرطة —</button>'),
('<button id="kclr">Effacer</button>', '<button id="kclr">Clear</button>', '<button id="kclr">مسح</button>'),
('<button data-word="SOS">Jouer SOS</button>', '<button data-word="SOS">Play SOS</button>', '<button data-word="SOS">شغّل SOS</button>'),
('placeholder="Ton prénom" aria-label="Ton prénom"', 'placeholder="Your name" aria-label="Your name"', 'placeholder="اسمك (بحروف لاتينية)" aria-label="اسمك"'),
('<button id="me">Jouer</button>', '<button id="me">Play</button>', '<button id="me">شغّل</button>'),
('<label for="spd">Vitesse</label>', '<label for="spd">Speed</label>', '<label for="spd">السرعة</label>'),
("<summary>Petit défi : quelle lettre fait · — · ?</summary><p>R ! Point (on va sur E), trait (on va sur A), point (on arrive sur R).</p>",
 "<summary>Little challenge: which letter is · — · ?</summary><p>R! Dot (go to E), dash (go to A), dot (arrive at R).</p>",
 "<summary>تحدٍّ صغير: أيّ حرف هو · — · ؟</summary><p>R! نقطة (نذهب إلى E)، شرطة (نذهب إلى A)، نقطة (نصل إلى R).</p>"),
("<summary>Pourquoi E et T sont si courts ?</summary><p>Ce sont les lettres les plus utilisées en anglais : les inventeurs du Morse leur ont donné les codes les plus rapides.</p>",
 "<summary>Why are E and T so short?</summary><p>They are the most used letters in English, so the inventors of Morse gave them the quickest codes.</p>",
 "<summary>لماذا E و T قصيران جدًّا؟</summary><p>لأنهما أكثر الحروف استعمالًا في الإنجليزية، فأعطاهما مخترعو مورس أسرع الشفرات.</p>"),
("<summary>D'où vient le Morse ?</summary><p>Il a été inventé vers 1840 pour le télégraphe électrique : des impulsions dans un long fil. Plus tard, la radio des bateaux l'a utilisé : SOS veut dire « au secours ».</p>",
 "<summary>Where does Morse come from?</summary><p>It was invented around 1840 for the electric telegraph: pulses sent down a long wire. Later, ship radios used it: SOS means \"help\".</p>",
 "<summary>من أين جاءت شفرة مورس؟</summary><p>اختُرعت حوالي سنة 1840 للتلغراف الكهربائي: نبضات تُرسَل في سلك طويل. ثم استعملها راديو السفن: SOS تعني «النجدة».</p>"),
# ---- mission 2
("<h2>27 lampes avec seulement 6 fils</h2>", "<h2>27 lamps with only 6 wires</h2>", "<h2>27 مصباحًا بستة أسلاك فقط</h2>"),
("Ma puce n'a pas 27 sorties ! L'astuce s'appelle le <b>charlieplexing</b>. Chaque fil peut faire 3 choses : <b style=\"color:#e5281c\">H</b> (il pousse le courant, 3,3 V), <b style=\"color:#2f7fe0\">L</b> (il avale le courant, 0 V) ou <b>Z</b> (il ne fait rien, il « flotte »). Une lampe s'allume quand le courant entre par sa patte + (fil H) et sort par sa patte − (fil L).",
 "My chip does not have 27 outputs! The trick is called <b>charlieplexing</b>. Each wire can do 3 things: <b style=\"color:#e5281c\">H</b> (it pushes current, 3.3 V), <b style=\"color:#2f7fe0\">L</b> (it swallows current, 0 V) or <b>Z</b> (it does nothing, it \"floats\"). A lamp lights when current goes in through its + leg (H wire) and out through its − leg (L wire).",
 "شريحتي ليس فيها 27 مخرجًا! الحيلة اسمها <b>الشارلي بليكسينغ</b>. كل سلك يستطيع فعل 3 أشياء: <b style=\"color:#e5281c\">H</b> (يدفع التيار، 3,3 V)، <b style=\"color:#2f7fe0\">L</b> (يبتلع التيار، 0 V) أو <b>Z</b> (لا يفعل شيئًا، «يطفو»). يُضيء المصباح عندما يدخل التيار من رِجله + (السلك H) ويخرج من رِجله − (السلك L)."),
("<h3>Les 6 fils de la carte</h3>", "<h3>The board's 6 wires</h3>", "<h3>أسلاك اللوحة الستة</h3>"),
('aria-label="Six fils et une lampe allumée"', 'aria-label="Six wires and one lit lamp"', 'aria-label="ستة أسلاك ومصباح مُضاء"'),
("Choisis une lettre dans le tableau.", "Pick a letter in the table.", "اختر حرفًا من الجدول."),
("<h3>Le tableau secret</h3>", "<h3>The secret table</h3>", "<h3>الجدول السرّي</h3>"),
("Ligne = le fil qui pousse (H). Colonne = le fil qui avale (L). La diagonale est vide : un fil ne peut pas pousser et avaler en même temps. 6 × 5 = 30 cases, 27 lampes.",
 "Row = the wire that pushes (H). Column = the wire that swallows (L). The diagonal is empty: a wire cannot push and swallow at the same time. 6 × 5 = 30 squares, 27 lamps.",
 "السطر = السلك الذي يدفع (H). العمود = السلك الذي يبتلع (L). القُطر فارغ: لا يستطيع سلك أن يدفع ويبتلع في الوقت نفسه. 6 × 5 = 30 خانة، 27 مصباحًا."),
("<h3>Le tour de magie : allumer tout un chemin</h3>", "<h3>The magic trick: lighting a whole path</h3>", "<h3>الخدعة السحرية: إضاءة مسار كامل</h3>"),
("On ne peut allumer <b>qu'une lampe à la fois</b>. Alors la puce les allume <b>chacune leur tour, très vite</b>. Ton œil garde la lumière un petit moment : il voit tout le chemin allumé. Bouge le curseur !",
 "Only <b>one lamp at a time</b> can be lit. So the chip lights them <b>one after another, very fast</b>. Your eye keeps the light for a short moment, so it sees the whole path lit. Move the slider!",
 "لا يمكن إضاءة <b>أكثر من مصباح واحد في المرة</b>. لذلك تُضيئها الشريحة <b>واحدًا بعد الآخر، بسرعة كبيرة</b>. عينك تحتفظ بالضوء لحظة قصيرة، فترى المسار كلّه مُضاءً. حرّك المؤشّر!"),
('aria-label="Balayage du chemin de la lettre K"', 'aria-label="Scanning the path of letter K"', 'aria-label="مسح مسار الحرف K"'),
("<b>Vitesse du balayage</b>", "<b>Scan speed</b>", "<b>سرعة المسح</b>"),
('<div class="big" id="hzv">1 par seconde</div>', '<div class="big" id="hzv">1 per second</div>', '<div class="big" id="hzv">1 في الثانية</div>'),
('<p id="hzt">Lent : tu vois une seule lampe à la fois.</p>', '<p id="hzt">Slow: you see one lamp at a time.</p>', '<p id="hzt">ببطء: ترى مصباحًا واحدًا في كل مرة.</p>'),
('<button data-scan="K">Chemin de K</button><button data-scan="Q">Chemin de Q</button><button data-scan="P">Chemin de P</button>',
 '<button data-scan="K">Path of K</button><button data-scan="Q">Path of Q</button><button data-scan="P">Path of P</button>',
 '<button data-scan="K">مسار K</button><button data-scan="Q">مسار Q</button><button data-scan="P">مسار P</button>'),
("<summary>Question : avec 7 fils, combien de lampes ?</summary><p>7 × 6 = 42 lampes. Avec 13 fils : 13 × 12 = 156 !</p>",
 "<summary>Question: with 7 wires, how many lamps?</summary><p>7 × 6 = 42 lamps. With 13 wires: 13 × 12 = 156!</p>",
 "<summary>سؤال: بسبعة أسلاك، كم مصباحًا؟</summary><p>7 × 6 = 42 مصباحًا. وبثلاثة عشر سلكًا: 13 × 12 = 156!</p>"),
# ---- mission 3
("<h2>10 touches sur un seul fil</h2>", "<h2>10 keys on a single wire</h2>", "<h2>10 أزرار على سلك واحد</h2>"),
("Pour lire 10 touches, il faudrait 10 fils. Moi, j'en utilise <b>un seul</b> ! J'ai construit un <b>escalier électrique</b> : 13 résistances entre 0 V (en bas) et 3,3 V (en haut). Chaque touche relie une <b>marche</b> à mon fil de mesure. Mon <b>voltmètre</b> (l'ADC) lit la hauteur, et je sais quelle touche est appuyée.",
 "Reading 10 keys would need 10 wires. I use <b>just one</b>! I built an <b>electric staircase</b>: 13 resistors between 0 V (bottom) and 3.3 V (top). Each key connects one <b>step</b> to my measuring wire. My <b>voltmeter</b> (the ADC) reads the height, and I know which key is pressed.",
 "لقراءة 10 أزرار نحتاج عادةً 10 أسلاك. أنا أستعمل <b>سلكًا واحدًا فقط</b>! بنيتُ <b>درجًا كهربائيًا</b>: 13 مقاومة بين 0 V (في الأسفل) و 3,3 V (في الأعلى). كل زر يصل <b>درجة</b> بسلك القياس. <b>الفولتمتر</b> عندي (ADC) يقرأ الارتفاع، فأعرف أيّ زر مضغوط."),
('aria-label="Escalier de résistances et touches"', 'aria-label="Resistor staircase and keys"', 'aria-label="درج المقاومات والأزرار"'),
("<h3>Mon voltmètre</h3>", "<h3>My voltmeter</h3>", "<h3>الفولتمتر الخاص بي</h3>"),
('<div class="big" id="volt">3,30 V</div>', '<div class="big" id="volt">3.30 V</div>', '<div class="big" id="volt">3,30 V</div>'),
('margin-top:10px">Aucune touche : le fil est tiré tout en haut.</p>', 'margin-top:10px">No key: the wire is pulled all the way up.</p>', 'margin-top:10px">لا زرّ مضغوط: السلك مسحوب إلى الأعلى.</p>'),
("Appuyer sur deux touches en même temps", "Press two keys at the same time", "اضغط على زرّين في الوقت نفسه"),
("<summary>Pourquoi presque toutes les résistances sont pareilles ?</summary><p>La hauteur d'une marche dépend du <b>rapport</b> entre les résistances en dessous et au-dessus. Si toutes changent un peu ensemble (la chaleur, par exemple), les marches restent au même endroit. Une seule est plus grande : <b>1,5 kΩ entre POINT et TRAIT</b>. Elle écarte ces deux marches pour faire de la place à une troisième : POINT et TRAIT ensemble.</p>",
 "<summary>Why are almost all the resistors the same?</summary><p>The height of a step depends on the <b>ratio</b> between the resistors below and above it. If they all change a little together (with heat, for example), the steps stay in the same place. Only one is bigger: <b>1.5 kΩ between DOT and DASH</b>. It pushes those two steps apart to make room for a third one: DOT and DASH together.</p>",
 "<summary>لماذا كل المقاومات تقريبًا متماثلة؟</summary><p>ارتفاع الدرجة يتعلّق بـ<b>النسبة</b> بين المقاومات تحتها وفوقها. إذا تغيّرت كلها قليلًا معًا (بسبب الحرارة مثلًا)، تبقى الدرجات في مكانها. مقاومة واحدة فقط أكبر: <b>1,5 kΩ بين النقطة والشرطة</b>. تُبعد هاتين الدرجتين لتترك مكانًا لدرجة ثالثة: النقطة والشرطة معًا.</p>"),
("<summary>Et si on appuie sur deux touches ?</summary><p>On relie deux marches : souvent, la tension tombe <b>entre</b> deux marches et Bip l'ignore. Sauf <b>POINT + TRAIT</b> : cette tension-là (2,23 V) a sa propre marche, alors Bip sait que les deux sont appuyées. Mais attention : GO relie le fil au 0 V, donc <b>GO gagne toujours</b>, et quelques paires trompent Bip. Essaie avec la case à cocher !</p>",
 "<summary>What if two keys are pressed?</summary><p>Two steps get connected: often the voltage lands <b>between</b> two steps and Bip ignores it. Except <b>DOT + DASH</b>: that voltage (2.23 V) has a step of its own, so Bip knows both are pressed. But watch out: GO connects the wire to 0 V, so <b>GO always wins</b>, and a few pairs fool Bip. Try it with the checkbox!</p>",
 "<summary>وإذا ضغطنا على زرّين؟</summary><p>نصل درجتين معًا: غالبًا يقع الجهد <b>بين</b> درجتين فيتجاهله بيب. إلا <b>النقطة + الشرطة</b>: لهذا الجهد (2,23 V) درجة خاصة به، فيعرف بيب أن الزرّين مضغوطان. لكن انتبه: زرّ GO يصل السلك بـ 0 فولت، لذلك <b>GO يفوز دائمًا</b>، وبعض الأزواج تخدع بيب. جرّب بخانة الاختيار!</p>"),
("<summary>Calcul pour les grands : la touche 3 (LEFT)</summary><p>Sans la résistance de 100 kΩ : 3,3 × 2 / 13,5 = 0,49 V (la chaîne fait 12 × 1 kΩ + 1,5 kΩ = 13,5 kΩ). Le voltmètre montre 0,54 V : la 100 kΩ, reliée au 3,3 V, remonte un peu la tension.</p>",
 "<summary>Maths for older kids: key 3 (LEFT)</summary><p>Without the 100 kΩ resistor: 3.3 × 2 / 13.5 = 0.49 V (the chain is 12 × 1 kΩ + 1.5 kΩ = 13.5 kΩ). The voltmeter shows 0.54 V: the 100 kΩ, tied to 3.3 V, lifts the voltage a little.</p>",
 "<summary>حساب للكبار: الزر 3 (LEFT)</summary><p>بدون مقاومة 100 kΩ: 3,3 × 2 / 13,5 = 0,49 V (السلسلة 12 × 1 kΩ + 1,5 kΩ = 13,5 kΩ). الفولتمتر يُظهر 0,54 V: مقاومة 100 kΩ الموصولة بـ 3,3 V ترفع الجهد قليلًا.</p>"),
# ---- mission 4
("<h2>Les autres secrets de la carte</h2>", "<h2>The board's other secrets</h2>", "<h2>أسرار أخرى في اللوحة</h2>"),
("Clique sur chaque carte pour voir le secret en action.", "Click each card to see the secret in action.", "اضغط على كل بطاقة لترى السرّ وهو يعمل."),
('aria-label="Deux sources et une diode"', 'aria-label="Two sources and one diode"', 'aria-label="مصدران وصمّام ثنائي واحد"'),
("<h3>Les portes à sens unique</h3>", "<h3>One-way doors</h3>", "<h3>أبواب في اتجاه واحد</h3>"),
("La carte marche avec l'<b>USB-C</b> de la puce ou avec <b>3 piles</b>. Les piles passent par une <b>diode</b> : une porte qui ne s'ouvre que dans un sens. Quand les deux sont là, l'USB (5 V) est plus fort : la diode se ferme et l'USB ne peut pas pousser du courant dans les piles (dangereux).",
 "The board runs on the chip's <b>USB-C</b> or on <b>3 batteries</b>. The batteries go through a <b>diode</b>: a door that only opens one way. When both are there, USB (5 V) is stronger: the diode closes and USB cannot push current into the batteries (dangerous).",
 "تعمل اللوحة بمنفذ <b>USB-C</b> الخاص بالشريحة أو بـ<b>3 بطاريات</b>. تمرّ البطاريات عبر <b>صمّام ثنائي</b>: باب لا يُفتح إلا في اتجاه واحد. عندما يكون الاثنان موجودين، يكون USB (5 فولت) أقوى: يُغلق الصمّام ولا يستطيع USB دفع التيار إلى البطاريات (خطر)."),
('<button data-src="bat">Piles</button><button data-src="both">Les deux</button>', '<button data-src="bat">Batteries</button><button data-src="both">Both</button>', '<button data-src="bat">البطاريات</button><button data-src="both">الاثنان</button>'),
('aria-label="Onde du buzzer"', 'aria-label="Buzzer wave"', 'aria-label="موجة الطنّان"'),
("<h3>Le buzzer et son robinet</h3>", "<h3>The buzzer and its tap</h3>", "<h3>الطنّان وصنبوره</h3>"),
("Ma broche est trop faible pour faire chanter le buzzer. Elle commande un <b>transistor</b>, un robinet électrique : un petit signal ouvre et ferme un gros courant. Plus il s'ouvre et se ferme vite, plus la note est <b>aiguë</b>.",
 "My pin is too weak to make the buzzer sing. It drives a <b>transistor</b>, an electric tap: a small signal opens and closes a big current. The faster it opens and closes, the <b>higher</b> the note.",
 "منفذي أضعف من أن يجعل الطنّان يُغنّي. فهو يتحكّم في <b>ترانزستور</b>، أي صنبور كهربائي: إشارة صغيرة تفتح وتُغلق تيارًا كبيرًا. كلما فُتح وأُغلق بسرعة أكبر، صارت النغمة <b>أحدّ</b>."),
('aria-label="Fréquence"', 'aria-label="Frequency"', 'aria-label="التردّد"'),
('<button id="play">Écouter</button>', '<button id="play">Listen</button>', '<button id="play">استمع</button>'),
('aria-label="NeoPixels qui se passent les couleurs"', 'aria-label="NeoPixels passing colours along"', 'aria-label="مصابيح NeoPixel تتناقل الألوان"'),
("<h3>Les NeoPixels se passent le message</h3>", "<h3>NeoPixels pass the message on</h3>", "<h3>مصابيح NeoPixel تتناقل الرسالة</h3>"),
("Un seul fil pour 6 lampes de toutes les couleurs ! La première garde sa couleur et passe la suite à la deuxième, comme un message qu'on fait circuler dans une file.",
 "One single wire for 6 lamps of any colour! The first keeps its colour and passes the rest to the second, like a message passed down a line.",
 "سلك واحد لستة مصابيح بكل الألوان! الأول يحتفظ بلونه ويمرّر الباقي إلى الثاني، مثل رسالة نتناقلها في طابور."),
('<button id="neogo">Envoyer des couleurs</button>', '<button id="neogo">Send colours</button>', '<button id="neogo">أرسل الألوان</button>'),
('aria-label="Bus I2C vers l\'écran"', 'aria-label="I2C bus to the screen"', 'aria-label="ناقل I2C نحو الشاشة"'),
("<h3>L'écran et ses deux fils</h3>", "<h3>The screen and its two wires</h3>", "<h3>الشاشة وسلكاها</h3>"),
("L'écran parle avec moi par le bus <b>I2C</b> : un fil d'<b>horloge</b> (SCL) qui bat la mesure, un fil de <b>données</b> (SDA). Chaque message commence par l'<b>adresse</b> de l'écran, 0x3C, comme sur une enveloppe.",
 "The screen talks to me over the <b>I2C</b> bus: a <b>clock</b> wire (SCL) that beats time, and a <b>data</b> wire (SDA). Each message starts with the screen's <b>address</b>, 0x3C, like on an envelope.",
 "تتحدّث الشاشة معي عبر ناقل <b>I2C</b>: سلك <b>الساعة</b> (SCL) الذي يضبط الإيقاع، وسلك <b>البيانات</b> (SDA). كل رسالة تبدأ بـ<b>عنوان</b> الشاشة 0x3C، كما على الظرف."),
('<button id="i2cgo">Envoyer « HELLO »</button>', '<button id="i2cgo">Send "HELLO"</button>', '<button id="i2cgo">أرسل «HELLO»</button>'),
('aria-label="Antenne Wi-Fi"', 'aria-label="Wi-Fi antenna"', 'aria-label="هوائي Wi-Fi"'),
("<h3>Laisser respirer l'antenne</h3>", "<h3>Let the antenna breathe</h3>", "<h3>دع الهوائي يتنفّس</h3>"),
("J'ai une antenne Wi-Fi gravée sur ma carte. Le métal tout près (piles, cuivre) bloque les ondes. On a laissé une <b>zone vide</b> sous l'antenne.",
 "I have a Wi-Fi antenna printed on my board. Metal close by (batteries, copper) blocks the waves. We left an <b>empty zone</b> under the antenna.",
 "عندي هوائي Wi-Fi مطبوع على لوحتي. المعدن القريب (البطاريات، النحاس) يحجب الموجات. لذلك تركنا <b>منطقة فارغة</b> تحت الهوائي."),
('<button id="antok" class="on">Zone vide</button><button id="antko">Piles collées</button>', '<button id="antok" class="on">Empty zone</button><button id="antko">Batteries close</button>', '<button id="antok" class="on">منطقة فارغة</button><button id="antko">بطاريات ملتصقة</button>'),
('aria-label="Bouton rotatif et tension"', 'aria-label="Rotary knob and voltage"', 'aria-label="زرّ دوّار وجهد"'),
("<h3>Les boutons qui tournent</h3>", "<h3>The turning knobs</h3>", "<h3>الأزرار الدوّارة</h3>"),
("Un potentiomètre donne une tension qui suit l'angle. Mon voltmètre ne lit pas plus de 2,5 V : une résistance de 3,3 kΩ au-dessus garde le maximum à 2,48 V.",
 "A potentiometer gives a voltage that follows the angle. My voltmeter cannot read above 2.5 V, so a 3.3 kΩ resistor on top keeps the maximum at 2.48 V.",
 "المقياس الدوّار يُعطي جهدًا يتبع الزاوية. الفولتمتر عندي لا يقرأ أكثر من 2,5 V، لذلك مقاومة 3,3 kΩ في الأعلى تُبقي الحدّ الأقصى عند 2,48 V."),
('aria-label="Angle du bouton"', 'aria-label="Knob angle"', 'aria-label="زاوية الزر"'),
# ---- mission 5
("<h2>La carte dans le simulateur</h2>", "<h2>The board in the simulator</h2>", "<h2>اللوحة في المحاكي</h2>"),
("Voici ma carte, dessinée à partir de son vrai fichier. Elle marche comme la vraie : les lampes, l'écran, le buzzer et les touches. Le panneau de <b>mesures</b> montre ce que je vois : la tension du fil des touches et l'état des 6 fils (H, L ou Z).",
 "Here is my board, drawn from its real design file. It works like the real one: the lamps, the screen, the buzzer and the keys. The <b>measurements</b> panel shows what I see: the voltage on the key wire and the state of the 6 wires (H, L or Z).",
 "هذه لوحتي، مرسومة من ملفّ تصميمها الحقيقي. تعمل مثل اللوحة الحقيقية: المصابيح والشاشة والطنّان والأزرار. لوحة <b>القياسات</b> تُظهر ما أراه: جهد سلك الأزرار وحالة الأسلاك الستة (H أو L أو Z)."),
("<b>1</b>Allume les <b>piles</b> avec l'interrupteur et regarde l'écran se réveiller.",
 "<b>1</b>Switch the <b>batteries</b> on and watch the screen wake up.",
 "<b>1</b>شغّل <b>البطاريات</b> بالمفتاح وشاهد الشاشة تستيقظ."),
("<b>2</b>Appuie sur la touche <b>1 GO</b> : regarde l'écran, les lampes et la tension dans les mesures.",
 "<b>2</b>Press key <b>1 GO</b>: watch the screen, the lamps and the voltage in the measurements.",
 "<b>2</b>اضغط على الزر <b>1 GO</b>: راقب الشاشة والمصابيح والجهد في القياسات."),
("<b>3</b>Tape <b>S O S</b> avec POINT et TRAIT. Pendant ce temps, regarde quels fils passent en <b>H</b> et en <b>L</b>.",
 "<b>3</b>Key in <b>S O S</b> with DOT and DASH. Meanwhile, watch which wires go <b>H</b> and <b>L</b>.",
 "<b>3</b>اكتب <b>S O S</b> بزرّي النقطة والشرطة. وفي الأثناء، راقب أيّ الأسلاك تصير <b>H</b> وأيّها <b>L</b>."),
("<b>4</b>Appuie sur POINT et TRAIT <b>en même temps</b> : que dit le panneau de mesures ?",
 "<b>4</b>Press DOT and DASH <b>at the same time</b>: what does the measurements panel say?",
 "<b>4</b>اضغط على النقطة والشرطة <b>في الوقت نفسه</b>: ماذا تقول لوحة القياسات؟"),
("<b>5</b>Tourne le bouton <b>MENU</b>, passe en mode <b>QUIZ</b> et joue avec ton équipe.",
 "<b>5</b>Turn the <b>MENU</b> knob, switch to <b>QUIZ</b> mode and play with your team.",
 "<b>5</b>أدِر زرّ <b>MENU</b>، وانتقل إلى وضع <b>QUIZ</b> والعب مع فريقك."),
('<iframe id="sim" src="../simulator/index.html?lang=fr" title="Simulateur de la carte"',
 '<iframe id="sim" src="../simulator/index.html?lang=en" title="Board simulator"',
 '<iframe id="sim" src="../simulator/index.html?lang=ar" title="محاكي اللوحة"'),
('<a href="../simulator/index.html?lang=fr" target="_blank"><button>Ouvrir le simulateur en plein écran</button></a>',
 '<a href="../simulator/index.html?lang=en" target="_blank"><button>Open the simulator full screen</button></a>',
 '<a href="../simulator/index.html?lang=ar" target="_blank"><button>افتح المحاكي بملء الشاشة</button></a>'),
# ---- mission 6, leader, footer
("<h2>Les défis</h2>", "<h2>The challenges</h2>", "<h2>التحدّيات</h2>"),
("Coche chaque défi réussi. Ta barre de score monte !", "Tick each challenge you complete. Your score bar goes up!", "ضع علامة على كل تحدٍّ تنجح فيه. شريط نقاطك يرتفع!"),
("<h2>Pour l'animateur</h2>", "<h2>For the workshop leader</h2>", "<h2>للمنشّط</h2>"),
("Déroulé en 2 séances de 1 h 30, sans carte ni soudure : missions 1, 2 et 3 (séance 1), missions 4, 5 et 6 (séance 2). Un ordinateur ou une tablette pour 2 élèves, avec un casque ou le son bas. Tout se fait dans cette page et le simulateur.",
 "Runs in 2 sessions of 1 h 30, with no board and no soldering: missions 1, 2 and 3 (session 1), missions 4, 5 and 6 (session 2). One computer or tablet per 2 pupils, with headphones or the sound low. Everything happens in this page and the simulator.",
 "تجري الورشة في حصّتين مدّة كلٍّ منهما ساعة ونصف، بلا لوحة ولا لحام: المهام 1 و 2 و 3 (الحصّة 1)، والمهام 4 و 5 و 6 (الحصّة 2). حاسوب أو لوحة إلكترونية لكل تلميذين، مع سمّاعات أو صوت منخفض. كل شيء يجري في هذه الصفحة وفي المحاكي."),
("La carte n'est pas fabriquée : le simulateur la remplace, avec le même câblage. Les schémas de cette page sont tirés du fichier KiCad de la carte (positions des lampes, câblage des 6 fils, tensions des touches).",
 "The board is not manufactured: the simulator replaces it, with the same wiring. The diagrams on this page come from the board's KiCad file (lamp positions, wiring of the 6 wires, key voltages).",
 "اللوحة غير مُصنَّعة: المحاكي يحلّ محلّها بالتوصيلات نفسها. رسوم هذه الصفحة مأخوذة من ملف KiCad الخاص باللوحة (مواضع المصابيح، توصيل الأسلاك الستة، جهود الأزرار)."),
]

# Script text table: replaces the whole /*L*/ ... /*/L*/ block.
T += [
 ('Mise en route · 10 min',
  'Warm-up · 10 min',
  'البداية · 10 دقائق'),
 ('<h2>Le voyage d’un appui</h2>',
  '<h2>The journey of a key press</h2>',
  '<h2>رحلة ضغطة زر</h2>'),
 ('Quand tu appuies sur une touche, il se passe 7 choses en moins d’un clin d’œil. Suis le voyage étape par étape. Clique sur une boîte pour aller à sa mission.',
  'When you press a key, 7 things happen in less than a blink. Follow the journey step by step. Click a box to jump to its mission.',
  'عندما تضغط على زرّ، تحدث 7 أشياء في أقلّ من رمشة عين. تتبّع الرحلة خطوة بخطوة. اضغط على صندوق لتذهب إلى مهمّته.'),
 ('aria-label="Schéma de la carte : touches, puce, lampes, écran, buzzer, NeoPixels"',
  'aria-label="Board diagram: keys, chip, lamps, screen, buzzer, NeoPixels"',
  'aria-label="مخطّط اللوحة: الأزرار، الشريحة، المصابيح، الشاشة، الطنّان، NeoPixels"'),
 ('aria-live="polite">Appuie sur « Suivre un appui ».</p>',
  'aria-live="polite">Press “Follow a key press”.</p>',
  'aria-live="polite">اضغط على «تتبّع ضغطة زر».</p>'),
 ('<button id="flowgo">Suivre un appui</button><button id="flownext">Étape suivante</button>',
  '<button id="flowgo">Follow a key press</button><button id="flownext">Next step</button>',
  '<button id="flowgo">تتبّع ضغطة زر</button><button id="flownext">الخطوة التالية</button>'),
 ('<h3 style="font-size:18px">Le rythme du Morse</h3>',
  '<h3 style="font-size:18px">The rhythm of Morse</h3>',
  '<h3 style="font-size:18px">إيقاع مورس</h3>'),
 ('aria-label="Rythme du mot joué"',
  'aria-label="Rhythm of the word being played"',
  'aria-label="إيقاع الكلمة المعزوفة"'),
 ('<b>1 unité</b> = un point. Un trait = 3 unités. Silence : 1 unité entre deux signes, 3 entre deux lettres, 7 entre deux mots.',
  '<b>1 unit</b> = one dot. A dash = 3 units. Silence: 1 unit between two signs, 3 between two letters, 7 between two words.',
  '<b>وحدة واحدة</b> = نقطة. الشرطة = 3 وحدات. الصمت: وحدة بين إشارتين، 3 بين حرفين، 7 بين كلمتين.'),
 ('<h3>Et avec plus de fils ?</h3>',
  '<h3>And with more wires?</h3>',
  '<h3>وماذا لو زدنا الأسلاك؟</h3>'),
 ('Avec un fil par lampe, il faut autant de fils que de lampes. Avec le charlieplexing, <b>n</b> fils allument jusqu’à <b>n × (n − 1)</b> lampes. Bouge le curseur !',
  'With one wire per lamp, you need as many wires as lamps. With charlieplexing, <b>n</b> wires light up to <b>n × (n − 1)</b> lamps. Move the slider!',
  'بسلك لكل مصباح، نحتاج عدد أسلاك يساوي عدد المصابيح. مع الـ charlieplexing، تُضيء <b>n</b> أسلاك حتى <b dir="ltr">n × (n − 1)</b> مصباحًا. حرّك المؤشّر!'),
 ('<label for="nw"><b>Nombre de fils</b></label>',
  '<label for="nw"><b>Number of wires</b></label>',
  '<label for="nw"><b>عدد الأسلاك</b></label>'),
 ('<div>Un fil par lampe</div>',
  '<div>One wire per lamp</div>',
  '<div>سلك لكل مصباح</div>'),
 ('aria-label="Fils et lampes du charlieplexing"',
  'aria-label="Charlieplexing wires and lamps"',
  'aria-label="أسلاك ومصابيح الـ charlieplexing"'),
]

T += [
("Télécharger l’atelier", "Download the workshop", "تنزيل الورشة"),
("Tout est libre et gratuit. Imprime le livret de l’atelier, ou prends le paquet complet pour travailler sans Internet.",
 "Everything is free and open. Print the workshop booklet, or take the full package to work without the Internet.",
 "كل شيء مجاني ومفتوح. اطبع كتيّب الورشة، أو خذ الحزمة الكاملة للعمل دون إنترنت."),
("Paquet complet (.zip)", "Full package (.zip)", "الحزمة الكاملة (.zip)"),
("Fichiers sur GitHub", "Files on GitHub", "الملفات على GitHub"),
("Licences libres : carte CERN-OHL-P-2.0, code MIT, documents et vidéos CC BY 4.0. © WORKSHOP DIY.",
 "Open licences: board CERN-OHL-P-2.0, code MIT, documents and videos CC BY 4.0. © WORKSHOP DIY.",
 "تراخيص مفتوحة: اللوحة CERN-OHL-P-2.0، الشيفرة MIT، الوثائق والفيديوهات CC BY 4.0. © WORKSHOP DIY."),
("Scanne pour ouvrir le site", "Scan to open the website", "امسح الرمز لفتح الموقع"),
]
L_EN = r'''/*L*/const L = {
  dec: ".", letter: "Letter ", start: "Start", wire: "wire ", lit: n => "letter " + n, litStart: "start",
  cpnote: (n, a, c) => `For ${n === "START" ? "the start lamp" : "letter <b>" + n + "</b>"}: wire ${a} pushes (H), wire ${c} swallows (L), the other 4 wires float (Z). The yellow dots show the path of the current.`,
  perSec: f => f + " lamp" + (f > 1 ? "s" : "") + " per second",
  slow: "Slow: you see one lamp at a time.", mid: "Faster: it flickers, you start to see the path.", fast: "Very fast: your eye sees the whole path lit! That is what the board does.",
  dot: "DOT", dash: "DASH", key: "Key ", res13: "12 × 1 kΩ + 1 × 1.5 kΩ", measure: "measuring wire (GPIO0)",
  none: "No key: the wire is pulled all the way up. Above 2.5 V, Bip knows no key is pressed.", reads: k => "Bip reads: it is key <b>" + k + "</b>!", lost: "Bip is lost: <b>between two steps</b>. He ignores the reading.",
  bat3: "3 batteries", bat: "batteries", diodes: "diode: current only flows to the right",
  onoff: f => "open / closed, " + f + " times per second", transistor: "the transistor", neo: "each lamp keeps the 1st colour and passes on the rest",
  chip: "chip", addr: "screen address: 0x3C", antBad: "the waves are blocked: shorter range", antOk: "the waves travel far", potMax: "maximum 2.48 V",
  fl: {keys:"10 keys", power:"batteries or USB-C", chip:"chip", tree:"27 lamps", oled:"screen", buz:"buzzer", neo:"6 NeoPixels", wire:"measuring wire", six:"6 wires", on:"power OK",
    hint:"Press “Follow a key press”.",
    steps:["You press the DASH key. The batteries (or USB-C) power the whole board.", "The key connects one step of the ladder to the measuring wire: 2.35 V.",
      "The chip measures 2349 mV and recognises the step: it is DASH!", "It sets one wire to H and another to L: lamp T lights up red.",
      "At the same time it opens and closes the transistor 700 times per second: beeep!", "It writes the letter on the screen over the 2 I2C wires.",
      "And it sends colours to the NeoPixels over a single wire."]},
  cell: "3.3 V battery", resw: "resistor", ledI: (ma, r) => ma + " mA with " + r + " Ω", ledOff: "LED turned around: 0 mA, the door is closed",
  adcTop: "Above 2.5 V: the ruler is full, no key", adcKey: k => "This is the step of key <b>" + k + "</b>", adcNone: "Between two steps: no key",
  qok: "Well done!", qko: "Not quite…", qend: (n, t) => "Score: " + n + " / " + t, qagain: "Play again",
  quiz: [
    {q:"Which letter is · — ?", a:["E", "A", "N", "T"], ok:1, why:"Dot: we go to E. Dash: we arrive at A."},
    {q:"How many lamps can 6 wires light with charlieplexing?", a:["6", "12", "30", "36"], ok:2, why:"6 × 5 = 30. The board uses 27."},
    {q:"What does an LED do when it is fitted backwards?", a:["It shines brighter", "It does not light up", "It changes colour"], ok:1, why:"It is a one-way door: the current cannot get through."},
    {q:"How many wires are needed to read the 10 keys?", a:["1", "2", "10"], ok:0, why:"Only one: each key gives a different voltage."},
    {q:"What is the buzzer transistor for?", a:["Making light", "Opening and closing the current very fast", "Measuring the voltage"], ok:1, why:"It is an electric tap: 700 times per second makes a note."},
    {q:"What is the code for SOS?", a:["··· ——— ···", "——— ··· ———", "·—· ·—·"], ok:0, why:"S = three dots, O = three dashes."}
  ],
  units: n => n + " units", lamps: n => n + " lamp" + (n > 1 ? "s" : ""),
  ch: ["Write my name in Morse in the simulator", "Find the path of Q without looking", "Score 8 out of 10 in the QUIZ",
    "Explain to a friend why 6 wires are enough", "Say which voltage the STOP key gives", "Find which wires are H and L when R lights up",
    "Light every letter from A to Z", "Decode by ear a word sent by the other team", "Change the speed and the buzzer note in the menu"]
};/*/L*/'''
L_AR = r'''/*L*/const L = {
  dec: ",", letter: "الحرف ", start: "البداية", wire: "سلك ", lit: n => "الحرف " + n, litStart: "البداية",
  cpnote: (n, a, c) => `${n === "START" ? "لمصباح البداية" : "للحرف <b>" + n + "</b>"}: السلك ${a} يدفع (H)، والسلك ${c} يبتلع (L)، والأسلاك الأربعة الأخرى تطفو (Z). النقاط الصفراء تُظهر مسار التيار.`,
  perSec: f => f + " مصباح في الثانية",
  slow: "ببطء: ترى مصباحًا واحدًا في كل مرة.", mid: "أسرع: يومض، وتبدأ برؤية المسار.", fast: "بسرعة كبيرة: عينك ترى المسار كلّه مُضاءً! هذا ما تفعله اللوحة.",
  dot: "نقطة", dash: "شرطة", key: "الزر ", res13: "12 × 1 kΩ + 1 × 1,5 kΩ", measure: "سلك القياس (GPIO0)",
  none: "لا زرّ مضغوط: السلك مسحوب إلى الأعلى. فوق 2.5 فولت يعرف بيب أنه لا يوجد زرّ مضغوط.", reads: k => "بيب يقرأ: إنه الزر <b>" + k + "</b>!", lost: "بيب تائه: <b>بين درجتين</b>. فيتجاهل القياس.",
  bat3: "3 بطاريات", bat: "بطاريات", diodes: "الصمّام: التيار يمرّ نحو اليمين فقط",
  onoff: f => "مفتوح / مغلق، " + f + " مرة في الثانية", transistor: "الترانزستور", neo: "كل مصباح يحتفظ باللون الأول ويمرّر الباقي",
  chip: "الشريحة", addr: "عنوان الشاشة: 0x3C", antBad: "الموجات محجوبة: المدى أقصر", antOk: "الموجات تذهب بعيدًا", potMax: "الحدّ الأقصى 2,48 V",
  fl: {keys:"10 أزرار", power:"بطاريات أو USB-C", chip:"الشريحة", tree:"27 مصباحًا", oled:"الشاشة", buz:"الطنّان", neo:"6 NeoPixels", wire:"سلك القياس", six:"6 أسلاك", on:"التيار جاهز",
    hint:"اضغط على «تتبّع ضغطة زر».",
    steps:["تضغط على زر الشرطة. البطاريات (أو USB-C) تغذّي اللوحة كلها.", "يصل الزر درجة من السلّم بسلك القياس: 2.35 فولت.",
      "تقيس الشريحة 2349 ميلي فولت وتتعرّف على الدرجة: إنها شرطة!", "تجعل سلكًا H وسلكًا آخر L: يُضيء المصباح T بالأحمر.",
      "وفي الوقت نفسه تفتح الترانزستور وتغلقه 700 مرة في الثانية: بيييب!", "تكتب الحرف على الشاشة عبر سلكَي I2C.",
      "وترسل ألوانًا إلى NeoPixels عبر سلك واحد."]},
  cell: "بطارية 3.3 فولت", resw: "مقاومة", ledI: (ma, r) => ma + " ميلي أمبير مع " + r + " Ω", ledOff: "المصباح مقلوب: 0 ميلي أمبير، الباب مغلق",
  adcTop: "فوق 2.5 فولت: المسطرة ممتلئة، لا يوجد زرّ", adcKey: k => "هذه درجة الزر <b>" + k + "</b>", adcNone: "بين درجتين: لا يوجد زرّ",
  qok: "أحسنت!", qko: "ليس تمامًا…", qend: (n, t) => "النتيجة: " + n + " / " + t, qagain: "العب من جديد",
  quiz: [
    {q:"أيّ حرف هو · — ؟", a:["E", "A", "N", "T"], ok:1, why:"نقطة: نذهب إلى E. شرطة: نصل إلى A."},
    {q:"كم مصباحًا يمكن إضاءته بستة أسلاك بطريقة charlieplexing؟", a:["6", "12", "30", "36"], ok:2, why:"6 × 5 = 30. اللوحة تستعمل 27."},
    {q:"ماذا يحدث لمصباح LED مركّب بالمقلوب؟", a:["يُضيء أقوى", "لا يُضيء", "يغيّر لونه"], ok:1, why:"إنه باب باتجاه واحد: التيار لا يمرّ."},
    {q:"كم سلكًا نحتاج لقراءة الأزرار العشرة؟", a:["1", "2", "10"], ok:0, why:"سلك واحد فقط: كل زرّ يعطي جهدًا مختلفًا."},
    {q:"ما فائدة ترانزستور الطنّان؟", a:["صنع الضوء", "فتح التيار وإغلاقه بسرعة كبيرة", "قياس الجهد"], ok:1, why:"إنه صنبور كهربائي: 700 مرة في الثانية تصنع نغمة."},
    {q:"ما شفرة SOS؟", a:["··· ——— ···", "——— ··· ———", "·—· ·—·"], ok:0, why:"S = ثلاث نقاط، O = ثلاث شرطات."}
  ],
  units: n => n + " وحدة", lamps: n => n + " مصباح",
  ch: ["أكتب اسمي بشفرة مورس في المحاكي", "أجد مسار Q دون أن أنظر", "أحصل على 8 من 10 في QUIZ",
    "أشرح لصديق لماذا تكفي 6 أسلاك", "أقول ما الجهد الذي يعطيه زرّ STOP", "أجد أيّ الأسلاك H وأيّها L عندما يُضيء R",
    "أُضيء كل الحروف من A إلى Z", "أفكّ بأذني كلمة أرسلها الفريق الآخر", "أغيّر السرعة ونغمة الطنّان في القائمة"]
};/*/L*/'''

AR_FONT = '<link href="https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@400;600;700&display=swap" rel="stylesheet">'


def build(lang):
    s = open(SRC, encoding="utf-8").read()
    i = 1 if lang == "en" else 2
    for row in sorted(T, key=lambda r: -len(r[0])):
        n = s.count(row[0])
        if n != 1:
            sys.exit(f"[{lang}] French piece found {n} times, update the table: {row[0][:80]}")
        s = s.replace(row[0], row[i])
    a, b = s.index("/*L*/"), s.index("/*/L*/") + len("/*/L*/")
    s = s[:a] + (L_EN if lang == "en" else L_AR) + s[b:]
    s = s.replace(' aria-current="page" title="Français">', ' title="Français">')
    s = s.replace(f'href="atelier_enfants_{lang}.html" lang="{lang}"', f'href="atelier_enfants_{lang}.html" lang="{lang}" aria-current="page"')
    if lang == "ar":
        s = s.replace('rel="stylesheet">', 'rel="stylesheet">\n' + AR_FONT, 1)
    out = os.path.join(DOCS, f"atelier_enfants_{lang}.html")
    open(out, "w", encoding="utf-8").write(s)
    # anything still French between tags or in quotes?
    body = s[s.index("<body>"):]
    body = re.sub(r"<script>.*?/\*L\*/", "", body, flags=re.S)
    left = sorted(set(re.findall(r"[^<>\"`]*[éèêàçôûîœ][^<>\"`]*", body)))
    left = [x.strip() for x in left if x.strip() and "Fran" not in x]
    print(out, "OK" if not left else "LEFT IN FRENCH: " + " | ".join(left[:12]))


for lang in ("en", "ar"):
    build(lang)
