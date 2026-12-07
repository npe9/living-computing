#!/usr/bin/env python3
"""Read the held PDFs that have no text layer with two OCR engines.

    python3 pim/tools/ocr/ocr_batch.py run [--jobs 4] [--only PATTERN] [--max-pdfs N]
    python3 pim/tools/ocr/ocr_batch.py status
    python3 pim/tools/ocr/ocr_batch.py agree [--only PATTERN]   # engine agreement
    python3 pim/tools/ocr/ocr_batch.py manifest     # rewrite pim/tools/ocr/MANIFEST.tsv
    python3 pim/tools/ocr/ocr_batch.py queue        # print the order, with page counts

Method and measurements: pim/tools/ocr/README.md.  Inputs are the PDFs
under the MAIN checkout's pim/docs/nonlocal (257 of them are disk-only and
exist only there); output goes to the gitignored pim/docs/nonlocal/ocr/
beside them, so it outlives any agent worktree:

    ocr/<pdf path without .pdf>/p0003.vis.tsv   macOS Vision
    ocr/<pdf path without .pdf>/p0003.tes.tsv   tesseract
    ocr/<pdf path without .pdf>/meta.json       per-page language, dpi, engines
    ocr/PROGRESS.txt  ocr/batch.log  ocr/textlayer.tsv

TSV rows: y x confidence text w h, normalised to the page, y from the top.

RESUMABLE: a page is done when both its TSVs exist (each is written to a
temporary name and renamed), so a killed run re-reads at most the pages
in flight.  A PDF is done when meta.json exists.

LANGUAGE PER PAGE (the order measured, the 5% threshold chosen; README.md): Vision reads every page first
with ja-JP,en-US.  If under 5% of the non-space characters it returns are
CJK the page is English and Vision is re-run with en-US,ja-JP (ja-first
costs English pages 2.0% CER against 0.9%).  The choice is written per
page in meta.json.  tesseract reads every page with jpn+eng --psm 3: on
the English truth page it scores 0.9% CER, as good as eng alone, so it
needs no choice and its reading stays independent of Vision's.

LOAD: at most --jobs (default 4, the brief's cap) PDFs at once; tesseract
runs with OMP_THREAD_LIMIT=1; a worker waits while the 1-minute load
average exceeds 32 (the machine is shared with test suites; the cap is
about 40, and the guard only stops adding work).

FAILURES: an engine that exits non-zero or times out writes no TSV (a
failed read is never recorded as an empty page); the PDF is logged
"FAILED" in batch.log, gets no meta.json, and is retried by the next run.
A page whose TSV is empty is one the engine read and found no text on.
"""
import argparse
import datetime
import glob
import hashlib
import json
import multiprocessing as mp
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ocr_lib as L   # noqa: E402

DPI = 300                      # chosen from the measurement (README.md)
VIS_JA, VIS_EN = "ja-JP,en-US", "en-US,ja-JP"
JPN_LANG, JPN_PSM = "jpn+eng", 3
ENG_LANG, ENG_PSM = "jpn+eng", 3   # measured: as good as eng on English
# Round 2 (README.md "Round 2"): set from ocr_measure2.py.
TES_BEST = False               # tessdata_best: no gain, 4x slower (README.md)
TES_COLUMNS = False            # column crops placed from Vision's boxes
TES_PREP = None                # ImageMagick ops before tesseract, or None
TES_PREP_TAG = ""
USE_NDL = True                 # NDLOCR-Lite as the third reader (.ndl.tsv)
NDL_VERSION = "ndlocr-lite@339d8e45"
CJK_ENGLISH_BELOW = 0.05
TEXT_LAYER_CHARS_PER_PAGE = 200
CHUNK = 8
LOAD_MAX = 32.0               # stop adding work early: the cap is ~40
TOOL_VERSION = "pim-ocr-2"


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- queue
def all_pdfs(root):
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d != "ocr")
        for f in sorted(fn):
            if f.lower().endswith(".pdf"):
                out.append(os.path.relpath(os.path.join(dp, f), root))
    return sorted(out)


def text_layer(root, rels):
    """{rel: (pages, chars)}; cached in ocr/textlayer.tsv."""
    cache = os.path.join(L.ocr_root(), "textlayer.tsv")
    got = {}
    if os.path.exists(cache):
        for ln in open(cache):
            p = ln.rstrip("\n").split("\t")
            if len(p) == 3:
                got[p[2]] = (int(p[0]), int(p[1]))
    todo = [r for r in rels if r not in got]
    if todo:
        with mp.Pool(4) as pool:
            for rel, v in pool.imap_unordered(_tl_one, [(root, r) for r in todo]):
                got[rel] = v
        with open(cache + ".tmp", "w") as f:
            for r in sorted(got):
                f.write("%d\t%d\t%s\n" % (got[r][0], got[r][1], r))
        os.replace(cache + ".tmp", cache)
    return got


