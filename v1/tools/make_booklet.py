"""Printable workshop booklet (A4) in FR / EN / AR: HTML + PDF, with links and QR codes.

Writes docs/livret_<lang>.html, docs/pdf/learn_morse_atelier_<lang>.pdf and docs/pdf/qr_*.svg.
Diagrams are drawn from simulator/board.js (exported from the KiCad board), so run
tools/export_sim.py first when the board changes.
Needs: segno (pip install segno), Google Chrome or Microsoft Edge for the PDF.
Run:  python tools/make_booklet.py [fr|en|ar|all]
Safe to re-run: it only writes into docs/.
"""
import json, os, subprocess, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.normpath(os.path.join(HERE, ".."))
DOCS = os.path.join(V1, "docs")
PDF = os.path.join(DOCS, "pdf")
SITE = "https://abourdim.github.io/learn_morse/"
REPO = "https://github.com/abourdim/learn_morse"
SIM = SITE + "v1/simulator/"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "google-chrome", "chromium", "chromium-browser"]

s = open(os.path.join(V1, "simulator", "board.js"), encoding="utf-8").read()
B = json.loads(s[s.index("{"):s.rindex("}") + 1])
CODES = B["codes"]
BYC = {v: k for k, v in CODES.items()}
GREEN, RED, YEL, BLUE, GREY, INK = "#22b14c", "#e5281c", "#ffd400", "#2f7fe0", "#9aa0a6", "#1b1f24"


def esc(x):
    return html.escape(str(x), quote=False)


