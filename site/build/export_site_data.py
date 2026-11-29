"""Export REAL CytoQuant data for the static website prototype (site/).

Everything the site displays as a result comes from saved result files listed in results/registry.json;
images are BBBC039v1 (CC0) rendered for display (percentile contrast stretch, 8-bit) and TXL-PBC is not
shown as imagery (only aggregate results), keeping redistribution within the CC0 dataset.

Usage: .venv\\Scripts\\python.exe site/build/export_site_data.py
Writes site/assets/img/*.png and site/assets/data/*.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from imageio.v3 import imwrite
from skimage.measure import approximate_polygon, find_contours
from skimage.transform import resize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from cytoquant.benchmarking.matching import match, overlap_table, relabel  # noqa: E402
from cytoquant.detection import txlpbc as TX  # noqa: E402
from cytoquant.detection.metrics import match_image  # noqa: E402
from cytoquant.ingestion.bbbc039 import BBBC039Paths, load_image, load_mask, read_split  # noqa: E402
from cytoquant.morphology.features import object_features  # noqa: E402
from cytoquant.robustness.perturbations import LEVELS, perturb  # noqa: E402
from cytoquant.segmentation import algorithm_b, algorithm_c  # noqa: E402

OUT = ROOT / "site" / "assets"
IMG, DAT = OUT / "img", OUT / "data"
P = BBBC039Paths(ROOT / "datasets" / "extracted" / "BBBC039")
REG = json.loads((ROOT / "results" / "registry.json").read_text())
TEST = {k.split(" · ")[0]: ROOT / v for k, v in REG["test_runs"].items()}
VAL = {k.split(" · ")[0]: ROOT / v for k, v in REG["validation_runs"].items()}
TEST_STEMS = read_split(P, "test")
VAL_STEMS = read_split(P, "validation")
WORKBENCH = ["K01_s5", "A12_s7", "D08_s7", "E07_s1", "C07_s5", "N21_s1", "P07_s8", "F08_s7"]
FEATS = ["area", "perimeter", "circularity", "eccentricity", "solidity", "equivalent_diameter", "mean_intensity"]


def _clean(o):
    """JSON has no NaN: undefined values (e.g. AP of a class with no boxes) become null."""
    if isinstance(o, (float, np.floating)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    return o


def jdump(name, obj):
    (DAT / name).write_text(json.dumps(_clean(obj), separators=(",", ":"), allow_nan=False))


def display8(img, lo=0.5, hi=99.8):
    a, b = np.percentile(img, [lo, hi])
    return (np.clip((img.astype(np.float32) - a) / max(b - a, 1e-6), 0, 1) * 255).astype(np.uint8)


def contour(mask, ox=0.0, oy=0.0, scale=1.0, tol=0.7):
    cs = find_contours(np.pad(mask, 1).astype(float), 0.5)
    if not cs:
        return ""
    c = max(cs, key=len)
    c = approximate_polygon(c, tol) - 1
    return " ".join(f"{(x * scale) - ox:.1f},{(y * scale) - oy:.1f}" for y, x in c)


def stem_of(fragment, stems):
    return next(s for s in stems if fragment in s)


def short(stem):
    return stem.replace("IXMtest_", "")[:10].rstrip("_")


def pred_of(run_dir, stem):
    return np.load(run_dir / "predictions" / f"{stem}.npz")["labels"]


def classify(gt, pred):
    """Per-object classes with the benchmark's own matching and split/merge rules."""
    t = overlap_table(gt, pred)
    m = match(t, 0.5)
    inter = t.intersections.astype(float)
    pa, ga = t.pred_areas, t.gt_areas
    frac_pred = inter / np.maximum(pa[None, :], 1) if inter.size else inter
    frac_gt = inter / np.maximum(ga[:, None], 1) if inter.size else inter
    contained = (frac_gt >= 0.5).sum(axis=0) if inter.size else np.zeros(t.n_pred)
    frags = ((frac_pred >= 0.5) & (frac_gt >= 0.1)).sum(axis=1) if inter.size else np.zeros(t.n_gt)
    p_tp = set((m.pred_idx + 1).tolist())
    g_m = dict(zip((m.gt_idx + 1).tolist(), m.iou.tolist()))
    p_iou = dict(zip((m.pred_idx + 1).tolist(), m.iou.tolist()))
    return p_tp, g_m, p_iou, contained, frags


