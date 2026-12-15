# Atelier : Learn Morse, la carte qui apprend le code Morse (FR)

Un atelier en 2 séances, **entièrement sur le simulateur** : pas de carte à souder. Les élèves
découvrent le Morse, puis comprennent **comment une seule petite puce pilote 27 LED et lit 10 touches**.

> **Où en est la carte.** Le circuit KiCad (`learn_morse.kicad_pcb`) est **routé** et passe toutes les
> vérifications (DRC sans erreur ni avertissement, conforme au schéma). Il n'est ni commandé ni testé,
> et le **firmware n'est pas encore écrit**. Le simulateur (`simulator/index.html`) reproduit la carte
> pièce par pièce, à partir du fichier KiCad.

## 1. Le cadre (valeurs par défaut, à ajuster)

| | |
|---|---|
| Public | Collège et lycée, 11 à 16 ans (technologie, NSI, physique, club robotique, fablab) |
| Groupe | 12 élèves en **6 binômes**, un ordinateur ou une tablette par binôme |
| Encadrement | 1 animateur (+ 1 adulte au-delà de 12 élèves) |
| Durée | 2 séances de 1 h 30 (ou une demi-journée) |
| Prérequis | Aucun. Un navigateur web récent, sans installation |
| Ce qu'on retient | Le code Morse ; le **charlieplexing** ; lire **plusieurs touches sur une seule entrée analogique** ; lire un schéma simple |

## 2. Ce qu'il y a sur la carte

| Bloc | Pièces | Ce qu'on apprend |
|---|---|---|
| Cerveau | ESP32-C3 SuperMini (Wi-Fi, Bluetooth, 13 broches utiles) | Un microcontrôleur a **peu de broches** : il faut ruser |
| Arbre Morse | **27 LED de 3 mm** (14 vertes = point, 12 rouges = trait, 1 jaune = départ) sur **6 broches** | Le **charlieplexing** (§ 6) |
| Touches | **10 touches 12 × 12** (8 mots + POINT + TRAIT) sur **1 seule broche** | Le **pont diviseur** et l'**ADC** (§ 7) |
| Écran | OLED 128 × 64, bus **I2C** (2 fils : SDA, SCL), résistances de tirage 4,7 kΩ | Un bus : plusieurs fils partagés, des adresses |
| Réglages | 2 potentiomètres RK09K sur 2 entrées analogiques (menu, valeur) | Une tension qui varie avec un angle |
| Son | Buzzer passif piloté par un **transistor MOSFET** AO3400A, résistance de 100 kΩ grille-masse, diode de roue libre | La broche commande, le transistor fournit le courant ; la **fréquence** fait la note |
| Lumière | 6 **NeoPixels** XL-5050RGBC-2812B (3 dessus, 3 dessous) sur 1 fil de données | Des LED « intelligentes » en chaîne, chacune a son adresse dans la chaîne |
| Énergie | L'**USB-C du SuperMini**, **3 piles AAA** ou une **batterie externe** 3,6 à 5,5 V (prise JST-PH J1 ou bornier à vis J2), une diode Schottky SS14 (D1), interrupteur ON/OFF | Deux sources qui ne se gênent pas (« OU » de diodes) |
| Antenne | Zone sans cuivre sous l'antenne de l'ESP32-C3 | Le métal près d'une antenne réduit la portée |

## 3. Ce qui est fait avant l'atelier (par l'animateur)

- Ouvrir le simulateur sur chaque poste et vérifier le son (casque ou haut-parleur).
- Ouvrir aussi la page **atelier enfants** (`docs/atelier_enfants_fr.html`, versions EN et AR) : elle
  guide les élèves mission par mission, avec le simulateur intégré.
- Préparer la **vidéo teaser** (`media/index.html`) pour l'accueil.
- Imprimer les fiches avec le **logo WORKSHOP DIY en haut** (§ 10).

## 4. Ce qu'on regarde sur le rendu de la carte

Sur le rendu (`preview/front_3d.png`) ou dans le simulateur, repérer :

