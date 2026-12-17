# Dossier de Candidature — Cameroon AI Awards 2027 (JCIA 2027)

Ce dossier regroupe **tout ce qu'il faut pour la Page 4 sur 5 (Pièces jointes)** du formulaire officiel **Cameroon AI Awards 2027**, plus le **Pitch Deck 16:9** et le **guide de tournage** pour la personne qui réalise la vidéo de 3 minutes.

---

## Correspondance directe avec les 6 champs de la Page 4 sur 5

| # | Champ du formulaire CAIA 2027 | Statut | Fichier dans ce dossier |
| :---: | --- | :---: | --- |
| 1 | **CV actualisé (PDF)*** | 👤 À déposer par toi | Glisse ton fichier `CV_Ravel_Nghomsi.pdf` (+ CVs coéquipiers si équipe, max 10 fichiers) |
| 2 | **Photo du porteur de projet*** | 👤 À déposer par toi | Glisse une photo pro claire (`.jpg` / `.png`, max 10 MB) |
| 3 | **Logo du projet** | ✅ **Prêt** | `logo_safinum_lingua.jpg` *(copié par `build_all_pdfs.py`, ou dispo dans les artefacts)* |
| 4 | **Photocopie pièce d'identité (PDF)*** | 👤 À déposer par toi | Glisse le scan PDF de ta CNI ou Passeport camerounais |
| 5 | **Lien vidéo de présentation (≤ 3 min, YouTube / LinkedIn / Facebook)*** | 🎬 **Kit prêt à tourner** | `Pitch_Deck_Video_3min_Safinum_Lingua.html` (slides 16:9) + `Guide_Tournage_Video_3min.md` (texte exact slide par slide) |
| 6 | **Fiche technique du projet (PDF, 2 pages max)*** | ✅ **Prête à exporter** | `Fiche_Technique_CAIA_2027_2pages.pdf` (générée en 1 commande depuis `Fiche_Technique_Safinum_Lingua_CAIA_2027.html`) |

---

## Générer tous les PDF + copier les 2 logos en 1 seule commande

Dans ton terminal Linux, lance simplement :

```bash
/home/ravel/Documents/SAFINUM_FINALE/.venv/bin/python /home/ravel/Documents/SAFINUM_FINALE/CANDIDATURE_CAIA_2027_PRETE/build_all_pdfs.py
```

Cette commande génère automatiquement dans ce dossier :
1. **`Fiche_Technique_CAIA_2027_2pages.pdf`** — **Exactement 2 pages A4** (prête à uploader dans le champ *Fiche technique PDF*).
2. **`Pitch_Deck_Video_3min_Safinum_Lingua.pdf`** — **8 slides 16:9** à envoyer à la personne qui tourne/monte la vidéo.
3. **`logo_safinum_lingua.jpg`** (logo du projet) et **`logo_dev_space_ict.jpg`** (logo de l'équipe).

*(Alternative sans terminal : ouvre les fichiers `.html` dans Google Chrome puis `Ctrl + P` → **Enregistrer au format PDF**, en cochant « Graphiques d'arrière-plan ».)*
