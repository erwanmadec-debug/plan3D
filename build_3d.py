"""Reconstruction 3D deterministe a partir du JSON extrait : extrusion du
contour, ajout des cloisons, metriques exactes, export OBJ + rendu PNG."""
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from shapely.geometry import Polygon

EPAISSEUR_CLOISON = 0.10


def perimetre(pts):
    return sum(math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))


def aire(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2.0


def main():
    with open("out/plan_extrait.json") as f:
        plan = json.load(f)

    contour = plan["contour_plan_m"]
    h = plan["hauteur_m"]
    poly = Polygon(contour)
    solide = trimesh.creation.extrude_polygon(poly, height=h)

    meshes = [solide]
    for clo in plan["cloisons_m"]:
        x = clo["x_m"]
        mur = trimesh.creation.box(extents=[EPAISSEUR_CLOISON, clo["longueur_m"], h])
        mur.apply_translation([x, clo["longueur_m"] / 2.0, h / 2.0])
        meshes.append(mur)
    scene = trimesh.Scene(meshes)
    scene.export("out/modele_3d.obj")

    xs = [p[0] for p in contour]
    ys = [p[1] for p in contour]
    longueur, largeur = max(xs) - min(xs), max(ys) - min(ys)
    surf = aire(contour)
    metriques = {
        "longueur_m": round(longueur, 3),
        "largeur_m": round(largeur, 3),
        "hauteur_m": h,
        "perimetre_m": round(perimetre(contour), 3),
        "surface_sol_m2": round(surf, 3),
        "volume_m3": round(surf * h, 3),
        "cloisons": plan["cloisons_m"],
    }
    with open("out/metriques.json", "w") as f:
        json.dump(metriques, f, indent=2, ensure_ascii=False)

    fig = plt.figure(figsize=(9, 6))
    ax = fig.add_subplot(111, projection="3d")
    for mesh in meshes:
        v, fcs = mesh.vertices, mesh.faces
        for tri in fcs:
            xs3 = [v[i][0] for i in tri] + [v[tri[0]][0]]
            ys3 = [v[i][1] for i in tri] + [v[tri[0]][1]]
            zs3 = [v[i][2] for i in tri] + [v[tri[0]][2]]
            ax.plot(xs3, ys3, zs3, color="steelblue", lw=0.6)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_zlabel("z (m)")
    ax.set_title("Reconstruction 3D a partir du PDF cote")
    fig.savefig("out/modele_3d.png", dpi=110)

    print(json.dumps(metriques, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