def _tl_one(a):
    root, rel = a
    pdf = os.path.join(root, rel)
    n = L.n_pages(pdf)
    t = subprocess.run(["pdftotext", "-q", pdf, "-"], capture_output=True).stdout
    c = len(re.sub(rb"\s", b"", t).decode("utf-8", "replace"))
    return rel, (n, c)


def has_text_layer(pc):
    pages, chars = pc
    return chars > TEXT_LAYER_CHARS_PER_PAGE * max(pages, 1)


def queue(root):
    """[(rel, pages-or-None, forced)] in priority order, text-layer PDFs dropped."""
    rels = all_pdfs(root)
    tl = text_layer(root, rels)
    order, seen = [], set()

    def add(rel, pages=None, forced=False):
        if rel in seen:
            return
        if not forced and has_text_layer(tl[rel]):
            return
        seen.add(rel)
        order.append((rel, pages, forced))

    for ln in open(os.path.join(HERE, "priority.txt")):
        ln = ln.split("#", 1)[0]
        for tok in ln.split():
            m = re.match(r"^(T[RM])-(\d+)$", tok)
            if m:
                pat = re.compile(r"^%s-?0*%s(\D.*)?\.pdf$" % (m.group(1), m.group(2)), re.I)
                for r in rels:
                    if pat.match(os.path.basename(r)):
                        add(r)
            elif ":" in tok and tok.split(":")[0] in tl:
                rel, rng = tok.split(":")
                a, b = (int(x) for x in rng.split("-"))
                add(rel, list(range(a, b + 1)), forced=True)
            elif tok in tl:
                add(tok)
            else:
                for r in rels:
                    if r.startswith(tok.rstrip("/") + "/"):
                        add(r)
    for r in rels:
        add(r)
    return order, tl


# ---------------------------------------------------------------- worker
def out_dir(rel):
    return os.path.join(L.ocr_root(), rel[:-4])


def tes_tag():
    """Names the tesseract configuration a .tes.tsv was made with."""
    return "%s-%s-psm%d%s%s" % ("best" if TES_BEST else "fast", JPN_LANG, JPN_PSM,
                                "-col" if TES_COLUMNS else "", "-" + TES_PREP_TAG if TES_PREP else "")


def ndl_tag():
    return NDL_VERSION if USE_NDL else None


def load_meta(d):
    """meta.json, upgraded from the pim-ocr-1 form (lang dict, fast models)."""
    mp_ = os.path.join(d, "meta.json")
    if not os.path.exists(mp_):
        return None
    m = json.load(open(mp_))
    if "pages" not in m:
        m["pages"] = {k: {"lang": v, "tes": "fast-jpn+eng-psm3", "ndl": None}
                      for k, v in m.get("lang", {}).items()}
    return m


def page_state(d, m, p):
    """Which engines page p still needs: subset of {'vis','tes','ndl'}."""
    need = set()
    f = lambda e: os.path.join(d, "p%04d.%s.tsv" % (p, e))   # noqa: E731
    info = (m or {}).get("pages", {}).get(str(p), {})
    if not os.path.exists(f("vis")) or "lang" not in info:
        need.add("vis")
    if not os.path.exists(f("tes")) or info.get("tes") != tes_tag():
        need.add("tes")
    if USE_NDL and (not os.path.exists(f("ndl")) or info.get("ndl") != ndl_tag()):
        need.add("ndl")
    return need


def page_done(d, p):
    """All current engines' readings are on disk for page p."""
    return not page_state(d, load_meta(d), p)


def pdf_complete(rel, pages_hint, n_pages_):
    d = out_dir(rel)
    m = load_meta(d)
    if not m:
        return False
    pages = pages_hint or range(1, n_pages_ + 1)
    return all(not page_state(d, m, p) for p in pages)


def wait_load():
    while os.getloadavg()[0] > LOAD_MAX:
        time.sleep(30)


def read_pdf(args):
    """One PDF; any error is returned, not raised, so one bad file cannot end
    the run.  The pages finished so far are recorded in meta.json after each
    chunk, so a failed or killed PDF resumes where it stopped."""
    try:
        return _read_pdf(args)
    except Exception as e:      # noqa: BLE001
        return args[1], -1, "FAILED %s: %s" % (type(e).__name__, str(e)[:300])


