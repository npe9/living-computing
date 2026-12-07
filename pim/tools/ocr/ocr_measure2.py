#!/usr/bin/env python3
"""Round 2 of the OCR measurement (owner, 2026-12-07: "Do recommended").

    python3 pim/tools/ocr/ocr_measure2.py [--json OUT]

Same truth and scoring as ocr_measure.py (EN: TM-862 PDF p.3 hand-keyed;
JA: TM-1044 PDF pp.20-29 against the held s2.tex), all at 300 dpi.
Readers:
  vis            Vision (ja-first on JA, en-first on EN), as adopted
  tes_fast       tesseract jpn+eng psm 3, the installed tessdata_fast models
  tes_best       the same with tessdata_best (--tessdata-dir)
  tes_best_sauv  + -c thresholding_method=2 (Sauvola binarisation)
  tes_best_desk  + ImageMagick -deskew 40% before tesseract
  tes_best_clean + -deskew 40% -despeckle -lat 25x25-8% (deskew, denoise,
                 local adaptive threshold)
  tes_best_col   tesseract_best on each column crop (columns found from
                 Vision's line boxes), psm 4; a one-column page reads as
                 tes_best
  ndl            NDLOCR-Lite (National Diet Library), CPU
  vote           per-character 2-of-3 (ocr_vote.py): pivot ndl, others vis
                 and tes_best; a disputed character keeps the pivot's

Seconds per page are wall time on a shared machine (load 20-35),
indicative only.  Two-column pages have no truth; on them the
column-crop question is asked as engine agreement (tes_best vs
tes_best_col, each against Vision and against NDLOCR).
"""
import argparse
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ocr_lib as L          # noqa: E402
import ocr_measure as M      # noqa: E402
import ocr_vote as V         # noqa: E402

TWO_COL = [("lit/trtm/tm0858.pdf", [1, 2]), ("tm/TM-1159.pdf", [2, 3, 4]),
           ("lit/trtm/tm1109.pdf", [2, 3, 4, 5, 6, 7])]


def tes_variants(png, langs, best, td, vis_rows, quick=False):
    out, t = {}, {}

    def run(name, f):
        t0 = time.time()
        out[name] = f()
        t[name] = time.time() - t0
    run("tes_fast", lambda: L.tesseract(png, "jpn+eng", 3))

    def fast_desk():
        p2 = L.magick(png, os.path.join(td, "fdesk.png"), ["-deskew", "40%"])
        r = L.tesseract(p2, "jpn+eng", 3)
        os.remove(p2)
        return r
    run("tes_fast_desk", fast_desk)
    if quick:
        return out, t, None
    run("tes_best", lambda: L.tesseract(png, "jpn+eng", 3, tessdata=best))
    run("tes_best_sauv", lambda: L.tesseract(png, "jpn+eng", 3, tessdata=best,
                                              config=["thresholding_method=2"]))
    for name, ops in (("tes_best_desk", ["-deskew", "40%"]),
                      ("tes_best_clean", ["-deskew", "40%", "-despeckle", "-lat", "25x25-8%"])):
        def f(ops=ops, name=name):
            p2 = L.magick(png, os.path.join(td, name + ".png"), ops)
            r = L.tesseract(p2, "jpn+eng", 3, tessdata=best)
            os.remove(p2)
            return r
        run(name, f)
    split = L.columns(vis_rows)

    def col():
        if split is None:
            return out["tes_best"]
        return L.tesseract_columns(png, split, td, lang="jpn+eng", tessdata=best)
    run("tes_best_col", col)
    return out, t, split


def char_agree(a, b, drop=None):
    tot = ed = 0
    for ra, rb in L.pair(a, b):
        x, y = L.norm(ra[3], drop), L.norm(rb[3], drop)
        if len(x) < 4:
            continue
        tot += len(x); ed += min(L.edit(x, y), len(x))
    return (1 - ed / tot) if tot else None, tot


