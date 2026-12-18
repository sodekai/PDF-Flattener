"""
PDF -> images -> PDF, 100 % en mémoire.

Rien n'est jamais écrit sur disque :
- le PDF est envoyé en corps brut (pas de multipart : Werkzeug écrit sur disque
  les fichiers multipart > 500 Ko), lu avec request.get_data() en mémoire ;
- le rendu (PyMuPDF) et le nouveau PDF sont construits en mémoire ;
- pas de log des requêtes, pas de nom de fichier conservé ;
- réponses en Cache-Control: no-store pour que le navigateur ne garde rien.

Lancer :  pip install flask pymupdf
          python app.py   ->  ouvre le navigateur sur http://127.0.0.1:5000

Compiler en .exe :  build.bat
"""
import logging
import socket
import sys
import threading
import webbrowser
from io import BytesIO
from pathlib import Path

import pymupdf as fitz
from flask import Flask, Response, abort, request

MAX_MB = 100
# Dans le .exe (PyInstaller), les fichiers embarqués sont dans sys._MEIPASS.
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
INDEX_HTML = (BASE_DIR / "index.html").read_text(encoding="utf-8")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024

# Pas de journal des requêtes (ni URL, ni IP).
logging.getLogger("werkzeug").setLevel(logging.ERROR)


@app.after_request
def no_store(resp):
    resp.headers["Cache-Control"] = "no-store, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    return resp


@app.get("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html")


def pdf_to_images_to_pdf(data: bytes, dpi: int, fmt: str) -> bytes:
    src = fitz.open(stream=data, filetype="pdf")
    out = fitz.open()
    try:
        for page in src:
            # 1) page -> image (en mémoire)
            pix = page.get_pixmap(dpi=dpi, alpha=False)
            img = pix.tobytes("jpeg", jpg_quality=90) if fmt == "jpeg" else pix.tobytes("png")
            # 2) image -> nouvelle page à la taille d'origine
            new_page = out.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, stream=img)
        buf = BytesIO()
        out.save(buf, garbage=4, deflate=True)
        return buf.getvalue()
    finally:
        src.close()
        out.close()


@app.post("/convert")
def convert():
    dpi = request.args.get("dpi", 150, type=int)
    if dpi not in (72, 150, 300):
        abort(400, "DPI invalide")
    fmt = request.args.get("fmt", "jpeg")
    if fmt not in ("jpeg", "png"):
        abort(400, "Format invalide")

    data = request.get_data(cache=False)
    if not data.startswith(b"%PDF"):
        abort(400, "Ce n'est pas un PDF")

    try:
        result = pdf_to_images_to_pdf(data, dpi, fmt)
    except Exception:
        abort(400, "PDF illisible ou protégé")
    finally:
        del data

    return Response(
        result,
        mimetype="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="resultat.pdf"'},
    )


@app.errorhandler(400)
@app.errorhandler(413)
def err(e):
    msg = e.description if e.code == 400 else f"Fichier trop gros (max {MAX_MB} Mo)"
    return Response(msg, status=e.code, mimetype="text/plain")


def free_port(preferred=5000):
    """Prend 5000 si libre, sinon un port libre choisi par le système."""
    for port in (preferred, 0):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return s.getsockname()[1]
            except OSError:
                continue


if __name__ == "__main__":
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    print(f"PDF -> Images -> PDF lance sur {url}")
    print("Rien n est enregistre. Ferme cette fenetre pour arreter.")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port)
