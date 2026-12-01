# plan3D — reconstruction volumétrique depuis des plans PDF cotés

Prototype d'outil permettant de recréer une forme en 3D à partir d'un plan
PDF vectoriel coté. Tout le pipeline est déterministe et numérique : aucun
nombre ne transite par une image générée.

## Pipeline

```
PDF vectoriel coté → extraction (segments + cotes) → échelle réelle → JSON en mètres → extrusion 3D → OBJ/PNG + métriques
```

1. `make_test_pdf.py` — génère un PDF de test : page 1 = plan coté
   (12,40 m × 7,30 m, cloison à 5,00 m), page 2 = coupe cotée (hauteur 3,00 m).
2. `extract_plan.py` — lit le PDF avec PyMuPDF, extrait les traits vectoriels
   et les textes de cotes, associe chaque cote au segment le plus proche,
   calcule l'échelle (cote réelle / longueur PDF), vérifie la cohérence des
   cotes entre elles, détecte les boucles fermées (contour) et exporte
   `out/plan_extrait.json` en mètres réels.
3. `build_3d.py` — extrude le contour sur la hauteur lue sur la coupe, ajoute
   les cloisons, calcule les métriques exactes (longueur, largeur, hauteur,
   périmètre, surface, volume) et exporte `out/modele_3d.obj`,
   `out/metriques.json` et un rendu `out/modele_3d.png`.

## Utilisation

```bash
pip install -r requirements.txt
python3 make_test_pdf.py
python3 extract_plan.py
python3 build_3d.py
```

## Résultat de démonstration (out/)

| Métrique | Valeur |
|---|---|
| Longueur × largeur × hauteur | 12,40 × 7,30 × 3,00 m |
| Périmètre | 39,40 m |
| Surface au sol | 90,52 m² |
| Volume | 271,56 m³ |
| Cloison | à 5,00 m du mur, longueur 7,20 m |

## Limites connues du prototype

- Échelle supposée identique en x et en y (plans non déformés).
- Formes prismatiques uniquement (extrusion simple) ; la méthode par
  intersection de silhouettes multi-vues est la prochaine étape.
- Cotes en mètres uniquement (`12.40 m`) ; cm/mm à normaliser.
