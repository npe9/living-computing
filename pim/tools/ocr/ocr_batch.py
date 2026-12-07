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
CJK_ENGLISH_BELOW = 0.05
TEXT_LAYER_CHARS_PER_PAGE = 200
CHUNK = 8
LOAD_MAX = 32.0               # stop adding work early: the cap is ~40
TOOL_VERSION = "pim-ocr-1"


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


def page_done(d, p):
    return (os.path.exists(os.path.join(d, "p%04d.vis.tsv" % p)) and
            os.path.exists(os.path.join(d, "p%04d.tes.tsv" % p)))


def wait_load():
    while os.getloadavg()[0] > LOAD_MAX:
        time.sleep(30)


def read_pdf(args):
    """One PDF; any error is returned, not raised, so one bad file cannot end
    the run.  A failed PDF gets no meta.json and is retried by the next run
    (its finished pages are kept)."""
    try:
        return _read_pdf(args)
    except Exception as e:      # noqa: BLE001
        return args[1], -1, "FAILED %s: %s" % (type(e).__name__, str(e)[:300])


def _read_pdf(args):
    root, rel, pages, forced, vbin = args
    pdf = os.path.join(root, rel)
    d = out_dir(rel)
    os.makedirs(d, exist_ok=True)
    n = L.n_pages(pdf)
    pages = pages or list(range(1, n + 1))
    meta_p = os.path.join(d, "meta.json")
    langs = {}
    if os.path.exists(meta_p):
        langs = json.load(open(meta_p)).get("lang", {})
    todo = [p for p in pages if not page_done(d, p)]
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="pimocr") as td:
        for i in range(0, len(todo), CHUNK):
            wait_load()
            ch = todo[i:i + CHUNK]
            pngs = {}
            for p in ch:                      # render each page alone: chunks can be sparse
                got = L.render(pdf, p, p, DPI, os.path.join(td, "p%d" % p))
                if got:
                    pngs[p] = next(iter(got.values()))
            if not pngs:
                continue
            vis = L.vision([pngs[p] for p in sorted(pngs)], VIS_JA, vbin)
            en = [p for p in sorted(pngs)
                  if L.cjk_fraction(vis[pngs[p]]) < CJK_ENGLISH_BELOW]
            if en:
                vis.update(L.vision([pngs[p] for p in en], VIS_EN, vbin))
            for p in sorted(pngs):
                is_en = p in en
                tes = L.tesseract(pngs[p], ENG_LANG if is_en else JPN_LANG,
                                  ENG_PSM if is_en else JPN_PSM)
                L.write_tsv(os.path.join(d, "p%04d.tes.tsv" % p), tes)
                L.write_tsv(os.path.join(d, "p%04d.vis.tsv" % p), vis[pngs[p]])
                langs[str(p)] = "en" if is_en else "ja"
                os.remove(pngs[p])
    meta = {"pdf": rel, "pages_in_pdf": n, "pages_read": sorted(int(k) for k in langs),
            "forced_over_text_layer": forced, "dpi": DPI,
            "vision": {"ja": VIS_JA, "en": VIS_EN, "languageCorrection": False},
            "tesseract": {"ja": [JPN_LANG, JPN_PSM], "en": [ENG_LANG, ENG_PSM],
                          "version": tess_version()},
            "lang": langs, "tool": TOOL_VERSION, "finished": now()}
    with open(meta_p + ".tmp", "w") as f:
        json.dump(meta, f, indent=0)
    os.replace(meta_p + ".tmp", meta_p)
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
        if m and page_done(d, int(m.group(1))):
            got.append(int(m.group(1)))
    return sorted(got)


def count_done(order):
    pdfs = pages = 0
    for rel, pg, _ in order:
        d = out_dir(rel)
        if os.path.exists(os.path.join(d, "meta.json")):
            pdfs += 1
        if os.path.isdir(d):
            pages += len(glob.glob(os.path.join(d, "p*.tes.tsv")))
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
    todo = [o for o in order if not os.path.exists(os.path.join(out_dir(o[0]), "meta.json"))]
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
        m = json.load(open(mp_))
        pr = pages_on_disk(d)
        vis = [os.path.join(d, "p%04d.vis.tsv" % p) for p in pr]
        tes = [os.path.join(d, "p%04d.tes.tsv" % p) for p in pr]
        nen = sum(1 for p in pr if m["lang"].get(str(p)) == "en")
        nja = sum(1 for p in pr if m["lang"].get(str(p)) == "ja")
        rows.append("\t".join([rel, str(m["pages_in_pdf"]), str(len(pr)),
                               "%d/%d" % (nja, nen) + ("" if nja + nen == len(pr) else "/%d?" % (len(pr) - nja - nen)),
                               str(m["dpi"]),
                               "vision+tesseract", "forced" if forced else "",
                               sha_files(vis), sha_files(tes)]))
    out = os.path.join(HERE, "MANIFEST.tsv")
    with open(out, "w") as f:
        f.write("# Generated by `python3 pim/tools/ocr/ocr_batch.py manifest`; do not edit.\n"
                "# OCR text is disk-only (pim/docs/nonlocal/ocr/, gitignored); this lists what\n"
                "# was read.  sha256 = of the page TSVs concatenated in page order.\n"
                "# ja/en_pages: Vision's language choice per page; a third '/N?' counts pages read\n"
                "# by a run killed before it wrote meta.json (language not recorded).\n"
                "# pdf\tpages_in_pdf\tpages_read\tja/en_pages\tdpi\tengines\tforced\tsha256_vis\tsha256_tes\n")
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
        m = json.load(open(mp_))
        for p in pages_on_disk(d):
            lang = m["lang"].get(str(p))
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
