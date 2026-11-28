# Guide de contribution

Ce document est le guide de contributions. Il définit les règles à respecter pour contribuer sur le projet.

## Architecture des fichiers

Le projet est un projet **Godot 4** (les fichiers du projet sont à la racine du dépôt) dont toute la logique est écrite en **Rust** via une GDExtension (dossier `rust/`) :

- `scenes/` : regroupe l'ensemble des scènes (.tscn). Peut être sous-découpé au besoin (ex: `scenes/levels/` si plusieurs scènes par niveau)
- `assets/` : regroupe l'ensemble des ressources importées (éléments graphiques, sons, etc.). Sous-découpé en grandes catégories :
  - `ui/` : éléments graphiques notamment les menus et zones textuelles
  - `props/` : éléments de décor
  - `objects/` : armes, objets récupérables par le joueur
  - `characters/` : éléments associés aux personnages
- `rust/` : crate Rust (GDExtension) contenant tout le code du jeu (logique, nœuds personnalisés). Compiler avec `cargo build --manifest-path rust/Cargo.toml`
- `documentation/` : spécifications et guide de contribution
- `project.godot`, `icon.svg`, `timefracture.gdextension` : configuration du projet Godot et de l'extension Rust. Ne pas renommer le crate Rust sans mettre à jour les chemins des bibliothèques dans `timefracture.gdextension`.

## Utilisation de git

Il est important de séparer autant que possible le développement des différentes fonctionnalités dans des branches différentes. Lorsque ces fonctionnalités atteignent un niveau de maturité suffisantes elles seront combinées à la branche principale (main). Puis, lorsque la branche principale aura atteinte une maturité suffisante en fonction des attendues de la version, elle sera tag et une release sera créée.

Il est important de correctement nommé les commits et si besoin ajouté une description si les changements apportés sont trop nombreux.