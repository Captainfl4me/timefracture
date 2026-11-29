# Direction artistique (exploratoire)

Base visuelle pour le premier niveau et les joueurs de **TIMEFRACTURE — Les Éclats du Temps**.
Tout est généré procéduralement (pixel art, stdlib Python uniquement) par `tools/generate_art.py` :

```bash
python3 tools/generate_art.py
```

Le script régénère les PNG, la scène mockup et l'aperçu. Éditer le script plutôt que les PNG à la main.

## Concept

Le temps s'est brisé : des **éclats de temps** (shards cyan/magenta) ont fracturé le monde.
Les 4+ joueurs co-op sont des **Gardiens du Temps venus d'époques différentes**, chacun avec
sa palette et sa silhouette (utile pour distinguer les joueurs en top-down) :

| Joueur | Époque | Palette | Détail signature |
|---|---|---|---|
| `player_ancient.png` | Passé / horloge | ambre, bronze | capuche pointue, engrenage d'épaule |
| `player_nature.png`  | Présent / nature | vert | pousse de feuilles sur la tête |
| `player_future.png`  | Futur | cyan, acier | dôme-visor + antenne |
| `player_void.png`    | Paradoxe / vide | violet, magenta | cornes + pixels de glitch |

Le premier niveau, **« Le Clocher Fendu »**, est une cour top-down 960x540 entourée de murs de
pierre, avec un **clocher fendu géant au centre** (clock face fissurée + rift lumineux au cœur),
une place pavée, 4 éclats de rift aux coins de la place, des arbres/maisons (écho au logo),
des piliers, un coffre (SPEC 2.3) et une porte sud (sortie). Les 4 joueurs spawnent devant la porte.

Aperçu : [level_1_preview.png](level_1_preview.png) — scène Godot : `scenes/levels/level_1_mockup.tscn`
(ouvrir avec `godot --path .`, les PNG sont importés au premier lancement).

## Inventaire des assets générés

- `assets/characters/` : 4 sprites joueurs 32x32 (haut) + template `scenes/characters/player.tscn`
  (nœud `Player` Rust + Sprite2D ; changer la texture par joueur).
- `assets/props/` : `ground_grass`, `ground_cobble`, `wall_stone`, `door_wood`, `chest`,
  `tree`, `house`, `pillar`, `shard_rift` (32x32) et `clock_tower` (96x96).
- `assets/objects/` : `item_time_shard` (objet principal) et `item_hourglass` (objet secondaire,
  pour tester le changement d'objet, SPEC 2.4), 16x16.

Pixel art avec filtre **Nearest** (`texture_filter = 1` dans les scènes) pour rester net.

## Pistes à explorer ensuite

- Variantes d'animation (2-4 frames de marche par joueur) dans le même script.
- Tileset Godot propre (TileMap) pour remplacer les TextureRect du mockup.
- Éclats de rift animés (pulsation) + PointLight2D pour le glow.
- Palettes alternatives par niveau (biome "passé" sépia, "futur" néon...).
- Icônes d'objets dans le HUD (`assets/ui/`).