def layer_objects(lab, img, kind, info):
    lab = relabel(lab).astype(np.int32)
    feats = object_features(lab, img).set_index("label")
    p_tp, g_m, p_iou, contained, frags = info
    objs = []
    for i in range(1, int(lab.max()) + 1):
        mk = lab == i
        if not mk.any():
            continue
        f = feats.loc[i]
        o = {"id": i, "p": contour(mk), "f": [round(float(f[k]), 3) if np.isfinite(f[k]) else None for k in FEATS],
             "b": bool(f.touches_border)}
        if kind == "pred":
            o["c"] = "tp" if i in p_tp else "fp"
            o["iou"] = round(p_iou.get(i, 0.0), 3)
            o["merge"] = int(contained[i - 1]) >= 2 if len(contained) else False
        else:
            o["c"] = "matched" if i in g_m else "missed"
            o["split"] = int(frags[i - 1]) >= 2 if len(frags) else False
        objs.append(o)
    return objs


def export_workbench():
    per = {a: pd.read_csv(d / "per_image.csv").set_index("stem") for a, d in TEST.items()}
    specimens = []
    for frag in WORKBENCH:
        st = stem_of(frag, TEST_STEMS)
        idx = TEST_STEMS.index(st) + 1
        img, gt = load_image(P, st), relabel(load_mask(P, st)).astype(np.int32)
        d8 = display8(img)
        imwrite(IMG / f"spec_{short(st)}.png", d8)
        imwrite(IMG / f"thumb_{short(st)}.png", (resize(d8, (87, 116), anti_aliasing=True) * 255).astype(np.uint8))
        layers, metrics, missed = {}, {}, {}
        for a, run in TEST.items():
            pred = relabel(pred_of(run, st) if a != "D" else np.load(ROOT / "results/cellpose_raw/test" / f"{st}.npz")["labels"]).astype(np.int32)
            info = classify(gt, pred)
            layers[a] = layer_objects(pred, img, "pred", info)
            missed[a] = sorted(set(range(1, int(gt.max()) + 1)) - set(info[1].keys()))
            if a == "C":
                layers["GT"] = layer_objects(gt, img, "gt", info)
            r = per[a].loc[st]
            areas = [o["f"][0] for o in layers[a]]
            metrics[a] = {"gt": int(r.gt_count), "pred": int(r.pred_count), "tp": int(r.tp), "fp": int(r.fp),
                          "fn": int(r.fn), "f1": round(float(r.f1), 4), "dice": round(float(r.fg_dice), 4),
                          "merges": int(r.n_merge_pred), "splits": int(r.n_split_gt),
                          "time": round(float(r.algo_time_s), 4), "mean_area": round(float(np.mean(areas)), 1) if areas else None}
        jdump(f"spec_{short(st)}.json", {"stem": st, "short": short(st), "index": idx, "layers": layers, "metrics": metrics, "missed": missed})
        specimens.append({"stem": st, "short": short(st), "index": idx, "w": int(img.shape[1]), "h": int(img.shape[0]),
                          "gt": int(gt.max()), "dtype": str(img.dtype), "max": int(img.max()),
                          "saturated": bool((img >= 4095).any())})
        print("specimen", st[:20])
    return specimens


