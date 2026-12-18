"""
Aplatir PDF : PDF -> PDF avec toutes les zones de saisie aplaties.

Les champs de formulaire (texte, cases, listes, boutons radio, signatures)
deviennent du contenu fixe de la page : on voit toujours les valeurs, mais on
ne peut plus les modifier. Le texte reste du vrai texte (sélectionnable), pas
une image.

Rien n'est jamais écrit sur disque :
- le PDF est envoyé en corps brut (pas de multipart, que Werkzeug écrit sur
  disque au-delà de 500 Ko), lu en mémoire ;
- l'aplatissement et le nouveau PDF sont faits en mémoire ;
- pas de log des requêtes, pas de nom de fichier conservé ;
- réponses en Cache-Control: no-store.

Lancer :  pip install flask pymupdf
          python app.py   ->  ouvre le navigateur sur http://127.0.0.1:5001
Compiler en .exe :  build.bat
"""
import logging
import socket
import sys
import threading
import webbrowser
from io import BytesIO
from pathlib import Path

import pymupdf
from flask import Flask, Response, abort, request

MAX_MB = 100
BASE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
INDEX_HTML = (BASE_DIR / "index.html").read_text(encoding="utf-8")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024
logging.getLogger("werkzeug").setLevel(logging.ERROR)


@app.after_request
def no_store(resp):
    resp.headers["Cache-Control"] = "no-store, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    return resp


@app.get("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html")


def flatten(data: bytes, annots: bool) -> tuple[bytes, int]:
    doc = pymupdf.open(stream=data, filetype="pdf")
    try:
        if doc.needs_pass:
            raise ValueError("PDF protégé par mot de passe")
        nb_fields = sum(1 for page in doc for _ in page.widgets())

        # Si le PDF demande au lecteur de dessiner lui-même les valeurs
        # (NeedAppearances), on génère ces dessins avant d'aplatir,
        # sinon les valeurs disparaîtraient.
        if doc.need_appearances():
            for page in doc:
                for w in page.widgets():
                    w.update()

        # Aplatit : champs (widgets) et, si demandé, annotations
        # (commentaires, surlignages, tampons...).
        doc.bake(annots=annots, widgets=True)

        # Supprime ce qui reste du formulaire (AcroForm, et XFA s'il y en a).
        cat = doc.pdf_catalog()
        if doc.xref_get_key(cat, "AcroForm")[0] != "null":
            doc.xref_set_key(cat, "AcroForm", "null")

        buf = BytesIO()
        doc.save(buf, garbage=4, deflate=True)
        return buf.getvalue(), nb_fields
    finally:
        doc.close()


@app.post("/flatten")
def flatten_route():
    annots = request.args.get("annots", "1") == "1"
    data = request.get_data(cache=False)
    if not data.startswith(b"%PDF"):
        abort(400, "Ce n'est pas un PDF")
    try:
        result, nb = flatten(data, annots)
    except ValueError as e:
        abort(400, str(e))
    except Exception:
        abort(400, "PDF illisible")
    finally:
        del data
    return Response(
        result,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="aplati.pdf"',
            "X-Fields": str(nb),
            "Access-Control-Expose-Headers": "X-Fields",
        },
    )


@app.errorhandler(400)
@app.errorhandler(413)
def err(e):
    msg = e.description if e.code == 400 else f"Fichier trop gros (max {MAX_MB} Mo)"
    return Response(msg, status=e.code, mimetype="text/plain")


def free_port(preferred=5001):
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
    print(f"Aplatir PDF lance sur {url}")
    print("Rien n est enregistre. Ferme cette fenetre pour arreter.")
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port)
