#!/usr/bin/env python3
"""Génère les PDF officiels JCIA 2027 depuis Dossier_Candidature_JCIA_2027.html :
  1. Fiche_Technique_CAIA_2027_2pages.pdf (exactement 2 pages pour le Google Form)
  2. Dossier_Complet_CAIA_2027.pdf (3 pages avec l'annexe architecture & 11 langues)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HTML = HERE / "Dossier_Candidature_JCIA_2027.html"
PDF_FULL = HERE / "Dossier_Complet_CAIA_2027.pdf"
PDF_2P = HERE / "Fiche_Technique_CAIA_2027_2pages.pdf"
LOGO_SRC = Path("/home/ravel/.gemini/antigravity/brain/3fe554ee-1ce7-4d7c-b01b-9cb3abd01de7/logo_dev_space_ict_1797172881369.jpg")
LOGO_DST = HERE / "logo_dev_space_ict.jpg"


def render_with_browser(html_path: Path, pdf_path: Path) -> bool:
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
    return False


def render_with_weasyprint(html_path: Path, pdf_path: Path) -> bool:
    try:
        from weasyprint import HTML as WPHTML  # type: ignore
        WPHTML(str(html_path)).write_pdf(str(pdf_path))
        return True
    except Exception:
        return False


def split_first_two_pages(src: Path, dst: Path) -> None:
    try:
        from pypdf import PdfReader, PdfWriter  # type: ignore
        reader = PdfReader(str(src))
        writer = PdfWriter()
        for page in reader.pages[:2]:
            writer.add_page(page)
        with open(dst, "wb") as f:
            writer.write(f)
        print(f"OK (2 pages) : {dst}")
        return
    except Exception:
        pass
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(str(src))
        out = fitz.open()
        out.insert_pdf(doc, from_page=0, to_page=min(1, len(doc) - 1))
        out.save(str(dst))
        print(f"OK (2 pages) : {dst}")
        return
    except Exception:
        pass
    shutil.copy2(src, dst)
    print(f"Copie complète (installer pypdf pour couper à 2 pages) : {dst}")


def main() -> int:
    if LOGO_SRC.exists() and not LOGO_DST.exists():
        shutil.copy2(LOGO_SRC, LOGO_DST)
    if not HTML.exists():
        print(f"Introuvable : {HTML}", file=sys.stderr)
        return 1
    ok = render_with_browser(HTML, PDF_FULL) or render_with_weasyprint(HTML, PDF_FULL)
    if not ok:
        print("Aucun moteur headless (chrome/chromium/weasyprint) détecté.")
        print(f"Ouvre {HTML} dans Chrome puis Ctrl+P -> Enregistrer au format PDF.")
        return 1
    print(f"OK (complet) : {PDF_FULL}")
    split_first_two_pages(PDF_FULL, PDF_2P)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