def export_atlas(specimens):
    rng = np.random.default_rng(7)
    rows, pop = [], []
    for s in specimens:
        st = s["stem"]
        img = load_image(P, st)
        d8 = display8(img)
        gt = relabel(load_mask(P, st)).astype(np.int32)
        pred = relabel(pred_of(TEST["C"], st)).astype(np.int32)
        p_tp, g_m, p_iou, *_ = classify(gt, pred)
        f = object_features(pred, img)
        for _, r in f.iterrows():
            if r.touches_border or r.label not in p_tp or not np.isfinite(r.circularity):
                continue
            pop.append([round(float(r[k]), 3) for k in FEATS])
            rows.append((st, s["short"], int(r.label), r, p_iou.get(int(r.label), 0)))
    popa = np.array(pop)
    circ = popa[:, 2]
    qs = np.quantile(circ, np.linspace(0, 1, 7))
    chosen = []
    for lo, hi in zip(qs[:-1], qs[1:]):
        idx = [i for i in range(len(rows)) if lo <= circ[i] <= hi]
        chosen += list(rng.choice(idx, 8, replace=False))
    atlas = []
    for n, i in enumerate(sorted(set(chosen), key=lambda k: rows[k][3].area), 1):
        st, sh, lab_id, r, iou = rows[i]
        img = load_image(P, st)
        d8 = display8(img)
        pred = relabel(pred_of(TEST["C"], st)).astype(np.int32)
        cy, cx = int(r.centroid_y), int(r.centroid_x)
        H = 40
        y0, x0 = max(0, cy - H), max(0, cx - H)
        y1, x1 = min(img.shape[0], y0 + 2 * H), min(img.shape[1], x0 + 2 * H)
        crop = d8[y0:y1, x0:x1]
        name = f"nuc_{n:03d}.png"
        imwrite(IMG / name, crop)
        mk = (pred == lab_id)[y0:y1, x0:x1]
        atlas.append({"n": n, "img": name, "w": int(x1 - x0), "h": int(y1 - y0), "p": contour(mk),
                      "spec": sh, "stem": st, "label": lab_id, "cx": cx, "cy": cy, "iou": round(float(iou), 3),
                      "f": [round(float(r[k]), 3) for k in FEATS], "sat": bool(r.saturated)})
    jdump("atlas.json", {"features": FEATS, "units": ["px²", "px", "", "", "", "px", "a.u. (12-bit)"],
                         "nuclei": atlas, "population": popa.tolist(),
                         "source": f"{TEST['C'].name}: matched (IoU≥0.5), non-border predicted nuclei in "
                                   f"{len(specimens)} test specimens; sample stratified by circularity (seed 7)"})
    print("atlas", len(atlas), "of", len(popa))


