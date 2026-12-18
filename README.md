# PDF Flattener

Deux petits outils Windows avec une interface glisser-déposer dans le navigateur.
Tout se passe en local et **en mémoire** : aucun fichier n'est enregistré sur le disque,
aucune requête n'est journalisée et les réponses ne sont pas mises en cache.

| Outil | Dossier | Ce qu'il fait |
|---|---|---|
| **Aplatir PDF** | `source-aplatir/` | PDF → PDF : aplatit toutes les zones de saisie (champs texte, cases à cocher, listes, boutons radio, signatures) et, en option, les annotations. Le texte reste du vrai texte, sélectionnable. |
| **PDF Image** | racine (`app.py`) | PDF → images → PDF : chaque page devient une image (72, 150 ou 300 DPI, en JPEG ou PNG), puis les images sont réassemblées en PDF. Le résultat ne contient plus aucun texte ni champ modifiable. |

`version-navigateur-seule.html` fait la conversion PDF → images → PDF entièrement dans le navigateur, sans serveur
(il faut un accès à Internet pour charger pdf.js et jsPDF depuis un CDN).

## Lancer avec Python

```powershell
pip install -r requirements.txt
python app.py                   # PDF Image   -> http://127.0.0.1:5000
python source-aplatir\app.py    # Aplatir PDF -> http://127.0.0.1:5001
```

Le navigateur s'ouvre tout seul. Si le port est déjà occupé, un port libre est choisi automatiquement.

## Compiler en .exe

- `build.bat` → `PDF Image\PDF Image.exe`
- `source-aplatir\build.bat` → `Aplatir PDF\Aplatir PDF.exe`

Le .exe est compilé en mode dossier : il faut garder tout le dossier (le .exe et `_internal`).
Ce mode évite que le programme se décompresse dans `%TEMP%` à chaque lancement.
Python n'est pas nécessaire sur le PC où l'on lance le .exe.

## Comment ça marche

- **Serveur :** Flask et [PyMuPDF](https://pymupdf.readthedocs.io/).
- **Envoi du PDF :** il est envoyé tel quel dans le corps de la requête, sans formulaire multipart, parce que Werkzeug écrit sur le disque les fichiers multipart de plus de 500 Ko.
- **Aplatissement :** `Document.bake()`. Si le PDF demande au lecteur d'afficher lui-même les valeurs des champs (`NeedAppearances`), le programme dessine ces valeurs avant d'aplatir pour qu'elles ne disparaissent pas.