def write_meta(d, m):
    p = os.path.join(d, "meta.json")
    with open(p + ".tmp", "w") as f:
        json.dump(m, f, indent=0)
    os.replace(p + ".tmp", p)


def _read_pdf(args):
    root, rel, pages, forced, vbin = args
    pdf = os.path.join(root, rel)
    d = out_dir(rel)
    os.makedirs(d, exist_ok=True)
    n = L.n_pages(pdf)
    pages = pages or list(range(1, n + 1))
    m = load_meta(d) or {"pages": {}}
    m.update({"pdf": rel, "pages_in_pdf": n, "forced_over_text_layer": forced, "dpi": DPI,
              "vision": {"ja": VIS_JA, "en": VIS_EN, "languageCorrection": False},
              "tesseract": {"tag": tes_tag(), "version": tess_version(),
                            "tessdata": "tessdata_best (README.md)" if TES_BEST else "installed"},
              "ndlocr": ndl_tag(), "tool": TOOL_VERSION})
    m.pop("lang", None); m.pop("pages_read", None); m.pop("finished", None)
    todo = [(p, page_state(d, m, p)) for p in pages]
    todo = [(p, need) for p, need in todo if need]
    best = L.tessdata_best() if TES_BEST else None
    if TES_BEST and not best:
        raise RuntimeError("tessdata_best missing (README.md)")
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="pimocr") as td:
        for i in range(0, len(todo), CHUNK):
            wait_load()
            ch = dict(todo[i:i + CHUNK])
            pngs = {}
            for p in ch:                      # render each page alone: chunks can be sparse
                got = L.render(pdf, p, p, DPI, os.path.join(td, "p%d" % p))
                if got:
                    pngs[p] = next(iter(got.values()))
            if not pngs:
                continue
            vis = {}
            vneed = [p for p in sorted(pngs) if "vis" in ch[p]]
            if vneed:
                r = L.vision([pngs[p] for p in vneed], VIS_JA, vbin)
                en = [p for p in vneed if L.cjk_fraction(r[pngs[p]]) < CJK_ENGLISH_BELOW]
                if en:
                    r.update(L.vision([pngs[p] for p in en], VIS_EN, vbin))
                for p in vneed:
                    vis[p] = r[pngs[p]]
                    L.write_tsv(os.path.join(d, "p%04d.vis.tsv" % p), vis[p])
                    m["pages"].setdefault(str(p), {})["lang"] = "en" if p in en else "ja"
            nd = {}
            nneed = [p for p in sorted(pngs) if "ndl" in ch[p]]
            if nneed:
                r = L.ndl([pngs[p] for p in nneed], td)
                for p in nneed:
                    L.write_tsv(os.path.join(d, "p%04d.ndl.tsv" % p), r[pngs[p]])
                    m["pages"].setdefault(str(p), {})["ndl"] = ndl_tag()
            for p in sorted(pngs):
                if "tes" in ch[p]:
                    src = pngs[p]
                    if TES_PREP:
                        src = L.magick(pngs[p], os.path.join(td, "prep%d.png" % p), TES_PREP)
                    split = None
                    if TES_COLUMNS:
                        vr = vis.get(p) or L.read_tsv(os.path.join(d, "p%04d.vis.tsv" % p))
                        split = L.columns(vr)
                    if split is not None:
                        tes = L.tesseract_columns(src, split, td, lang=JPN_LANG, tessdata=best)
                    else:
                        tes = L.tesseract(src, JPN_LANG, JPN_PSM, tessdata=best)
                    L.write_tsv(os.path.join(d, "p%04d.tes.tsv" % p), tes)
                    m["pages"].setdefault(str(p), {})["tes"] = tes_tag()
                    if src != pngs[p]:
                        os.remove(src)
                os.remove(pngs[p])
            write_meta(d, m)
    m["complete"] = all(not page_state(d, m, p) for p in pages)
    m["finished"] = now()
    write_meta(d, m)
    return rel, len(todo), time.time() - t0


_TV = None


def tess_version():
    global _TV
    if _TV is None:
        _TV = subprocess.run(["tesseract", "--version"], capture_output=True,
                             text=True).stdout.split("\n")[0]
    return _TV