def measure(quick=False):
    best = L.tessdata_best()
    if not best or not L.ndl_paths():
        sys.exit("needs ocr/tessdata_best and ocr/ndlocr (README.md)")
    res = []
    times = {}
    with tempfile.TemporaryDirectory() as td:
        for set_name, S in M.SETS.items():
            pdf = os.path.join(L.nonlocal_dir(), S["pdf"])
            drop = S.get("drop")
            truth = L.Truth(S["truth"](), drop)
            pngs = L.render(pdf, min(S["pages"]), max(S["pages"]), 300, os.path.join(td, "r"))
            pngs = {p: pngs[p] for p in S["pages"]}
            langs = "en-US,ja-JP" if set_name == "EN" else "ja-JP,en-US"
            t0 = time.time()
            vis = L.vision(list(pngs.values()), langs)
            times.setdefault("vis", []).append((time.time() - t0) / len(pngs))
            t0 = time.time()
            nd = L.ndl(list(pngs.values()), td)
            times.setdefault("ndl", []).append((time.time() - t0) / len(pngs))
            rd = {"vis": {}, "ndl": {}}
            for p, png in pngs.items():
                rd["vis"][p] = M.body(vis[png]); rd["ndl"][p] = M.body(nd[png])
                tv, tt, _ = tes_variants(png, langs, best, td, vis[png], quick)
                for k, v in tv.items():
                    rd.setdefault(k, {})[p] = M.body(v)
                    times.setdefault(k, []).append(tt[k])
            # vote
            votes = {}
            vote_sets = [("vote_ndl", "ndl", "vis", "tes_fast"),
                         ("vote_vis", "vis", "ndl", "tes_fast"),
                         ("vote_ndl_desk", "ndl", "vis", "tes_fast_desk"),
                         ("vote_vis_desk", "vis", "ndl", "tes_fast_desk")]
            if not quick:
                vote_sets.insert(0, ("vote", "ndl", "vis", "tes_best"))
            for vname, piv, o1, o2 in vote_sets:
                rd[vname] = {}
                dec = tot = 0
                for p in S["pages"]:
                    rows = []
                    for r, v in V.vote_page(rd[piv][p], rd[o1][p], rd[o2][p], drop):
                        s = "".join(c for c, ok, _ in v)
                        rows.append(r[:3] + (s,) + r[4:])
                        dec += sum(1 for x in v if x[1]); tot += len(v)
                    rd[vname][p] = rows
                votes[vname] = dec / tot if tot else None
            for name, pages in rd.items():
                e = n = 0
                for p in S["pages"]:
                    de, dn = L.score_lines([r[3] for r in pages[p]], truth)
                    e += de; n += dn
                row = {"set": set_name, "reader": name, "chars": n, "cer": e / n if n else None}
                if name in votes:
                    row["decided"] = votes[name]
                res.append(row)
            print("done", set_name, file=sys.stderr, flush=True)
        # two-column pages: agreement only
        ag = {}
        for rel, pages in ([] if quick else TWO_COL):
            pdf = os.path.join(L.nonlocal_dir(), rel)
            for p in pages:
                png = next(iter(L.render(pdf, p, p, 300, os.path.join(td, "c%d" % p)).values()))
                v0 = L.vision([png], "ja-JP,en-US")[png]
                langs = "en-US,ja-JP" if L.cjk_fraction(v0) < 0.05 else "ja-JP,en-US"
                vis = L.vision([png], langs)[png] if langs[0] == "e" else v0
                nd = L.ndl([png], td)[png]
                split = L.columns(vis)
                full = L.tesseract(png, "jpn+eng", 3, tessdata=best)
                col = L.tesseract_columns(png, split, td, lang="jpn+eng", tessdata=best) if split else full
                for name, rows in (("tes_best", full), ("tes_best_col", col)):
                    for ref_name, ref in (("vis", vis), ("ndl", nd)):
                        a, n = char_agree(ref, rows)
                        k = (name, ref_name)
                        ag.setdefault(k, [0, 0])
                        ag[k][0] += (a or 0) * n; ag[k][1] += n
                a, n = char_agree(nd, vis)
                ag.setdefault(("vis", "ndl"), [0, 0]); ag[("vis", "ndl")][0] += (a or 0) * n
                ag[("vis", "ndl")][1] += n
                ag.setdefault(("split", "pages"), [0, 0]); ag[("split", "pages")][0] += split is not None
                ag[("split", "pages")][1] += 1
                os.remove(png)
        for (a, b), (s, n) in ag.items():
            if a == "split":
                res.append({"set": "2COL", "reader": "columns found", "pages": n, "split": s})
            else:
                res.append({"set": "2COL", "reader": "%s vs %s" % (a, b), "chars": n,
                            "agree": s / n if n else None})
    for k, v in times.items():
        res.append({"set": "TIME", "reader": k, "sec_per_page": sum(v) / len(v)})
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--quick", action="store_true",
                    help="only vis, ndl, tes_fast, tes_fast_desk and the votes on them")
    a = ap.parse_args()
    rows = measure(a.quick)
    for r in rows:
        if r["set"] in ("EN", "JA"):
            print("%-3s %-15s chars %6d  CER %6.2f%%  acc %6.2f%%%s" % (
                r["set"], r["reader"], r["chars"], 100 * r["cer"], 100 * (1 - r["cer"]),
                "  decided %.1f%%" % (100 * r["decided"]) if "decided" in r else ""))
        elif r["set"] == "2COL":
            if "agree" in r:
                print("2COL %-22s chars %6d  agree %5.1f%%" % (r["reader"], r["chars"], 100 * (r["agree"] or 0)))
            else:
                print("2COL columns found on %d of %d pages" % (r["split"], r["pages"]))
        else:
            print("TIME %-15s %.2f s/page" % (r["reader"], r["sec_per_page"]))
    if a.json:
        with open(a.json, "w") as f:
            json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
