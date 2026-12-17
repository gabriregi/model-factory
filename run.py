"""Generate catalog: STL + preview PNG + listing text + manifest. Usage: python run.py"""
import json, itertools
from pathlib import Path
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from families import FAMILIES

OUT = Path(__file__).parent / "out"
BED = 220.0  # max dimension that fits common printers

CATALOG = [
    ("screwdriver_rack", {"n": n, "hole_d": d}, f"Wall Screwdriver Rack {n} slots {d:g}mm",
     ["screwdriver holder", "tool organizer", "workshop", "wall mount", "garage"])
    for n, d in itertools.product([4, 6, 8], [6, 8, 10])
] + [
    ("cable_clip", {"cable_d": d}, f"Desk Cable Clip {d:g}mm cable",
     ["cable management", "cable clip", "desk organizer", "cord holder", "usb cable"])
    for d in [3, 4, 5, 6, 8, 10]
] + [
    ("desk_hook", {"thickness": t}, f"Desk Edge Hook for {t:g}mm desk",
     ["desk hook", "headphone hook", "bag hook", "desk organizer", "clamp hook"])
    for t in [18, 22, 25, 30, 38]
]


def validate(wp):
    s = wp.val()
    bb = s.BoundingBox()
    errs = []
    if not s.isValid(): errs.append("invalid solid")
    if len(wp.solids().vals()) != 1: errs.append("not a single solid")
    if s.Volume() <= 0: errs.append("zero volume")
    if max(bb.xlen, bb.ylen, bb.zlen) > BED: errs.append("exceeds bed size")
    return errs


def preview(wp, path):
    verts, tris = wp.val().tessellate(0.2, 0.3)
    pts = [(v.x, v.y, v.z) for v in verts]
    fig = plt.figure(figsize=(6, 6), dpi=150)
    ax = fig.add_subplot(111, projection="3d")
    import numpy as np
    P = np.array(pts); T = np.array(tris)
    tri = P[T]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    light = np.array([0.4, -0.6, 0.7]); light /= np.linalg.norm(light)
    k = 0.35 + 0.65 * np.clip(n @ light, 0, 1)
    base = np.array([0.31, 0.56, 0.97])
    cols = np.clip(k[:, None] * base, 0, 1)
    col = Poly3DCollection(tri, facecolors=cols, edgecolor="none")
    ax.add_collection3d(col)
    xs, ys, zs = zip(*pts)
    r = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)) / 2
    for setter, lo, hi in ((ax.set_xlim, min(xs), max(xs)), (ax.set_ylim, min(ys), max(ys)), (ax.set_zlim, min(zs), max(zs))):
        c = (lo + hi) / 2; setter(c - r, c + r)
    ax.view_init(25, -55); ax.set_axis_off()
    fig.savefig(path, bbox_inches="tight", facecolor="white"); plt.close(fig)


def listing(title, tags, dims, params):
    spec = ", ".join(f"{k}={v:g}" for k, v in params.items())
    return (f"{title}\n\nPrint-ready STL (millimetres, Z-up, no supports needed as oriented).\n"
            f"Overall size: {dims[0]:.0f} x {dims[1]:.0f} x {dims[2]:.0f} mm. Parameters: {spec}.\n"
            "Designed parametrically with +0.2 mm clearance on openings; suggested PLA/PETG, 0.2 mm layers, 3-4 walls, 20% infill.\n"
            "Digital file only - no physical item is shipped. Please scale 100%.\n\n"
            "Tags: " + ", ".join(tags))


def main():
    OUT.mkdir(exist_ok=True)
    manifest = []
    for fam, params, title, tags in CATALOG:
        wp = FAMILIES[fam](**params)
        errs = validate(wp)
        slug = fam + "_" + "_".join(f"{v:g}" for v in params.values())
        if errs:
            print("SKIP", slug, errs); continue
        d = OUT / slug; d.mkdir(exist_ok=True)
        cq.exporters.export(wp, str(d / f"{slug}.stl"), tolerance=0.05, angularTolerance=0.1)
        preview(wp, d / f"{slug}.png")
        bb = wp.val().BoundingBox()
        txt = listing(title, tags, (bb.xlen, bb.ylen, bb.zlen), params)
        (d / "listing.txt").write_text(txt, encoding="utf8")
        manifest.append({"slug": slug, "title": title, "params": params, "tags": tags})
        print("OK  ", slug)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf8")
    print(len(manifest), "models")


if __name__ == "__main__":
    main()
