"""Extraction vectorielle d'un PDF cote : segments, textes de cotes, echelle,
boucles fermees (contours), et export JSON en metres reels."""
import json
import math
import re
from collections import defaultdict

import pymupdf

COTE_RE = re.compile(r"(\d+[.,]\d+)\s*m\b", re.IGNORECASE)


def dist_point_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def seg_len(s):
    return math.hypot(s["x2"] - s["x1"], s["y2"] - s["y1"])


def extract_page(page):
    segments = []
    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                p1, p2 = it[1], it[2]
                segments.append({"x1": round(p1.x, 3), "y1": round(p1.y, 3),
                                 "x2": round(p2.x, 3), "y2": round(p2.y, 3)})
            elif it[0] == "re":
                r = it[1]
                x0, y0 = r.x0, r.y0
                x1, y1 = r.x1, r.y1
                for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                             ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
                    segments.append({"x1": round(a[0], 3), "y1": round(a[1], 3),
                                     "x2": round(b[0], 3), "y2": round(b[1], 3)})
    cotes = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                m = COTE_RE.search(span["text"])
                if m:
                    x0, y0, x1, y1 = span["bbox"]
                    cotes.append({"valeur_m": float(m.group(1).replace(",", ".")),
                                  "texte": span["text"].strip(),
                                  "cx": (x0 + x1) / 2, "cy": (y0 + y1) / 2})
    for cote in cotes:
        best = min(segments, key=lambda s: dist_point_seg(
            cote["cx"], cote["cy"], s["x1"], s["y1"], s["x2"], s["y2"]))
        cote["longueur_pdf_pt"] = round(seg_len(best), 3)
        cote["echelle_m_par_pt"] = cote["valeur_m"] / seg_len(best)
        cote["segment"] = best
    return segments, cotes


def find_closed_loops(segments, tol=2.0):
    key = lambda x, y: (round(x / tol), round(y / tol))
    coords = {}
    parent = list(range(len(segments)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    owner = {}
    for i, s in enumerate(segments):
        for x, y in ((s["x1"], s["y1"]), (s["x2"], s["y2"])):
            k = key(x, y)
            coords.setdefault(k, (x, y))
            if k in owner:
                union(i, owner[k])
            else:
                owner[k] = i

    comps = defaultdict(list)
    for i in range(len(segments)):
        comps[find(i)].append(i)

    loops = []
    for idxs in comps.values():
        deg = defaultdict(int)
        for i in idxs:
            s = segments[i]
            deg[key(s["x1"], s["y1"])] += 1
            deg[key(s["x2"], s["y2"])] += 1
        if len(idxs) >= 3 and all(d == 2 for d in deg.values()):
            adj = defaultdict(list)
            for i in idxs:
                s = segments[i]
                k1, k2 = key(s["x1"], s["y1"]), key(s["x2"], s["y2"])
                adj[k1].append(k2)
                adj[k2].append(k1)
            start = next(iter(adj))
            poly_keys, prev, cur = [start], None, start
            while True:
                nxt = [k for k in adj[cur] if k != prev]
                if not nxt:
                    break
                prev, cur = cur, nxt[0]
                if cur == start:
                    break
                poly_keys.append(cur)
            pts = [coords[k] for k in poly_keys]
            loops.append(pts)
    return loops


def aire_signee(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return a / 2.0


def main():
    doc = pymupdf.open("out/plan_test.pdf")
    plan_segs, plan_cotes = extract_page(doc[0])
    coupe_segs, coupe_cotes = extract_page(doc[1])

    toutes = plan_cotes + coupe_cotes
    echelle = sum(c["echelle_m_par_pt"] for c in toutes) / len(toutes)
    ecarts = [abs(c["echelle_m_par_pt"] - echelle) / echelle for c in toutes]
    if max(ecarts) > 0.01:
        raise ValueError(f"Cotes incoherentes entre elles : ecarts relatifs {ecarts}")

    loops = find_closed_loops(plan_segs)
    contour = max(loops, key=lambda p: abs(aire_signee(p)))
    xs = [p[0] for p in contour]
    ys = [p[1] for p in contour]
    x0, y0 = min(xs), min(ys)
    contour_m = [[round((x - x0) * echelle, 3), round((y - y0) * echelle, 3)] for x, y in contour]

    hauteur = next(c for c in coupe_cotes
                   if abs(c["segment"]["y2"] - c["segment"]["y1"])
                   > abs(c["segment"]["x2"] - c["segment"]["x1"]))["valeur_m"]

    segments_cotes = [c["segment"] for c in plan_cotes]
    cloisons = []
    for s in plan_segs:
        if s in segments_cotes:
            continue
        mx, my = (s["x1"] + s["x2"]) / 2, (s["y1"] + s["y2"]) / 2
        if x0 + 1 < mx < max(xs) - 1 and y0 + 1 < my < max(ys) - 1 and seg_len(s) > 50:
            cloisons.append({"x_m": round((mx - x0) * echelle, 3),
                             "longueur_m": round(seg_len(s) * echelle, 3)})

    resultat = {
        "echelle_m_par_pt": round(echelle, 6),
        "pt_par_m": round(1.0 / echelle, 3),
        "coherence_cotes": {"ecart_max_relatif": round(max(ecarts), 6), "ok": True},
        "cotes_lues": [{"texte": c["texte"], "valeur_m": c["valeur_m"],
                        "longueur_pdf_pt": c["longueur_pdf_pt"]} for c in toutes],
        "contour_plan_m": contour_m,
        "cloisons_m": cloisons,
        "hauteur_m": hauteur,
    }
    with open("out/plan_extrait.json", "w") as f:
        json.dump(resultat, f, indent=2, ensure_ascii=False)
    print(json.dumps(resultat, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