| Repère | Où |
|---|---|
| L'arbre Morse : 14 LED vertes, 12 rouges, 1 jaune | moitié gauche |
| POINT (vert) et TRAIT (rouge), le logo WORKSHOP DIY | sous l'arbre |
| Le nom LEARN MORSE, la version et la date | en bas à gauche, et au dos |
| Les 8 touches des mots, avec leur code Morse | moitié droite |
| L'écran, les 2 boutons tournants, le buzzer | en haut à droite |
| L'ESP32-C3 (avec son USB-C sur le bord droit), l'interrupteur, les 3 piles | en bas à droite |
| L'entrée batterie externe (prise blanche JST J1, bornier vert J2) | en bas à droite, près de l'interrupteur |
| Les fentes pour colliers de serrage, autour des piles | de chaque côté du support de piles |
| Deux QR codes : GITHUB (les fichiers) et SIMULATOR (le simulateur en ligne) | dessus et dessous |
| Les pistes de cuivre et les plans de masse | partout (`preview/routing.svg`) |

## 5. Bonnes pratiques

- Le son des bips peut être fort : régler le volume avant de commencer.
- Pauses écran régulières (toutes les 30 minutes, regarder au loin).
- Ne pas installer de logiciel : tout marche dans le navigateur.

## 6. Notion clé n° 1 : le charlieplexing (27 LED sur 6 fils)

**Le problème.** Une LED par broche, il faudrait 27 broches. L'ESP32-C3 n'en a que 13 de libres.

**L'idée.** Une broche peut prendre **3 états** :

| État | Ce que fait la broche |
|---|---|
| **H** | sortie à 3,3 V |
| **L** | sortie à 0 V |
| **Z** | entrée : elle « flotte », elle ne fournit ni ne prend de courant |

On met **une LED entre chaque paire de fils**, dans les deux sens. Avec 6 fils : 6 × 5 = **30 places**,
on en utilise 27. Pour allumer une LED : **H sur son anode, L sur sa cathode, tous les autres en Z**.

**Le piège.** On ne peut allumer **qu'une LED à la fois**. Pour afficher un chemin (START → T → N → K),
le programme allume chaque LED à tour de rôle, très vite (plus de 100 fois par seconde) : l'œil voit
tout le chemin. Plus il y a de LED dans le chemin, plus chacune est un peu moins lumineuse.

**Activité (simulateur, 20 min).**
1. Allumer la carte, taper K (trait, point, trait). Regarder le panneau « Lignes charlieplex » : un seul
   H et un seul L à la fois.
2. Retrouver dans le tableau de la carte (`firmware/learn_morse/pins_presets.h`, `LED_PAIR`) quelle
   paire de fils allume la lettre E. Vérifier sur le simulateur.
3. Question : avec 7 fils, combien de LED ? (7 × 6 = 42.) Avec 13 fils ? (156.)
4. Pour les plus grands : pourquoi une LED rouge **et** une LED verte en série (via un troisième fil) ne
   s'allument-elles pas ? (1,8 V + 2,1 V = 3,9 V > 3,3 V : il n'y a pas « d'allumage fantôme ».)

## 7. Notion clé n° 2 : 10 touches sur une seule broche (le pont diviseur et l'ADC)

**Le problème.** 10 touches, 10 broches ? Il n'en reste pas assez.

**L'idée.** Une chaîne de **13 résistances** (12 de 1 kΩ et une de 1,5 kΩ entre POINT et TRAIT) entre 0 V et 3,3 V forme une « échelle » de
tensions. Chaque touche relie **un barreau** de l'échelle à la même broche **GPIO0**. Une résistance de
100 kΩ tire la broche à 3,3 V quand rien n'est appuyé. L'**ADC** (convertisseur analogique-numérique)
mesure la tension et le programme en déduit la touche.