# ------------------------------------------------------------------ texts
TX = {
"fr": dict(
  dir="ltr", lang="fr", title="Mission Morse – le livret de l'atelier",
  sub="Atelier d'électronique pour collèges et lycées · 2 séances de 1 h 30 · sur simulateur",
  free="Gratuit et libre", freetxt="Tout ce projet est open source : la carte KiCad, le simulateur, les pages de l'atelier, ce livret et les vidéos. Tu peux le copier, l'utiliser en classe, le modifier et le partager.",
  qsite="Le site de l'atelier : simulateur, pages interactives, PDF", qrepo="Tous les fichiers (KiCad, code, documents)", qsim="Le simulateur de la carte",
  lic="Licences : carte (KiCad) CERN-OHL-P-2.0 · code (simulateur, scripts, firmware) MIT · documents, vidéos et images CC BY 4.0. © WORKSHOP DIY.",
  toc="Au programme", missions=["Le voyage d'un appui", "Le code secret", "27 lampes avec 6 fils", "10 touches sur un seul fil", "Les autres secrets de la carte", "La carte dans le simulateur", "Les défis"],
  times=["10 min", "20 min", "25 min", "25 min", "20 min", "30 min", "40 min"],
  s1="Séance 1 : missions 0 à 3", s2="Séance 2 : missions 4 à 6",
  m0t="Le voyage d'un appui", m0i="Quand tu appuies sur une touche, il se passe 7 choses en moins d'un clin d'œil :",
  fl=dict(keys="10 touches", power="piles ou USB-C", chip="puce ESP32-C3", tree="27 lampes", oled="écran", buz="buzzer", neo="6 NeoPixels", wire="fil de mesure", six="6 fils", dash="TRAIT"),
  steps=["Tu appuies sur la touche TRAIT. Les piles (ou l'USB-C) alimentent toute la carte.", "La touche relie une marche de l'escalier de résistances au fil de mesure : 2,35 V.",
         "La puce mesure 2349 mV et reconnaît la marche : c'est TRAIT !", "Elle met un fil en H et un autre en L : la lampe T s'allume en rouge.",
         "Elle ouvre et ferme le transistor du buzzer 700 fois par seconde : biiip !", "Elle écrit la lettre sur l'écran par les 2 fils du bus I2C.", "Elle envoie des couleurs aux NeoPixels sur un seul fil."],
  m1t="Mission 1 · Le code secret", m1i="En Morse, chaque lettre est faite de <b>points</b> (courts) et de <b>traits</b> (longs). Sur la carte, chaque lettre est au bout d'un chemin qui part du haut : un point va à droite, un trait va à gauche. Lampe <b style='color:#22b14c'>verte</b> = la lettre finit par un point, lampe <b style='color:#e5281c'>rouge</b> = elle finit par un trait.",
  treecap="L'arbre de la carte. En jaune : le chemin de R (· — ·).", alpha="L'alphabet Morse",
  rhy="Le rythme de SOS", rhyt="1 unité = un point. Un trait = 3 unités. Silence : 1 unité entre deux signes, 3 entre deux lettres, 7 entre deux mots.",
  units="unités", q1=["Quelle lettre fait · — · ?", "Écris ton prénom en Morse.", "Pourquoi E et T sont-ils si courts ?"],
  m2t="Mission 2 · 27 lampes avec seulement 6 fils", m2i="La puce n'a pas 27 sorties. L'astuce s'appelle le <b>charlieplexing</b>. Chaque fil peut faire 3 choses : <b style='color:#e5281c'>H</b> (il pousse le courant, 3,3 V), <b style='color:#2f7fe0'>L</b> (il l'avale, 0 V) ou <b>Z</b> (il flotte, comme débranché). Une lampe ne s'allume que si le courant va dans le bon sens : du fil H vers le fil L.",
  cpcap="La lettre R : le fil 3 pousse (H), le fil 2 avale (L), les 4 autres flottent (Z).", wire="fil", gridt="Le tableau secret : ligne = fil H, colonne = fil L",
  gridn="La diagonale est vide : un fil ne peut pas pousser et avaler en même temps. 6 × 5 = 30 cases, 27 lampes.",
  magic="Le tour de magie : on n'allume qu'une lampe à la fois, mais très vite, chacune son tour. L'œil garde la lumière un instant : il voit tout le chemin allumé.",
  moret="Et avec plus de fils ?", morec=["Fils", "Un fil par lampe", "Charlieplexing"], lamps="lampes",
  m3t="Mission 3 · 10 touches sur un seul fil", m3i="Pour lire 10 touches, il faudrait 10 fils. Ici, il y en a <b>un seul</b> ! Un <b>escalier électrique</b> de 13 résistances identiques va de 0 V à 3,3 V. Chaque touche relie une marche au fil de mesure. La puce mesure la tension et sait quelle marche, donc quelle touche.",
  ladcap="L'escalier de 13 résistances : 12 de 1 kΩ, et 1,5 kΩ entre POINT et TRAIT. Une résistance de 100 kΩ tire le fil vers 3,3 V quand rien n'est appuyé.",
  kt=["Touche", "Tension", "mV"], none="aucune", key="touche", dot="POINT", dashk="TRAIT",
  two="Deux touches à la fois ? Souvent, la tension tombe entre deux marches et le programme l'ignore. Sauf POINT + TRAIT : cette tension (2,23 V) a sa propre marche, le programme lit les deux touches. Mais GO relie le fil au 0 V : GO gagne toujours, et quelques paires trompent le programme.",
  m4t="Mission 4 · Les autres secrets de la carte",
  sec=[("Une porte à sens unique", "La carte marche avec l'USB-C de la puce ou avec 3 piles AAA. Les piles passent par une diode : quand l'USB (5 V) est branché, la diode se ferme et l'USB ne peut pas pousser du courant dans les piles."),
       ("Le buzzer et son robinet", "La broche de la puce est trop faible pour le buzzer. Elle commande un transistor MOSFET, un robinet électrique : il s'ouvre et se ferme 700 fois par seconde pour faire une note de 700 Hz."),
       ("Les NeoPixels se passent le message", "Un seul fil pour 6 lampes de toutes les couleurs : la première garde sa couleur et passe la suite à la deuxième, comme un message dans une file."),
       ("L'écran et ses deux fils", "Le bus I2C : un fil d'horloge (SCL) qui bat la mesure et un fil de données (SDA). Chaque message commence par l'adresse de l'écran, 0x3C."),
       ("Laisser respirer l'antenne", "L'antenne Wi-Fi est gravée sur la puce. Le métal tout près (piles, cuivre) bloque les ondes : on a laissé une zone vide dessous."),
       ("Les boutons qui tournent", "Un potentiomètre donne une tension qui suit l'angle. La puce ne lit pas plus de 2,5 V : une résistance de 3,3 kΩ garde le maximum à 2,48 V.")],
  m5t="Mission 5 · La carte dans le simulateur", m5i="Le simulateur est dessiné à partir du vrai fichier de la carte. Il marche comme elle : lampes, écran, buzzer, touches, et un panneau de mesures qui montre les fils H, L, Z et les tensions.",
  m5s=["Allume les piles avec l'interrupteur et regarde l'écran se réveiller.", "Appuie sur la touche 1 GO : regarde l'écran, les lampes et la tension.", "Tape S O S avec POINT et TRAIT. Quels fils passent en H et en L ?", "Appuie sur POINT et TRAIT en même temps : que dit le panneau de mesures ?", "Tourne le bouton MENU, passe en mode QUIZ et joue avec ton équipe."],
  m6t="Mission 6 · Les défis", ch=["Écrire mon prénom en Morse dans le simulateur", "Trouver le chemin de Q sans regarder", "Gagner 8 sur 10 au QUIZ", "Expliquer à un copain pourquoi 6 fils suffisent", "Dire quelle tension donne la touche STOP", "Trouver quels fils sont H et L quand R s'allume", "Allumer toutes les lettres de A à Z", "Décoder à l'oreille un mot envoyé par l'autre équipe", "Changer la vitesse et la note du buzzer dans le menu"],
  ans="Réponses", ansl=["· — · = R : point (E), trait (A), point (R).", "E et T sont les lettres les plus fréquentes en anglais : elles ont reçu les codes les plus courts.", "Avec 7 fils : 7 × 6 = 42 lampes.", "STOP = touche 5 : environ 1,08 V.", "R : fil 3 en H, fil 2 en L."],
  anim="Pour l'animateur", animt="2 séances de 1 h 30, sans carte ni soudure : un ordinateur ou une tablette pour 2 élèves, avec un casque ou le son bas. Les pages interactives et le simulateur marchent dans le navigateur, sans rien installer, aussi hors ligne avec le paquet .zip.",
  page="page"),
"en": dict(
  dir="ltr", lang="en", title="Mission Morse – workshop booklet",
  sub="Electronics workshop for ages 11–18 · 2 sessions of 1 h 30 · on the simulator",
  free="Free and open", freetxt="This whole project is open source: the KiCad board, the simulator, the workshop pages, this booklet and the videos. You may copy it, use it in class, change it and share it.",
  qsite="Workshop website: simulator, interactive pages, PDF", qrepo="All the files (KiCad, code, documents)", qsim="The board simulator",
  lic="Licences: board (KiCad) CERN-OHL-P-2.0 · code (simulator, scripts, firmware) MIT · documents, videos and images CC BY 4.0. © WORKSHOP DIY.",
  toc="What we will do", missions=["The journey of a key press", "The secret code", "27 lamps with 6 wires", "10 keys on one wire", "More secrets of the board", "The board in the simulator", "Challenges"],
  times=["10 min", "20 min", "25 min", "25 min", "20 min", "30 min", "40 min"],
  s1="Session 1: missions 0 to 3", s2="Session 2: missions 4 to 6",
  m0t="The journey of a key press", m0i="When you press a key, 7 things happen in less than a blink:",
  fl=dict(keys="10 keys", power="batteries or USB-C", chip="ESP32-C3 chip", tree="27 lamps", oled="screen", buz="buzzer", neo="6 NeoPixels", wire="measuring wire", six="6 wires", dash="DASH"),
  steps=["You press the DASH key. The batteries (or USB-C) power the whole board.", "The key connects one step of the resistor ladder to the measuring wire: 2.35 V.",
         "The chip measures 2349 mV and recognises the step: it is DASH!", "It sets one wire to H and another to L: lamp T lights up red.",
         "It opens and closes the buzzer transistor 700 times per second: beeep!", "It writes the letter on the screen over the 2 wires of the I2C bus.", "It sends colours to the NeoPixels over a single wire."],
  m1t="Mission 1 · The secret code", m1i="In Morse, every letter is made of <b>dots</b> (short) and <b>dashes</b> (long). On the board, each letter sits at the end of a path starting at the top: a dot goes right, a dash goes left. <b style='color:#22b14c'>Green</b> lamp = the letter ends with a dot, <b style='color:#e5281c'>red</b> lamp = it ends with a dash.",
  treecap="The board's tree. In yellow: the path of R (· — ·).", alpha="The Morse alphabet",
  rhy="The rhythm of SOS", rhyt="1 unit = one dot. A dash = 3 units. Silence: 1 unit between two signs, 3 between two letters, 7 between two words.",
  units="units", q1=["Which letter is · — · ?", "Write your name in Morse.", "Why are E and T so short?"],
  m2t="Mission 2 · 27 lamps with only 6 wires", m2i="The chip does not have 27 outputs. The trick is called <b>charlieplexing</b>. Each wire can do 3 things: <b style='color:#e5281c'>H</b> (pushes current, 3.3 V), <b style='color:#2f7fe0'>L</b> (swallows it, 0 V) or <b>Z</b> (floats, as if unplugged). A lamp only lights when current flows the right way: from the H wire to the L wire.",
  cpcap="Letter R: wire 3 pushes (H), wire 2 swallows (L), the 4 others float (Z).", wire="wire", gridt="The secret table: row = H wire, column = L wire",
  gridn="The diagonal is empty: a wire cannot push and swallow at the same time. 6 × 5 = 30 cells, 27 lamps.",
  magic="The magic trick: only one lamp is lit at a time, but very fast, each in turn. The eye keeps the light for a moment: it sees the whole path lit.",
  moret="And with more wires?", morec=["Wires", "One wire per lamp", "Charlieplexing"], lamps="lamps",
  m3t="Mission 3 · 10 keys on one wire", m3i="Reading 10 keys would need 10 wires. Here there is <b>only one</b>! An <b>electric staircase</b> of 13 identical resistors goes from 0 V to 3.3 V. Each key connects one step to the measuring wire. The chip measures the voltage and knows which step, so which key.",
  ladcap="The staircase of 13 resistors: twelve of 1 kΩ, and 1.5 kΩ between DOT and DASH. A 100 kΩ resistor pulls the wire up to 3.3 V when nothing is pressed.",
  kt=["Key", "Voltage", "mV"], none="none", key="key", dot="DOT", dashk="DASH",
  two="Two keys at once? Often the voltage lands between two steps and the program ignores it. Except DOT + DASH: that voltage (2.23 V) has a step of its own, so the program reads both keys. But GO connects the wire to 0 V: GO always wins, and a few pairs fool the program.",
  m4t="Mission 4 · More secrets of the board",
  sec=[("A one-way door", "The board runs on the chip's USB-C or on 3 AAA batteries. The batteries go through a diode: when USB (5 V) is plugged in, the diode closes and USB cannot push current into the batteries."),
       ("The buzzer and its tap", "The chip's pin is too weak for the buzzer. It drives a MOSFET transistor, an electric tap: it opens and closes 700 times per second to play a 700 Hz note."),
       ("NeoPixels pass the message on", "One wire for 6 lamps of any colour: the first keeps its colour and passes the rest to the second, like a message passed along a queue."),
       ("The screen and its two wires", "The I2C bus: a clock wire (SCL) that beats time and a data wire (SDA). Each message starts with the screen's address, 0x3C."),
       ("Let the antenna breathe", "The Wi-Fi antenna is printed on the chip board. Metal close by (batteries, copper) blocks the waves: an empty area was left under it."),
       ("Knobs that turn", "A potentiometer gives a voltage that follows the angle. The chip reads at most 2.5 V: a 3.3 kΩ resistor keeps the maximum at 2.48 V.")],
  m5t="Mission 5 · The board in the simulator", m5i="The simulator is drawn from the real board file. It works like the board: lamps, screen, buzzer, keys, and a measurements panel showing the H, L, Z wires and the voltages.",
  m5s=["Switch the batteries on and watch the screen wake up.", "Press key 1 GO: look at the screen, the lamps and the voltage.", "Type S O S with DOT and DASH. Which wires go H and L?", "Press DOT and DASH at the same time: what does the measurements panel say?", "Turn the MENU knob, switch to QUIZ mode and play with your team."],
  m6t="Mission 6 · Challenges", ch=["Write my name in Morse in the simulator", "Find the path of Q without looking", "Score 8 out of 10 in the QUIZ", "Explain to a friend why 6 wires are enough", "Say which voltage the STOP key gives", "Find which wires are H and L when R lights", "Light every letter from A to Z", "Decode by ear a word sent by the other team", "Change the speed and the buzzer note in the menu"],
  ans="Answers", ansl=["· — · = R: dot (E), dash (A), dot (R).", "E and T are the most common letters in English: they got the shortest codes.", "With 7 wires: 7 × 6 = 42 lamps.", "STOP = key 5: about 1.08 V.", "R: wire 3 H, wire 2 L."],
  anim="For the teacher", animt="2 sessions of 1 h 30, no board and no soldering: one computer or tablet for 2 pupils, with headphones or low sound. The interactive pages and the simulator run in the browser with nothing to install, also offline with the .zip package.",
  page="page"),
"ar": dict(
  dir="rtl", lang="ar", title="مهمة مورس – كتيّب الورشة",
  sub="ورشة إلكترونيات للإعدادي والثانوي · حصّتان من ساعة ونصف · على المحاكي",
  free="مجاني ومفتوح", freetxt="هذا المشروع كلّه مفتوح المصدر: لوحة KiCad، والمحاكي، وصفحات الورشة، وهذا الكتيّب، والفيديوهات. يمكنك نسخه واستعماله في القسم وتعديله ومشاركته.",
  qsite="موقع الورشة: المحاكي، الصفحات التفاعلية، ملفات PDF", qrepo="كل الملفات (KiCad، الشيفرة، الوثائق)", qsim="محاكي اللوحة",
  lic="التراخيص: اللوحة (KiCad) CERN-OHL-P-2.0 · الشيفرة (المحاكي، السكربتات، البرنامج) MIT · الوثائق والفيديوهات والصور CC BY 4.0. © WORKSHOP DIY.",
  toc="البرنامج", missions=["رحلة ضغطة زر", "الشفرة السرّية", "27 مصباحًا بستة أسلاك", "10 أزرار على سلك واحد", "أسرار أخرى في اللوحة", "اللوحة في المحاكي", "التحدّيات"],
  times=["10 دقائق", "20 دقيقة", "25 دقيقة", "25 دقيقة", "20 دقيقة", "30 دقيقة", "40 دقيقة"],
  s1="الحصّة 1: المهام من 0 إلى 3", s2="الحصّة 2: المهام من 4 إلى 6",
  m0t="رحلة ضغطة زر", m0i="عندما تضغط على زرّ، تحدث 7 أشياء في أقلّ من رمشة عين:",
  fl=dict(keys="10 أزرار", power="بطاريات أو USB-C", chip="شريحة ESP32-C3", tree="27 مصباحًا", oled="الشاشة", buz="الطنّان", neo="6 NeoPixels", wire="سلك القياس", six="6 أسلاك", dash="شرطة"),
  steps=["تضغط على زرّ الشرطة. البطاريات (أو USB-C) تغذّي اللوحة كلها.", "يصل الزرّ درجة من سلّم المقاومات بسلك القياس: 2.35 فولت.",
         "تقيس الشريحة 2349 ميلي فولت وتتعرّف على الدرجة: إنها شرطة!", "تجعل سلكًا H وسلكًا آخر L: يُضيء المصباح T بالأحمر.",
         "تفتح ترانزستور الطنّان وتغلقه 700 مرة في الثانية: بيييب!", "تكتب الحرف على الشاشة عبر سلكَي ناقل I2C.", "ترسل ألوانًا إلى NeoPixels عبر سلك واحد."],
  m1t="المهمة 1 · الشفرة السرّية", m1i="في شفرة مورس، كل حرف مكوَّن من <b>نقاط</b> (قصيرة) و<b>شرطات</b> (طويلة). على اللوحة، كل حرف في نهاية مسار يبدأ من الأعلى: النقطة تذهب يمينًا والشرطة تذهب يسارًا. المصباح <b style='color:#22b14c'>الأخضر</b> = الحرف ينتهي بنقطة، و<b style='color:#e5281c'>الأحمر</b> = ينتهي بشرطة.",
  treecap="شجرة اللوحة. بالأصفر: مسار الحرف R (· — ·).", alpha="أبجدية مورس",
  rhy="إيقاع SOS", rhyt="وحدة واحدة = نقطة. الشرطة = 3 وحدات. الصمت: وحدة بين إشارتين، 3 بين حرفين، 7 بين كلمتين.",
  units="وحدة", q1=["أيّ حرف هو · — · ؟", "اكتب اسمك بشفرة مورس (بحروف لاتينية).", "لماذا E و T قصيران جدًّا؟"],
  m2t="المهمة 2 · 27 مصباحًا بستة أسلاك فقط", m2i="ليس للشريحة 27 مخرجًا. الحيلة اسمها <b>charlieplexing</b>. كل سلك يستطيع 3 أشياء: <b style='color:#e5281c'>H</b> (يدفع التيار، 3.3 فولت)، <b style='color:#2f7fe0'>L</b> (يبتلعه، 0 فولت) أو <b>Z</b> (يطفو كأنه مفصول). لا يُضيء المصباح إلا إذا مرّ التيار في الاتجاه الصحيح: من السلك H إلى السلك L.",
  cpcap="الحرف R: السلك 3 يدفع (H)، السلك 2 يبتلع (L)، والأربعة الأخرى تطفو (Z).", wire="سلك", gridt="الجدول السرّي: الصف = سلك H، العمود = سلك L",
  gridn="القطر فارغ: لا يستطيع السلك أن يدفع ويبتلع في الوقت نفسه. 6 × 5 = 30 خانة، 27 مصباحًا.",
  magic="الخدعة السحرية: نُضيء مصباحًا واحدًا في كل مرة، لكن بسرعة كبيرة، كلٌّ بدوره. تحتفظ العين بالضوء لحظة، فترى المسار كلّه مضاءً.",
  moret="وماذا لو زدنا الأسلاك؟", morec=["الأسلاك", "سلك لكل مصباح", "Charlieplexing"], lamps="مصباح",
  m3t="المهمة 3 · 10 أزرار على سلك واحد", m3i="لقراءة 10 أزرار نحتاج عادة 10 أسلاك. هنا يوجد <b>سلك واحد فقط</b>! <b>سلّم كهربائي</b> من 13 مقاومة متماثلة يمتدّ من 0 إلى 3.3 فولت. كل زرّ يصل درجة بسلك القياس. تقيس الشريحة الجهد فتعرف الدرجة، أي الزرّ.",
  ladcap="سلّم من 13 مقاومة: 12 منها قيمتها 1 kΩ، و1,5 kΩ بين النقطة والشرطة. مقاومة 100 kΩ تسحب السلك إلى 3.3 فولت عندما لا يُضغط أيّ زرّ.",
  kt=["الزرّ", "الجهد", "mV"], none="لا شيء", key="زرّ", dot="نقطة", dashk="شرطة",
  two="زرّان معًا؟ غالبًا يقع الجهد بين درجتين فيتجاهله البرنامج. إلا النقطة + الشرطة: لهذا الجهد (2,23 V) درجة خاصة به، فيقرأ البرنامج الزرّين. لكن GO يصل السلك بـ 0 فولت: GO يفوز دائمًا، وبعض الأزواج تخدع البرنامج.",
  m4t="المهمة 4 · أسرار أخرى في اللوحة",
  sec=[("باب في اتجاه واحد", "تعمل اللوحة بمنفذ USB-C الخاص بالشريحة أو بـ 3 بطاريات AAA. تمرّ البطاريات عبر صمّام ثنائي: عند توصيل USB (5 فولت) يُغلق الصمّام فلا يستطيع USB دفع التيار إلى البطاريات."),
       ("الطنّان وصنبوره", "مخرج الشريحة أضعف من أن يُشغّل الطنّان. فهو يتحكّم في ترانزستور MOSFET، صنبور كهربائي يُفتح ويُغلق 700 مرة في الثانية ليعزف نغمة 700 هرتز."),
       ("NeoPixels تمرّر الرسالة", "سلك واحد لـ 6 مصابيح بكل الألوان: الأول يحتفظ بلونه ويمرّر الباقي إلى الثاني، كرسالة تُمرَّر في طابور."),
       ("الشاشة وسلكاها", "ناقل I2C: سلك ساعة (SCL) يضبط الإيقاع وسلك بيانات (SDA). كل رسالة تبدأ بعنوان الشاشة 0x3C."),
       ("دع الهوائي يتنفّس", "هوائي Wi-Fi مطبوع على لوحة الشريحة. المعدن القريب (البطاريات، النحاس) يحجب الموجات، لذلك تُركت منطقة فارغة تحته."),
       ("الأزرار الدوّارة", "مقياس الجهد يعطي جهدًا يتبع زاوية الدوران. لا تقرأ الشريحة أكثر من 2.5 فولت: مقاومة 3.3 kΩ تُبقي الحدّ الأقصى عند 2.48 فولت.")],
  m5t="المهمة 5 · اللوحة في المحاكي", m5i="المحاكي مرسوم من ملف اللوحة الحقيقي. يعمل مثلها: المصابيح، الشاشة، الطنّان، الأزرار، ولوحة قياسات تُظهر الأسلاك H و L و Z والجهود.",
  m5s=["شغّل البطاريات بالمفتاح وشاهد الشاشة تستيقظ.", "اضغط على الزرّ 1 GO: انظر إلى الشاشة والمصابيح والجهد.", "اكتب S O S بالنقطة والشرطة. أيّ الأسلاك تصبح H وأيّها L؟", "اضغط على النقطة والشرطة معًا: ماذا تقول لوحة القياسات؟", "أدِر زرّ MENU، انتقل إلى وضع QUIZ والعب مع فريقك."],
  m6t="المهمة 6 · التحدّيات", ch=["أكتب اسمي بشفرة مورس في المحاكي", "أجد مسار Q دون أن أنظر", "أحصل على 8 من 10 في QUIZ", "أشرح لصديق لماذا تكفي 6 أسلاك", "أقول ما الجهد الذي يعطيه زرّ STOP", "أجد أيّ الأسلاك H وأيّها L عندما يُضيء R", "أُضيء كل الحروف من A إلى Z", "أفكّ بأذني كلمة أرسلها الفريق الآخر", "أغيّر السرعة ونغمة الطنّان في القائمة"],
  ans="الأجوبة", ansl=["· — · = R: نقطة (E)، شرطة (A)، نقطة (R).", "E و T أكثر الحروف استعمالًا في الإنجليزية، فأُعطيا أقصر الرموز.", "بسبعة أسلاك: 7 × 6 = 42 مصباحًا.", "STOP = الزرّ 5: حوالي 1.08 فولت.", "R: السلك 3 هو H والسلك 2 هو L."],
  anim="للمنشّط", animt="حصّتان من ساعة ونصف، دون لوحة ولا لحام: حاسوب أو لوحة رقمية لكل تلميذين، مع سمّاعة أو صوت منخفض. الصفحات التفاعلية والمحاكي تعمل في المتصفّح دون تثبيت أيّ شيء، وحتى دون إنترنت مع الحزمة ‎.zip.",
  page="صفحة"),
}