def export_benchmarks():
    out = {"runs": {}, "comparisons": {}}
    for a, d in TEST.items():
        s = json.loads((d / "summary.json").read_text())
        per = pd.read_csv(d / "per_image.csv")
        th = sorted(float(c.split("@")[1]) for c in per.columns if c.startswith("tp@"))
        sweep = [2 * per[f"tp@{t:.2f}"].sum() / (per.gt_count.sum() + per.pred_count.sum()) for t in th]
        out["runs"][a] = {"run_id": s["run_id"], "algorithm": s["algorithm"], "config": s["config_file"],
                          "sha": s["config_sha256"][:12], "primary": s["primary"],
                          "sens": s["sensitivity_gt_min_area_30px"], "sweep_t": th, "sweep_f1": sweep,
                          "counts": per[["stem", "gt_count", "pred_count"]].values.tolist(),
                          "f1_img": per.f1.round(4).tolist()}
    for name in ["A_otsu_cc_vs_C_optimized_test", "B_watershed_vs_C_optimized_test",
                 "C_optimized_vs_D_cellpose_test_REFERENCE_possibly_contaminated", "A_otsu_cc_vs_B_watershed_test"]:
        c = pd.read_csv(ROOT / "results/comparisons" / name / "comparison.csv")
        out["comparisons"][name] = c.replace({np.nan: None}).to_dict("records")
    out["timing"] = json.loads((ROOT / REG["timing"]).read_text())["algorithms"]
    out["timing_protocol"] = json.loads((ROOT / REG["timing"]).read_text())["protocol"]
    cp = pd.read_csv(ROOT / "results/cellpose_raw/test/timing.csv")
    out["timing"]["D_cellpose_nuclei"] = {"algo_s_per_image_mean": float(cp.algo_time_s.mean()),
                                          "images_per_s": float(1 / cp.algo_time_s.mean()), "note": "single pass, separate env"}
    ab = pd.read_csv(ROOT / REG["ablation"] / "ablation.csv")
    out["ablation"] = ab.to_dict("records")
    # TXL-PBC precision-recall curves at IoU 0.5 from the frozen test predictions
    det = ROOT / REG["txlpbc_detection"]
    ds = json.loads((det / "summary.json").read_text())
    pr = pd.read_csv(det / "predictions.csv")
    R = ROOT / "datasets/extracted/TXL-PBC_repo/TXL-PBC"
    curves = {}
    gts = {}
    for st in TX.list_images(R, "test"):
        im = TX.load_rgb(R, "test", st)
        gts[st] = TX.load_boxes(R, "test", st, im.shape[:2])
    for c, name in TX.CLASSES.items():
        S, Tp, n = [], [], 0
        for st, g in gts.items():
            gb = g[g.cls == c][["x1", "y1", "x2", "y2"]].to_numpy(float)
            n += len(gb)
            p = pr[(pr.image == st) & (pr.cls == c)]
            if len(p):
                s = p.score.to_numpy(float)
                S.append(s)
                Tp.append(match_image(gb, p[["x1", "y1", "x2", "y2"]].to_numpy(float), s, 0.5))
        s, t = np.concatenate(S), np.concatenate(Tp)
        o = np.argsort(-s, kind="stable")
        ctp = np.cumsum(t[o])
        rec, prec = ctp / n, ctp / np.arange(1, len(o) + 1)
        k = np.unique(np.linspace(0, len(o) - 1, 120).astype(int))
        curves[name] = {"r": rec[k].round(4).tolist(), "p": prec[k].round(4).tolist(), "n_gt": n, "ap50": ds["per_class"][name]["AP50"]}
    out["txlpbc"] = {"run_id": det.name, "mAP50": ds["mAP50"], "mAP50_95": ds["mAP50_95"], "ci": ds["mAP50_ci95"],
                     "per_class": ds["per_class"], "by_source": ds["by_source"], "pr": curves,
                     "n_images": ds["n_images"], "n_boxes": ds["n_gt_boxes"]}
    jdump("benchmarks.json", out)
    print("benchmarks ok")


def export_robustness():
    st = VAL_STEMS[5]
    img, gt = load_image(P, st), relabel(load_mask(P, st)).astype(np.int32)
    pb = algorithm_b.DEFAULT_CONFIG
    pc = {**algorithm_c.DEFAULT_CONFIG, **yaml.safe_load((ROOT / "configs/frozen/C.yaml").read_text())["params"]}
    from cytoquant.benchmarking.metrics import evaluate_image
    from cytoquant.segmentation.classical import run_pipeline
    kinds = ["none", "gaussian_noise", "blur", "reduced_contrast", "uneven_illumination"]
    frames = []
    ref8 = None
    for k in kinds:
        for li, lv in ([(0, 0.0)] if k == "none" else list(enumerate(LEVELS[k], 1))):
            x = img if k == "none" else perturb(img, k, lv, seed=11)
            # display with the ORIGINAL image's stretch so degradation stays visible
            a_, b_ = np.percentile(img, [0.5, 99.8])
            d8 = (np.clip((x.astype(np.float32) - a_) / (b_ - a_), 0, 1) * 255).astype(np.uint8)
            small = (resize(d8, (260, 348), anti_aliasing=True) * 255).astype(np.uint8)
            name = f"rob_{k}_{li}.png"
            imwrite(IMG / name, small)
            entry = {"kind": k, "level": li, "value": lv, "img": name}
            for a, p in [("B", pb), ("C", pc)]:
                pred = relabel(run_pipeline(x, p)).astype(np.int32)
                e = evaluate_image(gt, pred)
                entry[a] = {"f1": round(e["f1"], 3), "pred": e["pred_count"],
                            "p": [contour(pred == i, scale=0.5, tol=0.6) for i in range(1, int(pred.max()) + 1)][:400]}
            frames.append(entry)
        print("robustness", k)
    rs = pd.read_csv(ROOT / REG["robustness"] / "summary.csv")
    jdump("robustness.json", {"specimen": st, "short": short(st), "gt": int(gt.max()), "frames": frames,
                              "levels": LEVELS, "population": rs.to_dict("records"),
                              "run_id": Path(REG["robustness"]).name})