# ---------------------------------------------------------------- progress
def pages_on_disk(d):
    """Pages with both TSVs present: the truth about what was read, also for
    a PDF resumed after a killed run (whose meta.json lacks the earlier
    run's pages)."""
    got = []
    for f in os.listdir(d) if os.path.isdir(d) else []:
        m = re.match(r"p(\d{4})\.tes\.tsv$", f)
        if m and os.path.exists(os.path.join(d, "p%s.vis.tsv" % m.group(1))):
            got.append(int(m.group(1)))
    return sorted(got)


def count_done(order):
    """PDFs and pages read with the CURRENT configuration (all engines)."""
    pdfs = pages = 0
    for rel, pg, _ in order:
        d = out_dir(rel)
        m = load_meta(d)
        if not m:
            continue
        ps = pg or range(1, m.get("pages_in_pdf", 0) + 1)
        ok = sum(1 for p in ps if not page_state(d, m, p))
        pages += ok
        pdfs += ok == len(ps) and len(ps) > 0
    return pdfs, pages


def total_pages(order, tl):
    return sum(len(pg) if pg else tl[rel][0] for rel, pg, _ in order)


def write_progress(order, tl, start, start_pages, cur=""):
    pdfs, pages = count_done(order)
    tot = total_pages(order, tl)
    el = time.time() - start
    rate = (pages - start_pages) / el * 3600 if el > 60 else 0
    eta = (tot - pages) / rate if rate else float("nan")
    txt = ("updated   %s\npid       %d\nPDFs      %d / %d done\npages     %d / %d done\n"
           "rate      %.0f pages/hour (this run, %d pages in %.1f h)\neta       %.1f hours\n"
           "load      %.1f\nlast      %s\n") % (
        now(), os.getpid(), pdfs, len(order), pages, tot, rate, pages - start_pages,
        el / 3600, eta, os.getloadavg()[0], cur)
    p = os.path.join(L.ocr_root(), "PROGRESS.txt")
    with open(p + ".tmp", "w") as f:
        f.write(txt)
    os.replace(p + ".tmp", p)
    return txt


def run(a):
    root = L.nonlocal_dir()
    vbin = L.vision_binary()
    order, tl = queue(root)
    if a.only:
        order = [o for o in order if re.search(a.only, o[0])]
    todo = [o for o in order if not pdf_complete(o[0], o[1], tl[o[0]][0])]
    if a.max_pdfs:
        todo = todo[:a.max_pdfs]
    log = open(os.path.join(L.ocr_root(), "batch.log"), "a")
    log.write("%s start pid %d, %d PDFs queued, jobs %d\n" % (now(), os.getpid(), len(todo), a.jobs))
    log.flush()
    start = time.time()
    _, start_pages = count_done(order)
    write_progress(order, tl, start, start_pages, "starting")
    with mp.Pool(a.jobs) as pool:
        for rel, n, dt in pool.imap_unordered(
                read_pdf, [(root, r, pg, f, vbin) for r, pg, f in todo]):
            if n < 0:
                log.write("%s %s %s\n" % (now(), rel, dt))
            else:
                log.write("%s %s %d pages %.0fs\n" % (now(), rel, n, dt))
            log.flush()
            write_progress(order, tl, start, start_pages, rel)
    log.write("%s finished\n" % now())
    print(write_progress(order, tl, start, start_pages, "finished"))


# ---------------------------------------------------------------- manifest
def sha_files(paths):
    h = hashlib.sha256()
    for p in paths:
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()