# ------------------------------------------------------------------ diagrams (SVG strings, always LTR)
def svg(w, h, body, cls="dia"):
    return f'<svg class="{cls}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" direction="ltr">{body}</svg>'


def t(x, y, s, size=12, fill=INK, anchor="middle", weight=600, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}" {extra}>{esc(s)}</text>'


def tree_svg(word_code=".-."):
    path = ["START"] + [BYC[word_code[:i]] for i in range(1, len(word_code) + 1)]
    out = [f'<rect width="71" height="100" rx="3" fill="#1f5136"/>']
    for n, pts in B["links"].items():
        on = n in path
        out.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{YEL if on else "#e9efe6"}" stroke-width="{1.1 if on else .35}" stroke-linecap="round"/>')
    top = min(v["at"][1] for k, v in B["leds"].items() if k != "START")
    for n, v in B["leds"].items():
        x, y = v["at"]; col = {"red": RED, "green": GREEN, "yellow": YEL}[v["colour"]]
        on = n in path
        if n == "START":
            out.append(f'<path d="M{x-1.6},{y-5} L{x+1.6},{y-5} L{x},{y-3} Z" fill="none" stroke="#e9efe6" stroke-width=".35"/>')
        elif CODES[n].endswith("-"):
            out.append(f'<rect x="{x-3.2}" y="{y-2.3}" width="6.4" height="4.6" fill="#1f5136" stroke="#e9efe6" stroke-width=".35"/>')
        else:
            out.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="#1f5136" stroke="#e9efe6" stroke-width=".35"/>')
        if on:
            out.append(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{col}" opacity=".45"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="1.5" fill="{col}" opacity="{1 if on else .55}"/>')
        if n != "START":
            tp = abs(y - top) < 1; ox = 0 if tp else (-4.3 if n == "U" else 4.3); oy = -3.6 if tp else -2.6
            out.append(t(x + ox, y + oy, n, 3, "#fff", weight=700))
    return svg(71, 100, "".join(out), "tree")


def code_glyph(code, u=7, h=7):
    x, out = 0, []
    for el in code:
        w = u if el == "." else 3 * u
        out.append(f'<rect x="{x}" y="0" width="{w}" height="{h}" rx="{h/2}" fill="{GREEN if el == "." else RED}"/>')
        x += w + u * .8
    return f'<svg class="glyph" viewBox="0 0 {max(1, x)} {h}" width="{max(1, x) * 1.6}" height="{h * 1.6}" xmlns="http://www.w3.org/2000/svg">{"".join(out)}</svg>'


def rhythm_svg(word, T):
    els, tt = [], 0
    for ch in word:
        st = tt
        for el in CODES[ch]:
            n = 1 if el == "." else 3
            els.append((tt, n, el)); tt += n + 1
        els.append((st, tt - st - 1, ch)); tt += 2
    total = tt - 3; px = 600 / total; o = []
    for u in range(total + 1):
        o.append(f'<line x1="{10+u*px}" y1="50" x2="{10+u*px}" y2="{58 if u % 5 == 0 else 54}" stroke="{INK}" opacity=".5"/>')
    for s, n, k in els:
        if k in ".-":
            o.append(f'<rect x="{10+s*px}" y="18" width="{n*px-1.5}" height="28" rx="5" fill="{GREEN if k == "." else RED}"/>')
        else:
            o.append(t(10 + (s + n / 2) * px, 78, k, 15, weight=700))
    o.append(t(10, 12, f"{total} {T['units']}", 11, anchor="start", weight=500))
    return svg(620, 84, "".join(o))


def cp_svg(name, T):
    a, c = B["led_pair"][name]; ys = [30 + i * 34 for i in range(6)]; o = []
    for i, y in enumerate(ys):
        st = "H" if i == a else "L" if i == c else "Z"; col = RED if st == "H" else BLUE if st == "L" else GREY
        o.append(f'<rect x="4" y="{y-12}" width="84" height="24" rx="7" fill="{col}"/>')
        o.append(t(46, y + 5, f"{T['wire']} {i} {st}", 13, "#fff", weight=700))
        o.append(f'<line x1="88" y1="{y}" x2="396" y2="{y}" stroke="{col}" stroke-width="{2.5 if st == "Z" else 5}" {"stroke-dasharray=\"6 6\"" if st == "Z" else ""}/>')
    x, ya, yc = 250, ys[a], ys[c]
    for i in range(min(a, c) + 1, max(a, c)):
        o.append(f'<rect x="{x-8}" y="{ys[i]-5}" width="16" height="10" fill="#fff"/>')
    o.append(f'<line x1="{x}" y1="{ya}" x2="{x}" y2="{yc}" stroke="{YEL}" stroke-width="5"/>')
    my = (ya + yc) / 2; d = 1 if yc > ya else -1
    o.append(f'<path d="M{x-14},{my-10*d} L{x+14},{my-10*d} L{x},{my+9*d} Z" fill="{GREEN if CODES[name].endswith(".") else RED}" stroke="{INK}" stroke-width="2"/>')
    o.append(f'<line x1="{x-14}" y1="{my+9*d}" x2="{x+14}" y2="{my+9*d}" stroke="{INK}" stroke-width="3"/>')
    for k in range(5):
        fx = 110 + k * 26
        o.append(f'<circle cx="{fx}" cy="{ya}" r="4" fill="{YEL}" stroke="{INK}"/><circle cx="{fx+13}" cy="{yc}" r="4" fill="{YEL}" stroke="{INK}"/>')
    o.append(t(x + 36, my + 6, name, 22, weight=700, anchor="start"))
    return svg(400, 220, "".join(o))


def grid_html(T):
    by = {tuple(v): k for k, v in B["led_pair"].items()}
    rows = ["<tr><th>H \\ L</th>" + "".join(f"<th>{c}</th>" for c in range(6)) + "</tr>"]
    for a in range(6):
        cells = []
        for c in range(6):
            n = by.get((a, c))
            if not n:
                cells.append('<td class="x"></td>'); continue
            col = B["leds"][n]["colour"]
            cells.append(f'<td class="{col[0]}">{"▲" if n == "START" else n}</td>')
        rows.append(f"<tr><th>{a}</th>{''.join(cells)}</tr>")
    return f'<table class="grid" dir="ltr">{"".join(rows)}</table>'


def ladder_svg(T):
    n, h, top, x0, xw = 13, 300, 18, 60, 230; step = h / n; yof = lambda k: top + h - k * step; o = []
    o.append(t(x0, top - 4, "3.3 V", 12, RED, weight=700)); o.append(t(x0, top + h + 16, "0 V", 12, BLUE, weight=700))
    for k in range(n):
        y1, y2 = yof(k), yof(k + 1); m = (y1 + y2) / 2
        zz = " ".join(f"{x0 + (8 if j % 2 else -8) * (1 if 0 < j < 6 else 0)},{m + 9 - j * 18 / 6}" for j in range(7))
        o.append(f'<polyline points="{x0},{y1} {zz} {x0},{y2}" fill="none" stroke="{INK}" stroke-width="1.8"/>')
    o.append(f'<line x1="{x0}" y1="{top}" x2="{xw}" y2="{top}" stroke="{INK}" stroke-dasharray="3 3"/>')
    o.append(t(150, top - 4, "100 kΩ", 10))
    o.append(f'<line x1="{xw}" y1="{top}" x2="{xw}" y2="{top+h}" stroke="{YEL}" stroke-width="5"/>')
    names = [f"{i+1} {p}" for i, p in enumerate(B["presets"])] + [T["dot"], T["dashk"]]
    for k in range(10):
        y = yof(k); col = GREEN if k == 8 else RED if k == 9 else BLUE
        o.append(f'<circle cx="{x0}" cy="{y}" r="3" fill="{INK}"/><line x1="{x0}" y1="{y}" x2="140" y2="{y}" stroke="{INK}"/>')
        o.append(f'<line x1="140" y1="{y}" x2="170" y2="{y-8}" stroke="{INK}" stroke-width="2.5"/><line x1="174" y1="{y}" x2="{xw}" y2="{y}" stroke="{INK}"/>')
        o.append(f'<rect x="250" y="{y-10}" width="92" height="20" rx="6" fill="{col}"/>' + t(296, y + 4, names[k], 11, "#fff", weight=700))
    o.append(t(xw, top + h + 16, "GPIO0", 11, weight=700))
    return svg(350, 340, "".join(o))


def flow_svg(T):
    F = T["fl"]
    blk = {"keys": (20, 30, BLUE, "#fff"), "power": (20, 270, GREY, "#fff"), "chip": (350, 125, YEL, INK), "tree": (700, 10, "#1f5136", "#fff"),
           "oled": (700, 100, "#05080d", "#bfe6ff"), "buz": (700, 190, BLUE, "#fff"), "neo": (700, 280, "#b14cff", "#fff")}
    wires = ["M190,65 L270,65 L270,165 L350,165", "M190,305 L270,305 L270,215 L350,215", "M550,150 L620,150 L620,45 L700,45",
             "M550,175 L640,175 L640,135 L700,135", "M550,205 L640,205 L640,225 L700,225", "M550,230 L620,230 L620,315 L700,315"]
    o = [f'<path d="{d}" fill="none" stroke="{YEL}" stroke-width="{9 if i == 2 else 5}" stroke-linejoin="round"/>' for i, d in enumerate(wires)]
    for k, (x, y, c, tc) in blk.items():
        w, h = (200, 130) if k == "chip" else (180, 72)
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{c}"/>' + t(x + w / 2, y + 26, F[k], 16, tc, weight=700))
    num = [(105, 92), (300, 112), (450, 245), (660, 30), (690, 255), (690, 160), (660, 300)]
    for i, (x, y) in enumerate(num):
        o.append(f'<circle cx="{x}" cy="{y}" r="13" fill="{INK}"/>' + t(x, y + 5, i + 1, 14, "#fff", weight=700))
    o.append(t(278, 92, F["wire"], 12, anchor="start", weight=500)); o.append(t(628, 98, F["six"], 12, anchor="start", weight=500))
    o.append(t(450, 185, f"{B['chain']['tap_mv'][9]} mV", 17, weight=700)); o.append(t(450, 210, "→ " + F["dash"], 16, "#a5150c", weight=700))
    o.append(f'<circle cx="790" cy="58" r="10" fill="{RED}"/>' + t(812, 64, "T", 16, "#fff", weight=700))
    o.append(t(790, 156, "T  —", 17, "#bfe6ff", extra='font-family="Consolas,monospace"'))
    o.append(f'<path d="M730,245 {"".join(" l6,-12 l6,12" for _ in range(10))}" fill="none" stroke="#fff" stroke-width="2.5"/>')
    o.append("".join(f'<circle cx="{722+i*27}" cy="330" r="9" fill="{c}"/>' for i, c in enumerate([RED, YEL, GREEN, BLUE, "#b14cff", "#ff8a00"])))
    return svg(900, 370, "".join(o))


def qr(url, name):
    import segno
    path = os.path.join(PDF, f"qr_{name}.svg")
    segno.make(url, error="m").save(path, scale=4, border=2, dark=INK)
    return f"pdf/qr_{name}.svg"


# ------------------------------------------------------------------ page
CSS = """
@page{size:A4;margin:13mm 13mm 14mm}
*{box-sizing:border-box}
body{margin:0;font:10.5pt/1.45 "Segoe UI",Tahoma,Arial,sans-serif;color:#1b1f24;background:#fff}
:lang(ar) body,body:lang(ar){font-family:"Segoe UI",Tahoma,Arial,sans-serif;font-size:11pt;line-height:1.7}
.page{page-break-after:always;break-after:page;position:relative;min-height:262mm}
.page:last-child{page-break-after:auto}
.top{display:flex;align-items:center;gap:10px;border-bottom:2px solid #d3d8dd;padding-bottom:6px;margin-bottom:10px}
.top img{height:30px}.top b{font-size:15pt;letter-spacing:.05em}.top span{color:#5a5f66;flex:1;text-align:end;font-size:9pt}
h1{font-size:30pt;margin:6mm 0 2mm;line-height:1.1}h2{font-size:17pt;margin:0 0 3mm;line-height:1.15}h3{font-size:12pt;margin:4mm 0 2mm}
.sub{font-size:12pt;color:#5a5f66;margin:0 0 5mm}
.tag{display:inline-block;background:#ffd400;border-radius:6px;padding:1px 8px;font-weight:700;font-size:9pt;margin-bottom:2mm}
.board{max-width:100%;max-height:82mm;border-radius:8px;display:block;margin:0 auto}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:6mm;align-items:start}
.cols3{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm}
.box{border:1.5px solid #d3d8dd;border-radius:10px;padding:3mm 4mm;break-inside:avoid}
.free{background:#eef0f2;border-radius:12px;padding:4mm 5mm;margin-top:5mm}
.qrs{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:3mm;text-align:center}
.qrs img{width:30mm;height:30mm;display:block;margin:0 auto 1mm}.qrs a{font-size:7.5pt;word-break:break-all;color:#1b1f24}
.qrs p{margin:0;font-size:8.5pt;font-weight:600}
.lic{font-size:8pt;color:#5a5f66;margin-top:3mm}
svg.dia{width:100%;height:auto;display:block}svg.tree{width:100%;height:auto;display:block;border-radius:6px}
svg text{font-family:"Segoe UI",Tahoma,Arial,sans-serif}
ol.steps{margin:2mm 0;padding-inline-start:6mm}ol.steps li{margin:1mm 0}
table{border-collapse:collapse}
table.alpha{width:100%;font-size:10pt}table.alpha td{padding:1.2mm 1.5mm;border-bottom:1px solid #e6e8eb;vertical-align:middle}
table.alpha td.l{font-weight:700;width:7mm;font-size:12pt}
table.grid td,table.grid th{width:9mm;height:8mm;text-align:center;font-weight:700;border:1px solid #fff}
table.grid th{color:#5a5f66;font-size:8.5pt}table.grid td.r{background:#ffe1de;color:#a5150c}table.grid td.g{background:#dcf8e1;color:#11652a}
table.grid td.y{background:#fff3b0;color:#6a5700}table.grid td.x{background:#f1f2f4}
table.t{width:100%;font-size:10pt}table.t td,table.t th{border-bottom:1px solid #e6e8eb;padding:1.3mm 2mm;text-align:start}
.bar{height:3mm;border-radius:2mm;background:#2f7fe0;display:inline-block;vertical-align:middle}
.cap{font-size:8.5pt;color:#5a5f66;margin:1mm 0 0}
.chk li{list-style:none;margin:1.6mm 0}.chk li:before{content:"☐ ";font-size:12pt}
.chk{padding-inline-start:0}
.foot{position:absolute;bottom:-6mm;inset-inline:0;font-size:8pt;color:#5a5f66;display:flex;justify-content:space-between}
.glyph{vertical-align:middle}
[dir=rtl] .ltr{direction:ltr;unicode-bidi:isolate}
[dir=rtl] .board{max-height:64mm}
@media screen{body{background:#e9ebee}.page{max-width:210mm;margin:0 auto 10mm;padding:12mm 13mm 8mm;background:#fff;min-height:0}.foot{position:static;margin-top:6mm}}[dir=rtl] .free p{margin:0}
"""


def page(T, n, body, logo):
    foot = f'<div class="foot"><span>LEARN MORSE · WORKSHOP DIY · {esc(SITE)}</span><span>{esc(T["page"])} {n}</span></div>'
    top = f'<div class="top"><img src="{logo}" alt=""><b>LEARN MORSE</b><span>{esc(T["title"])}</span></div>'
    return f'<section class="page">{top}{body}{foot}</section>'


def build(lang):
    T = TX[lang]; logo = "../simulator/logo.svg"; img = "../simulator/board.jpg"
    q_site, q_repo, q_sim = qr(SITE, "site"), qr(REPO, "github"), qr(SIM, "simulator")
    P = []
    # 1 cover
    toc = "".join(f"<tr><td><b>{i}</b></td><td>{esc(m)}</td><td>{esc(tm)}</td></tr>" for i, (m, tm) in enumerate(zip(T["missions"], T["times"])))
    P.append(f'''<h1>{esc(T["title"].split("–")[0].strip())}</h1><p class="sub">{esc(T["sub"])}</p>
<img class="board" src="{img}" alt="">
<div class="cols" style="margin-top:4mm"><div><h3>{esc(T["toc"])}</h3><table class="t">{toc}</table><p class="cap">{esc(T["s1"])} · {esc(T["s2"])}</p></div>
<div class="free"><h3 style="margin-top:0">{esc(T["free"])}</h3><p>{esc(T["freetxt"])}</p></div></div>
<div class="qrs"><div><img src="{q_site}" alt=""><p>{esc(T["qsite"])}</p><a href="{SITE}" class="ltr">{SITE}</a></div>
<div><img src="{q_sim}" alt=""><p>{esc(T["qsim"])}</p><a href="{SIM}" class="ltr">{SIM}</a></div>
<div><img src="{q_repo}" alt=""><p>{esc(T["qrepo"])}</p><a href="{REPO}" class="ltr">{REPO}</a></div></div>
<p class="lic">{esc(T["lic"])}</p>''')
    # 2 journey
    steps = "".join(f"<li>{esc(s)}</li>" for s in T["steps"])
    P.append(f'''<span class="tag">0 · {esc(T["times"][0])}</span><h2>{esc(T["m0t"])}</h2><p>{esc(T["m0i"])}</p>{flow_svg(T)}<ol class="steps">{steps}</ol>''')
    # 3 Morse
    rows, letters = [], sorted(CODES)
    half = (len(letters) + 1) // 2
    for i in range(half):
        cells = ""
        for L in (letters[i], letters[i + half] if i + half < len(letters) else None):
            cells += f'<td class="l">{L}</td><td>{code_glyph(CODES[L])}</td><td dir="ltr">{CODES[L].replace(".", "·").replace("-", "—")}</td>' if L else "<td></td><td></td><td></td>"
        rows.append(f"<tr>{cells}</tr>")
    qs = "".join(f"<li>{esc(q)}</li>" for q in T["q1"])
    P.append(f'''<span class="tag">1 · {esc(T["times"][1])}</span><h2>{esc(T["m1t"])}</h2><p>{T["m1i"]}</p>
<div class="cols"><div>{tree_svg()}<p class="cap">{esc(T["treecap"])}</p></div><div><h3 style="margin-top:0">{esc(T["alpha"])}</h3><table class="alpha" dir="ltr">{"".join(rows)}</table></div></div>
<h3>{esc(T["rhy"])}</h3>{rhythm_svg("SOS", T)}<p class="cap">{esc(T["rhyt"])}</p><ol class="steps">{qs}</ol>''')
    # 4 charlieplexing
    more = "".join(f'<tr><td>{n}</td><td><span class="bar" style="width:{n*0.45}mm;background:#9aa0a6"></span> {n}</td><td><span class="bar" style="width:{n*(n-1)*0.45}mm"></span> {n*(n-1)}</td></tr>' for n in (2, 3, 4, 6, 8, 10))
    P.append(f'''<span class="tag">2 · {esc(T["times"][2])}</span><h2>{esc(T["m2t"])}</h2><p>{T["m2i"]}</p>
<div class="cols"><div>{cp_svg("R", T)}<p class="cap">{esc(T["cpcap"])}</p></div><div><h3 style="margin-top:0">{esc(T["gridt"])}</h3>{grid_html(T)}<p class="cap">{esc(T["gridn"])}</p></div></div>
<div class="box" style="margin-top:3mm">{esc(T["magic"])}</div>
<h3>{esc(T["moret"])}</h3><table class="t"><tr><th>{esc(T["morec"][0])}</th><th>{esc(T["morec"][1])}</th><th>{esc(T["morec"][2])}</th></tr>{more}</table>''')
    # 5 ladder
    names = [f"{i+1} {p}" for i, p in enumerate(B["presets"])] + [T["dot"], T["dashk"], T["dot"] + " + " + T["dashk"]]
    levels = B["chain"]["tap_mv"] + [B["chain"]["dot_dash_mv"]]
    krows = f'<tr><td>{esc(T["none"])}</td><td dir="ltr">&gt; 2.45 V</td><td dir="ltr">~3300</td></tr>' + "".join(
        f'<tr><td><bdi>{esc(n)}</bdi></td><td dir="ltr">{mv/1000:.2f} V</td><td>{mv}</td></tr>' for n, mv in zip(names, levels))
    P.append(f'''<span class="tag">3 · {esc(T["times"][3])}</span><h2>{esc(T["m3t"])}</h2><p>{T["m3i"]}</p>
<div class="cols"><div>{ladder_svg(T)}<p class="cap">{esc(T["ladcap"])}</p></div><div><table class="t"><tr><th>{esc(T["kt"][0])}</th><th>{esc(T["kt"][1])}</th><th>{esc(T["kt"][2])}</th></tr>{krows}</table>
<div class="box" style="margin-top:3mm">{esc(T["two"])}</div></div></div>''')
    # 6 secrets
    cards = "".join(f'<div class="box"><h3 style="margin-top:0">{esc(a)}</h3><p style="margin:0">{esc(b)}</p></div>' for a, b in T["sec"])
    P.append(f'''<span class="tag">4 · {esc(T["times"][4])}</span><h2>{esc(T["m4t"])}</h2><div class="cols">{cards}</div>''')
    # 7 simulator + challenges + answers
    s5 = "".join(f"<li>{esc(s)}</li>" for s in T["m5s"]); ch = "".join(f"<li>{esc(c)}</li>" for c in T["ch"]); an = "".join(f"<li>{esc(a)}</li>" for a in T["ansl"])
    P.append(f'''<span class="tag">5 · {esc(T["times"][5])}</span><h2>{esc(T["m5t"])}</h2>
<div class="cols"><div><p>{esc(T["m5i"])}</p><ol class="steps">{s5}</ol></div><div class="qrs" style="grid-template-columns:1fr;margin:0"><div><img src="{q_sim}" alt="" style="width:38mm;height:38mm"><p>{esc(T["qsim"])}</p><a href="{SIM}" class="ltr">{SIM}</a></div></div></div>
<img class="board" src="{img}" alt="" style="margin-top:4mm;max-height:85mm">''')
    P.append(f'''<span class="tag">6 · {esc(T["times"][6])}</span><h2>{esc(T["m6t"])}</h2><ul class="chk cols">{ch}</ul>
<div class="cols"><div class="box"><h3 style="margin-top:0">{esc(T["ans"])}</h3><ul style="margin:0;padding-inline-start:5mm">{an}</ul></div>
<div class="box"><h3 style="margin-top:0">{esc(T["anim"])}</h3><p style="margin:0">{esc(T["animt"])}</p></div></div>
<p class="lic">{esc(T["lic"])}</p>''')
    body = "".join(page(T, i + 1, b, logo) for i, b in enumerate(P))
    doc = f'''<!DOCTYPE html><html lang="{T["lang"]}" dir="{T["dir"]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(T["title"])}</title><style>{CSS}</style></head><body>{body}</body></html>'''
    out = os.path.join(DOCS, f"livret_{lang}.html")
    open(out, "w", encoding="utf-8").write(doc)
    return out


def to_pdf(src, dst):
    exe = next((b for b in BROWSERS if os.path.exists(b)), None) or BROWSERS[-1]
    url = "file:///" + src.replace("\\", "/")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=4000",
                    f"--print-to-pdf={dst}", url], check=True, capture_output=True, timeout=180)


if __name__ == "__main__":
    os.makedirs(PDF, exist_ok=True)
    langs = ["fr", "en", "ar"] if len(sys.argv) < 2 or sys.argv[1] == "all" else [sys.argv[1]]
    for lg in langs:
        h = build(lg)
        p = os.path.join(PDF, f"learn_morse_atelier_{lg}.pdf")
        to_pdf(h, p)
        print(lg, h, p, os.path.getsize(p) // 1024, "KB")