def crop_entry(split, run_dir, frag, target, half=90, algo="C", title="", note="", kind=""):
    stems = TEST_STEMS if split == "test" else VAL_STEMS
    st = stem_of(frag, stems)
    img, gt = load_image(P, st), relabel(load_mask(P, st)).astype(np.int32)
    pred = relabel(pred_of(run_dir, st)).astype(np.int32)
    info = classify(gt, pred)
    cy, cx = target
    y0, x0 = int(np.clip(cy - half, 0, img.shape[0] - 2 * half)), int(np.clip(cx - half, 0, img.shape[1] - 2 * half))
    sl = (slice(y0, y0 + 2 * half), slice(x0, x0 + 2 * half))
    d8 = display8(img)[sl]
    name = f"fail_{kind}.png"
    imwrite(IMG / name, d8)
    po = [o for o in layer_objects(pred[sl], img[sl], "pred", classify(gt[sl], pred[sl]))]
    go = [o for o in layer_objects(gt[sl], img[sl], "gt", classify(gt[sl], pred[sl]))]
    per = pd.read_csv(run_dir / "per_image.csv").set_index("stem").loc[st]
    return {"kind": kind, "title": title, "note": note, "img": name, "size": 2 * half, "split": split, "algo": algo,
            "run_id": run_dir.name, "stem": st, "short": short(st), "pred": po, "gt": go,
            "image_metrics": {"gt": int(per.gt_count), "pred": int(per.pred_count), "tp": int(per.tp),
                              "fp": int(per.fp), "fn": int(per.fn), "f1": round(float(per.f1), 3),
                              "merges": int(per.n_merge_pred), "splits": int(per.n_split_gt)}}