def manifest(a):
    root = L.nonlocal_dir()
    order, tl = queue(root)
    rows = []
    for rel, pg, forced in sorted(order):
        d = out_dir(rel)
        mp_ = os.path.join(d, "meta.json")
        if not os.path.exists(mp_):
            continue
        m = load_meta(d)
        pr = pages_on_disk(d)
        vis = [os.path.join(d, "p%04d.vis.tsv" % p) for p in pr]
        tes = [os.path.join(d, "p%04d.tes.tsv" % p) for p in pr]
        ndl = [os.path.join(d, "p%04d.ndl.tsv" % p) for p in pr]
        has_ndl = bool(pr) and all(os.path.exists(f) for f in ndl)
        lang = {k: v.get("lang") for k, v in m["pages"].items()}
        tags = sorted({m["pages"].get(str(p), {}).get("tes") or "?" for p in pr})
        nen = sum(1 for p in pr if lang.get(str(p)) == "en")
        nja = sum(1 for p in pr if lang.get(str(p)) == "ja")
        rows.append("\t".join([rel, str(m["pages_in_pdf"]), str(len(pr)),
                               "%d/%d" % (nja, nen) + ("" if nja + nen == len(pr) else "/%d?" % (len(pr) - nja - nen)),
                               str(m["dpi"]),
                               "vision+tesseract" + ("+ndlocr" if has_ndl else ""),
                               ",".join(tags), "forced" if forced else "",
                               sha_files(vis), sha_files(tes),
                               sha_files(ndl) if has_ndl else "-"]))
    out = os.path.join(HERE, "MANIFEST.tsv")
    with open(out, "w") as f:
        f.write("# Generated by `python3 pim/tools/ocr/ocr_batch.py manifest`; do not edit.\n"
                "# OCR text is disk-only (pim/docs/nonlocal/ocr/, gitignored); this lists what\n"
                "# was read.  sha256 = of the page TSVs concatenated in page order.\n"
                "# ja/en_pages: Vision's language choice per page; a third '/N?' counts pages read\n"
                "# by a run killed before it wrote meta.json (language not recorded).\n"
                "# tesseract: configuration tag(s) of its pages (fast = tessdata_fast,\n"
                "# best = tessdata_best; README.md).\n"
                "# pdf\tpages_in_pdf\tpages_read\tja/en_pages\tdpi\tengines\ttesseract\tforced"
                "\tsha256_vis\tsha256_tes\tsha256_ndl\n")
        f.write("\n".join(rows) + ("\n" if rows else ""))
    print("%s: %d PDFs" % (os.path.relpath(out), len(rows)))


def agree(a):
    """Character agreement between the engines over finished PDFs: lines
    paired by box (ocr_lib.pair), 1 - edit distance / Vision's characters,
    lines under 4 characters skipped; split by the page's language."""
    root = L.nonlocal_dir()
    order, tl = queue(root)
    tot = {"ja": [0, 0, 0, 0, 0], "en": [0, 0, 0, 0, 0]}   # pages, chars, dist, identical, unpaired
    for rel, pg, _ in order:
        if a.only and not re.search(a.only, rel):
            continue
        d = out_dir(rel)
        mp_ = os.path.join(d, "meta.json")
        if not os.path.exists(mp_):
            continue
        m = load_meta(d)
        for p in pages_on_disk(d):
            lang = m["pages"].get(str(p), {}).get("lang")
            if lang is None:    # read by a killed run: language not recorded
                continue
            v = L.read_tsv(os.path.join(d, "p%04d.vis.tsv" % int(p)))
            t = L.read_tsv(os.path.join(d, "p%04d.tes.tsv" % int(p)))
            T = tot[lang]
            T[0] += 1
            prs = L.pair(v, t)
            paired = {id(x[0]) for x in prs}
            for ra, rb in prs:
                x, y = L.norm(ra[3]), L.norm(rb[3])
                if len(x) < 4:
                    continue
                T[1] += len(x); T[2] += min(L.edit(x, y), len(x)); T[3] += len(x) * (x == y)
            T[4] += sum(len(L.norm(r[3])) for r in v if id(r) not in paired)
    for lang, T in tot.items():
        if T[1]:
            print("%s pages %5d  paired chars %8d  agree %5.1f%%  in identical lines %5.1f%%  "
                  "Vision chars with no tesseract line %d" % (
                      lang, T[0], T[1], 100 * (1 - T[2] / T[1]), 100 * T[3] / T[1], T[4]))


def status(a):
    p = os.path.join(L.ocr_root(), "PROGRESS.txt")
    print(open(p).read() if os.path.exists(p) else "no PROGRESS.txt yet")


def show_queue(a):
    order, tl = queue(L.nonlocal_dir())
    skipped = sum(1 for r, v in tl.items() if has_text_layer(v))
    print("queued %d PDFs, %d pages; %d PDFs skipped (text layer)" % (
        len(order), total_pages(order, tl), skipped))
    for rel, pg, f in order[:a.head]:
        print("%5d %s%s" % (len(pg) if pg else tl[rel][0], rel, " (forced)" if f else ""))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run")
    r.add_argument("--jobs", type=int, default=4)
    r.add_argument("--only")
    r.add_argument("--max-pdfs", type=int)
    sp.add_parser("status")
    g = sp.add_parser("agree")
    g.add_argument("--only")
    sp.add_parser("manifest")
    q = sp.add_parser("queue")
    q.add_argument("--head", type=int, default=40)
    a = ap.parse_args()
    if a.cmd == "run" and a.jobs > 4:
        sys.exit("at most 4 jobs (shared machine)")
    {"run": run, "status": status, "agree": agree, "manifest": manifest, "queue": show_queue}[a.cmd](a)


if __name__ == "__main__":
    main()