| Touche | Tension lue |
|---|---|
| 1 GO | 0,00 V |
| 2 BACK | 0,27 V |
| 3 LEFT | 0,54 V |
| 4 RIGHT | 0,79 V |
| 5 STOP | 1,04 V |
| 6 FAST | 1,29 V |
| 7 SLOW | 1,53 V |
| 8 SOS | 1,76 V |
| POINT | 2,00 V |
| POINT + TRAIT ensemble | 2,23 V |
| TRAIT | 2,35 V |
| aucune | 3,3 V (l'ADC sature vers 2,5 V) |

**Pourquoi presque toutes les résistances ont la même valeur ?** La tension d'un barreau dépend
seulement du **rapport** entre les résistances en dessous et au-dessus : 3,3 V × k / 13,5 sous POINT.
Si toutes varient de 1 % ensemble, les rapports restent justes. La 1,5 kΩ entre POINT et TRAIT écarte
ces deux barreaux pour loger un troisième niveau : POINT et TRAIT appuyés ensemble.

**Le piège.** Deux touches en même temps ? La tension tombe en général entre deux niveaux. Un
programme naïf lirait une touche au hasard. Le nôtre accepte une tension seulement si elle est à moins
de 60 mV d'un niveau connu ; sinon il l'ignore. Le simulateur l'affiche : « niveau rejeté ».
Une seule paire est voulue : **POINT + TRAIT** court-circuite la 1,5 kΩ et donne **2,23 V**, un niveau
à lui. Le programme lit alors les deux touches : en les serrant, on obtient point et trait à tour
de rôle, comme sur un manipulateur « iambique » de télégraphiste.

**Activité (simulateur + calcul, 25 min).**
1. Appuyer sur chaque touche et noter la tension (panneau « Mesures »).
2. Calculer à la main la tension de la touche 3 sans la résistance de 100 kΩ : 3,3 × 2 / 13,5 = 0,49 V
   (la chaîne fait 12 × 1 kΩ + 1,5 kΩ = 13,5 kΩ). Pourquoi le simulateur affiche-t-il 0,54 V ?
   (La 100 kΩ remonte un peu la tension.)
3. Appuyer sur deux touches ensemble (deux doigts sur l'écran tactile, ou deux touches du clavier),
   puis sur POINT et TRAIT ensemble : seule cette paire est lue.
4. Pour les plus grands : combien de touches pourrait-on mettre avant que deux niveaux soient trop
   proches pour l'ADC ?

## 7 bis. Les autres astuces de la carte (5 minutes chacune)

| Astuce | Ce qu'il faut comprendre | Petite activité |
|---|---|---|
| **Deux sources d'énergie** | Les piles passent par l'interrupteur puis par la diode SS14 (D1) vers le 5 V ; l'USB-C du SuperMini arrive directement sur le 5 V. Une diode ne laisse passer le courant que dans un sens : l'USB ne peut pas « recharger » les piles AAA (ce qui serait dangereux). Une batterie externe sur J1 ou J2 prend le même chemin que les piles (interrupteur puis diode D1) : la diode bloque aussi une batterie branchée à l'envers. Jamais les piles et une batterie externe en même temps. | Au multimètre : mesurer le 5 V avec l'USB seul, les piles seules, les deux. Pourquoi un peu moins de 5 V ? (La diode « mange » environ 0,3 V) |
| **Potentiomètres limités à 2,5 V** | L'ADC de l'ESP32-C3 ne mesure pas au-delà d'environ 2,5 V. Une résistance de 3,3 kΩ au-dessus de chaque potentiomètre de 10 kΩ limite le haut de la course à 3,3 × 10 / 13,3 = 2,48 V | Simulateur : tourner un bouton à fond et lire POT1 ou POT2 dans les mesures |
| **Le transistor du buzzer** | Une broche donne quelques milliampères ; le buzzer en veut plus. Le MOSFET AO3400A sert d'interrupteur commandé : la broche ouvre et ferme le transistor, le courant vient du 5 V. La diode protège le transistor quand le buzzer (une bobine) se coupe. Une résistance de 100 kΩ entre la grille et la masse garde le transistor bloqué quand la broche flotte (démarrage, téléversement) | Changer la note dans le menu (TON) et l'écouter : la note, c'est la fréquence à laquelle le transistor s'ouvre et se ferme |
| **Le bus I2C de l'écran** | 2 fils (SDA données, SCL horloge) partagés par tous les appareils I2C, chacun a une adresse (l'écran : 0x3C). Les fils ne sont jamais poussés à 3,3 V : ce sont les résistances de 4,7 kΩ qui les remontent | Trouver sur la carte les deux résistances de tirage de 4,7 kΩ près de l'écran |
| **Les NeoPixels en chaîne** | Un seul fil de données : la première LED garde sa couleur et passe la suite à la suivante | Menu NEO : COULEUR, BLEU, ETEINT ; les 3 du dessous éclairent la table |
| **Le choix des broches au démarrage** | Au démarrage, l'ESP32-C3 envoie des messages série sur GPIO21 et le laisse à l'état haut. Si le buzzer y était branché, il grésillerait à chaque démarrage et sa bobine resterait alimentée pendant le téléversement. Le buzzer est donc sur GPIO10, et GPIO21 pilote une ligne de LED (CP4) : tant que les autres lignes flottent, aucune LED ne peut s'allumer. GPIO2 a besoin d'une résistance de tirage de 10 kΩ, sinon la puce peut démarrer dans le mauvais mode | Allumer la carte sur le simulateur : elle démarre en silence. Discuter : pourquoi une ligne de LED supporte-t-elle ces messages, et pas le buzzer ? |
| **L'antenne** | L'ESP32-C3 a une antenne Wi-Fi gravée. Du cuivre ou des piles juste à côté la « désaccordent » : on a laissé une zone sans cuivre dessous | Repérer la zone vide autour de l'antenne sur le rendu de la carte |

## 8. Déroulé

### Séance 1 : « Le Morse » (1 h 30, simulateur)

| Durée | Étape | Ce que font les élèves | Point de contrôle |
|---|---|---|---|
| 10 min | Accueil | Teaser vidéo ; qu'est-ce que le Morse, à quoi il a servi (télégraphe, radio, SOS) | |
| 20 min | L'arbre | Sur le simulateur : LED verte = point, LED rouge = trait ; chaque lettre se trouve au bout de son chemin. Jouer les 8 mots | Chacun explique le chemin de S et de O |
| 30 min | Apprendre | Mode APPRENDRE : taper son prénom avec POINT et TRAIT | Le prénom s'affiche sur l'écran |
| 20 min | Quiz | Mode QUIZ (bouton MENU) : 10 lettres, noter le score | Score noté |
| 10 min | Bilan | Une lettre facile, une lettre difficile, pourquoi | |

### Séance 2 : « Dans la carte » (1 h 30, simulateur)

| Durée | Étape | Ce que font les élèves | Point de contrôle |
|---|---|---|---|
| 15 min | Lire la carte | Repérer les blocs du § 4 : cerveau, arbre, touches, écran, son, énergie | Chaque binôme trouve 6 blocs |
| 25 min | Charlieplexing | Activité du § 6 | Question 3 juste |
| 25 min | Touches sur l'ADC | Activité du § 7 | Tableau des tensions rempli |
| 15 min | Défi final | Envoyer un message en Morse à l'autre binôme, qui le décode **à l'oreille** | Message décodé |
| 10 min | Bilan | Les défis cochés sur la page atelier enfants | |

## 9. Pour aller plus loin, selon le niveau (quand le firmware existera)

| Niveau | Activité |
|---|---|
| 11–13 ans | Changer un mot des touches (« GO » devient son prénom), la vitesse, la note du buzzer, la couleur des NeoPixels |
| 13–15 ans | Ajouter un mode « message secret » ; faire clignoter les NeoPixels en vert pour un point, en rouge pour un trait |
| 15 ans et plus | Lire le balayage charlieplex dans le code ; changer le seuil des touches et tester deux touches ensemble ; envoyer le message en Bluetooth ou Wi-Fi à un autre ESP32 (ou au robot 4WD : GO, STOP, LEFT, RIGHT) |

## 10. Documents à imprimer (logo en haut)

1. **Fiche sécurité** (affichée à chaque poste)
2. **L'arbre Morse** (rendu de la carte, en A4)
3. **Fiche charlieplexing** : les 6 fils, le tableau H / L / Z, les questions du § 6
4. **Fiche touches** : l'échelle de résistances et le tableau des tensions du § 7
5. **Fiche quiz** : 10 lettres et le score
6. **Diplôme « Je parle Morse »**

## 11. Points à décider

- Âge exact et nombre d'élèves.
- Fabriquer ou non des cartes pour une suite de l'atelier : assemblage CMS chez JLCPCB recommandé.
- Programmation en blocs ou en code Arduino ; le firmware est à écrire, à partir de la logique validée
  dans le simulateur.
- Toutes les empreintes CMS sont en version « soudure à la main » (pastilles allongées : 0805, SOT-23, SMA,
  SOD-123, NeoPixels 5050), et 3 NeoPixels sont **sous la carte** :
  pour une fabrication, assemblage des deux faces chez JLCPCB (plus cher), ou soudure à la main.
- Le support de piles peut être tenu par **deux colliers de serrage** (au moins 150 mm) passés dans les
  4 fentes autour de BT1 ; elles servent aussi à fixer à cet endroit le boîtier 3×AAA à fils (LCSC C5290185),
  branché sur le bornier J2 (prise coupée, fils dénudés) à la place des piles soudées.
- Deux QR codes sur chaque face : **GITHUB** (https://github.com/abourdim/learn_morse) et **SIMULATOR**
  (https://abourdim.github.io/learn_morse/v1/simulator/).