def find_target(split, run_dir, frag, want):
    stems = TEST_STEMS if split == "test" else VAL_STEMS
    st = stem_of(frag, stems)
    gt = relabel(load_mask(P, st)).astype(np.int32)
    pred = relabel(pred_of(run_dir, st)).astype(np.int32)
    t = overlap_table(gt, pred)
    inter = t.intersections.astype(float)
    if want == "merge":
        cont = (inter / np.maximum(t.gt_areas[:, None], 1) >= 0.5).sum(axis=0)
        j = int(np.argmax(cont)) + 1
        ys, xs = np.where(pred == j)
    elif want == "split":
        fr = ((inter / np.maximum(t.pred_areas[None, :], 1) >= 0.5) & (inter / np.maximum(t.gt_areas[:, None], 1) >= 0.1)).sum(axis=1)
        j = int(np.argmax(fr)) + 1
        ys, xs = np.where(gt == j)
    elif want == "missed":
        m = match(t, 0.5)
        missed = sorted(set(range(1, t.n_gt + 1)) - set((m.gt_idx + 1).tolist()))
        # densest cluster of misses
        cents = np.array([np.argwhere(gt == i).mean(0) for i in missed])
        k = int(np.argmax([(np.linalg.norm(cents - c, axis=1) < 60).sum() for c in cents]))
        return tuple(cents[k].astype(int))
    elif want == "largest_pred":
        j = int(np.argmax(t.pred_areas)) + 1
        ys, xs = np.where(pred == j)
    elif want == "corner":  # darker, vignetted corner: noise detections stay separate there
        return (100, 100)
    else:  # centre of image
        return (gt.shape[0] // 2, gt.shape[1] // 2)
    return (int(ys.mean()), int(xs.mean()))


def export_failures():
    E = []
    specs = [
        ("missed", "test", TEST["C"], "A12_s7", "missed", "Missed nuclei — fragment cluster",
         "Small, bright fragments annotated as separate nuclei; the distance-transform watershed finds too few markers. "
         "Morphology is consistent with fragmented or condensed chromatin (not confirmable: no viability or compound labels)."),
        ("false", "validation", VAL["A"], "L10_s6", "corner", "False detections — empty field",
         "This field contains no annotated nuclei. Global Otsu always splits the histogram, so camera noise becomes 4,406 objects. "
         "Crop from the darker, vignetted corner; in the brighter centre the noise fuses into one giant object. "
         "B and C report zero thanks to a noise floor."),
        ("split", "test", TEST["C"], "", "split", "Split object", "An irregular nucleus yields two h-maxima (h = 1 px), so watershed cuts it in two."),
        ("merge", "test", TEST["C"], "D08_s7", "merge", "Merged nuclei",
         "Bright, compact touching nuclei share a single distance-map peak and are reported as one object."),
        ("contrast", "validation", VAL["A"], "F22_s6", "largest_pred", "Threshold hijacked by a bright clump",
         "One saturated clump dominates the histogram; Otsu places its threshold above every normal nucleus (2 detected of 152)."),
        ("crowded", "test", TEST["C"], "E07_s1", "merge", "Crowded specimen",
         "170 annotated nuclei; merges increase with crowding (r = 0.45 between merges and nucleus count across test images)."),
    ]
    per_c = pd.read_csv(TEST["C"] / "per_image.csv")
    split_frag = per_c.sort_values("n_split_gt", ascending=False).stem.iloc[0]
    for kind, split, run, frag, want, title, note in specs:
        frag = frag or short(split_frag)
        tgt = find_target(split, run, frag, want)
        algo = "A" if run in VAL.values() and run == VAL["A"] else "C"
        E.append(crop_entry(split, run, frag, tgt, title=title, note=note, kind=kind, algo=algo))
        print("failure", kind)
    jdump("failures.json", E)


def export_configs():
    import yaml as _y
    from cytoquant.segmentation import algorithm_a
    out = {}
    for a, mod in [("A", algorithm_a), ("B", algorithm_b), ("C", algorithm_c)]:
        cfg = _y.safe_load((ROOT / f"configs/frozen/{a}.yaml").read_text())
        out[a] = {"defaults": getattr(mod, "DEFAULT_CONFIG", {}), "frozen": cfg.get("params") or {},
                  "file": f"configs/frozen/{a}.yaml", "version": mod.VERSION}
    d = _y.safe_load((ROOT / "configs/frozen/D.yaml").read_text())
    info = json.loads((ROOT / "results/cellpose_raw/test/model_info.json").read_text())
    out["D"] = {"file": "configs/frozen/D.yaml", "version": d["version"], "model": info}
    jdump("configs.json", out)


def export_datasets_docs():
    a1 = json.loads((ROOT / "results/audit_bbbc039/audit.json").read_text())
    a2 = json.loads((ROOT / "results/audit_txlpbc/audit.json").read_text())
    ach = json.loads((ROOT / "reports/achievements.json").read_text(encoding="utf-8"))
    jdump("datasets.json", {"bbbc039": a1, "txlpbc": a2})
    jdump("achievements.json", ach)
    # opening composition: real contours from one specimen, normalised to 0..1
    st = stem_of("K01_s5", TEST_STEMS)
    gt = relabel(load_mask(P, st)).astype(np.int32)
    polys = []
    for i in range(1, int(gt.max()) + 1):
        c = contour(gt == i, tol=1.0)
        if c:
            polys.append(c)
    jdump("hero.json", {"stem": st, "w": int(gt.shape[1]), "h": int(gt.shape[0]), "polys": polys})


if __name__ == "__main__":
    IMG.mkdir(parents=True, exist_ok=True)
    DAT.mkdir(parents=True, exist_ok=True)
    sp = export_workbench()
    jdump("specimens.json", sp)
    export_atlas(sp)
    export_benchmarks()
    export_failures()
    export_datasets_docs()
    export_configs()
    # copy report figures used by the documentation page
    import shutil
    for f in ["fig1_test_metrics.png", "fig3_ablation.png", "fig4_robustness.png"]:
        shutil.copy(ROOT / "reports" / "figures" / f, IMG / f)
    export_robustness()
    print("done")
