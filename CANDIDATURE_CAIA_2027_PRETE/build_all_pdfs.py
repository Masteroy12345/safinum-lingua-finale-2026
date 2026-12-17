#!/usr/bin/env python3
"""Copie les 2 logos officiels et génère les 2 PDF prêts à uploader pour CAIA 2027 :
  1. logo_safinum_lingua.jpg  (Logo du projet — champ Google Form 'Logo de votre projet')
  2. logo_dev_space_ict.jpg   (Logo de l'équipe Dev space ICT)
  3. Fiche_Technique_CAIA_2027_2pages.pdf  (2 pages A4 — champ Google Form 'Fiche technique PDF')
  4. Pitch_Deck_Video_3min_Safinum_Lingua.pdf (8 slides 16:9 pour la personne qui tourne la vidéo)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARTIFACT_DIR = Path("/home/ravel/.gemini/antigravity/brain/3fe554ee-1ce7-4d7c-b01b-9cb3abd01de7")

LOGOS = [
    (ARTIFACT_DIR / "safinum_lingua_logo_1797185167776.jpg", HERE / "logo_safinum_lingua.jpg"),
    (ARTIFACT_DIR / "logo_dev_space_ict_1797172881369.jpg", HERE / "logo_dev_space_ict.jpg"),
]

JOBS = [
    (HERE / "Fiche_Technique_Safinum_Lingua_CAIA_2027.html", HERE / "Fiche_Technique_CAIA_2027_2pages.pdf"),
    (HERE / "Pitch_Deck_Video_3min_Safinum_Lingua.html", HERE / "Pitch_Deck_Video_3min_Safinum_Lingua.pdf"),
    (HERE / "Guide_Tournage_Video_3min.html", HERE / "Guide_Tournage_Video_3min.pdf"),
    (HERE / "Charte_Ethique_UNESCO_CAIA_2027.html", HERE / "Charte_Ethique_UNESCO_CAIA_2027.pdf"),
]


def render_pdf(html_path: Path, pdf_path: Path) -> bool:
    for bin_name in ("google-chrome", "chromium", "chromium-browser", "brave-browser"):
        exe = shutil.which(bin_name)
        if exe:
            subprocess.run(
                [
                    exe,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-sandbox",
                    f"--print-to-pdf={pdf_path}",
                    "--no-pdf-header-footer",
                    html_path.as_uri(),
                ],
                check=True,
            )
            return True
    try:
        from weasyprint import HTML as WPHTML  # type: ignore
        WPHTML(str(html_path)).write_pdf(str(pdf_path))
        return True
    except Exception:
        return False


def main() -> int:
    for src, dst in LOGOS:
        if src.exists():
            shutil.copy2(src, dst)
            print(f"[OK] Logo copié : {dst.name}")
        else:
            print(f"[WARN] Logo source introuvable : {src}", file=sys.stderr)

    for html_path, pdf_path in JOBS:
        if not html_path.exists():
            print(f"[ERR] HTML introuvable : {html_path}", file=sys.stderr)
            return 1
        if render_pdf(html_path, pdf_path):
            print(f"[OK] PDF généré : {pdf_path.name}")
        else:
            print(f"[INFO] Ouvre {html_path} dans Chrome puis Ctrl+P -> Enregistrer au format PDF.")
            return 1

    print("\nTout est prêt dans :", HERE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
