# Learn Morse : teaser et vidéo (FR)

## Les fichiers

| Fichier | Durée | Format | Pour |
|---|---|---|---|
| `media/teaser_fr_9x16.mp4` | 27 s | 1080 × 1920 | Reels, TikTok, Shorts, statut |
| `media/teaser_fr_4x5.mp4` | 27 s | 1080 × 1350 | Fil Facebook et Instagram |
| `media/video_fr_9x16.mp4` | 72 s | 1080 × 1920 | Présentation complète, vertical |
| `media/video_fr_4x5.mp4` | 72 s | 1080 × 1350 | Présentation complète, fil |

Les images viennent du **rendu de la carte KiCad** : les chemins allumés sont ceux de la vraie carte.
Le son est **le Morse lui-même**, synchronisé avec les LED, sur un fond musical discret. Il n'y a pas de
voix off : les textes sont incrustés (beaucoup regardent sans le son). Une mention « Rendu du circuit
KiCad, prototype » reste à l'écran pendant les plans de l'arbre, car la carte n'est pas encore
fabriquée.

On refait tout avec `python tools/make_video.py all` (à relancer après `tools/export_sim.py` si la
carte bouge).

## Le teaser (27 s)

| Temps | Image | Texte |
|---|---|---|
| 0–3,4 s | Points et traits jaunes qui apparaissent avec les bips de SOS | « Tu sais lire ça ? » |
| 3,4–6,6 s | Logo WORKSHOP DIY | LEARN MORSE · La carte qui t'apprend le code Morse |
| 6,6–13 s | L'arbre : S, O, S s'allument lettre par lettre | Chaque lettre suit son chemin : LED verte pour un point, LED rouge pour un trait. |
| 13–17,6 s | Toute la carte : la touche GO, l'écran, le buzzer, les NeoPixels | 8 touches jouent des mots : GO, STOP, LEFT, RIGHT, SOS… |
| 17,6–23 s | Les blocs entourés un par un | ESP32-C3 · 27 LED · OLED · Buzzer · NeoPixels · USB-C ou 3 piles AAA |
| 23–26,8 s | Logo, tête de robot | Joue avec la carte dans son simulateur. · Bientôt à l'atelier WORKSHOP DIY |

## La vidéo (72 s)

| Partie | Ce qu'on voit |
|---|---|
| Accroche, titre | Comme le teaser |
| Le Morse | E (un point, LED verte) puis T (un trait, LED rouge) |
| Une lettre pas à pas | R = point, trait, point, avec le chemin qui avance |
| Taper | Les touches POINT et TRAIT, K s'affiche sur l'écran |
| Les mots | La touche SOS joue le mot |
| Le quiz | La carte joue une lettre cachée, on la retrouve, BRAVO |
| Le menu | Les deux boutons : vitesse, son |
| **Charlieplexing** | 6 fils H / L / Z, une LED à la fois |
| **10 touches sur 1 broche** | L'échelle de 13 résistances et la tension de chaque touche |
| La carte | Les blocs entourés un par un |
| L'atelier | Découvrir, comprendre, jouer dans le simulateur, relever les défis |
| Fin | Logo, tête de robot |

## Textes de publication

**Court (Reels, TikTok, statut)**

> ··· — — — ··· Tu sais lire ça ?
> Learn Morse : une carte qui t'apprend le code Morse. Chaque lettre allume son chemin dans l'arbre.
> Bientôt en atelier : on joue avec la carte dans son simulateur, on comprend, on parle en Morse.
> #morse #electronique #arduino #esp32 #atelier #makers #STEM #WorkshopDIY

**Long (Facebook, écoles)**

> Nouveau projet à l'atelier WORKSHOP DIY : **Learn Morse**.
> Une carte électronique pour apprendre le code Morse en s'amusant : on tape des points et des traits,
> le chemin de la lettre s'allume dans un arbre de 27 LED, l'écran affiche la lettre et le buzzer la joue.
> 8 touches envoient des mots (GO, STOP, LEFT, RIGHT, SOS…), un mode quiz pour s'entraîner.
>
> Et derrière, de vraies notions d'électronique : **27 LED pilotées par 6 fils** (charlieplexing),
> **10 touches lues sur une seule broche** (pont diviseur et ADC), écran I2C, NeoPixels, USB-C ou piles.
>
> Atelier pour collèges et lycées : découvrir, comprendre, jouer dans le simulateur. Écoles, clubs et
> fablabs intéressés : contactez-nous.

## À faire avant de publier

- Vérifier les vidéos sur un téléphone, avec et sans le son.
- Ajouter un lien ou un QR code quand la page du projet existera (pas encore de dépôt public).
- Remplacer les rendus par des images de la vraie carte dès qu'elle sera fabriquée.
