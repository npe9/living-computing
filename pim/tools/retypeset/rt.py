#!/usr/bin/env python3
"""Retypeset pipeline driver (pim/tools/retypeset/README.md).

    python3 pim/tools/retypeset/rt.py era [--archive latex209.tar.gz]  # fetch + build era formats
    python3 pim/tools/retypeset/rt.py build DOC      # typeset one document
    python3 pim/tools/retypeset/rt.py check DOC      # rtcheck.py with DOC's settings
    python3 pim/tools/retypeset/rt.py manifest       # regenerate MANIFEST.tsv
    python3 pim/tools/retypeset/rt.py ocrdraft DOC   # page-by-page OCR draft text

DOC is a directory name under the disk-only output tree
pim/docs/nonlocal/retypeset/ (for example tm0862).  Each holds doc.json:

    {"id": "TM-0862", "title": "...", "scan": "lit/trtm/tm0862.pdf",
     "tool": "latex209", "main": "tm0862.tex",
     "parts": [["cover.tex", "plaintex"], ["tm0862.tex", "latex209"]],
     "mag": 0.96, "xoff": "0in", "yoff": "0in", "paper": "a4",
     "notes": "notes.tex", "status": "...", "lang": "en"}

"parts" are typeset in order and concatenated into DOC/<doc>.pdf.  Tools:
  latex209  real LaTeX 2.09 <25 March 1992> lplain.fmt (tex -ini on CTAN's
            obsolete/macros/latex209/distribs/latex209.tar.gz), Knuth's tex.
  plaintex  Knuth's plain TeX (tex), for ICOT cover sheets and non-LaTeX
            originals matched with period means.
  ptex      ASCII pTeX (ptex) with plain/jplain macros, for Japanese
            originals that were not LaTeX.
  jlatex209 the LaTeX 2.09 <25 March 1992> macros dumped by ASCII pTeX
            (ptex -ini lplain.tex = jlplain.fmt): LaTeX 2.09 with Japanese
            typesetting, the core of jLaTeX 2.09 without ASCII's j-styles
            (not held).  For Japanese pages that need the picture environment.
  platex209 ASCII pLaTeX2e in 2.09 compatibility mode (\\documentstyle):
            FALLBACK for jLaTeX 2.09 originals (no jLaTeX 2.09 format held).
"mag" is the photocopy reduction of the scan, measured by rtcheck (the
affine scale); it is applied by dvipdfmx -m so the TeX source stays at the
author's design size.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "ocr"))
import ocr_lib  # noqa: E402

LATEX209_URL = ("https://ftp.math.utah.edu/pub/ctan/tex-archive/obsolete/macros/"
                "latex209/distribs/latex209.tar.gz")
LATEX209_SHA = "3140448f76bda75681a5315b4609cf1a49ab4021a8f195ce0123c4313b4fc5c6"


def out_root():
    """Disk-only output tree.  Lives in the checkout that runs the tool
    (an agent worktree copies it to the main checkout when it hands back);
    a '.gitignore' holding '*' keeps it out of git."""
    d = os.environ.get("PIM_RT_OUT") or os.path.normpath(
        os.path.join(HERE, "..", "..", "docs", "nonlocal", "retypeset"))
    os.makedirs(d, exist_ok=True)
    gi = os.path.join(d, ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w") as f:
            f.write("*\n")
    return d


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def era(archive=None):
    """archive: a local latex209.tar.gz (or $PIM_RT_LATEX209), used instead
    of the download; its SHA-256 is checked the same way."""
    archive = archive or os.environ.get("PIM_RT_LATEX209")
    root = os.path.join(out_root(), "era")
    dl = os.path.join(root, "dl-latex209")
    tgz = os.path.join(dl, "latex209.tar.gz")
    os.makedirs(dl, exist_ok=True)
    if archive:
        if sha256(archive) != LATEX209_SHA:
            sys.exit("%s: checksum mismatch" % archive)
        shutil.copy(archive, tgz)
    if not os.path.exists(tgz):
        subprocess.run(["curl", "-sS", "-m", "300", "-o", tgz, LATEX209_URL], check=True)
    if sha256(tgz) != LATEX209_SHA:
        sys.exit("latex209.tar.gz checksum mismatch")
    src = os.path.join(root, "latex209")
    if not os.path.isdir(os.path.join(src, "latex")):
        os.makedirs(src, exist_ok=True)
        subprocess.run(["tar", "xzf", tgz, "-C", src], check=True)
    fmt = os.path.join(src, "fmt")
    if not os.path.exists(os.path.join(fmt, "lplain.fmt")):
        os.makedirs(fmt, exist_ok=True)
        for sub in ("general", "sty"):
            d = os.path.join(src, "latex", sub)
            for fn in os.listdir(d):
                if fn.endswith((".tex", ".sty")):
                    shutil.copy(os.path.join(d, fn), fmt)
        hy = subprocess.run(["kpsewhich", "hyphen.tex"], capture_output=True,
                            text=True).stdout.strip()
        shutil.copy(hy, fmt)
        subprocess.run(["tex", "-ini", "-no-shell-escape", "-interaction=nonstopmode",
                        "lplain.tex", "\\dump"], cwd=fmt, env=dict(os.environ, TEXINPUTS=".:"),
                       stdout=subprocess.DEVNULL, check=True)
    if not os.path.exists(os.path.join(fmt, "jlplain.fmt")):
        # the same LaTeX 2.09 macros dumped by ASCII pTeX: LaTeX 2.09 with
        # Japanese typesetting, the core of ASCII's jLaTeX 2.09 (without its
        # j-styles, which are not held)
        subprocess.run(["ptex", "-ini", "-jobname=jlplain", "-no-shell-escape",
                        "-interaction=nonstopmode", "lplain.tex", "\\dump"], cwd=fmt,
                       env=dict(os.environ, TEXINPUTS=".:"), stdout=subprocess.DEVNULL, check=True)
    print("era: latex209 format", os.path.join(fmt, "lplain.fmt"))
    return fmt


def load(doc):
    d = os.path.join(out_root(), doc)
    with open(os.path.join(d, "doc.json")) as f:
        return d, json.load(f)


def run_tex(d, tex, tool, fmtdir):
    base = tex[:-4]
    env = dict(os.environ)
    if tool == "latex209":
        env["TEXINPUTS"] = ".:%s:" % fmtdir
        cmd = ["tex", "-fmt=%s/lplain" % fmtdir]
    elif tool == "plaintex":
        cmd = ["tex"]
    elif tool == "ptex":
        cmd = ["ptex"]
    elif tool == "jlatex209":
        env["TEXINPUTS"] = ".:%s:" % fmtdir
        cmd = ["ptex", "-fmt=%s/jlplain" % fmtdir]
    elif tool == "platex209":
        cmd = ["platex"]
    else:
        raise SystemExit("unknown tool " + tool)
    for _ in range(2):          # twice: cross references, as an author would
        r = subprocess.run(cmd + ["-no-shell-escape", "-interaction=nonstopmode", tex],
                           cwd=d, env=env, capture_output=True, text=True)
    log = open(os.path.join(d, base + ".log"), errors="replace").read()
    errs = [ln for ln in log.splitlines() if ln.startswith("!")]
    over = sum(1 for ln in log.splitlines() if ln.startswith("Overfull"))
    under = sum(1 for ln in log.splitlines() if ln.startswith("Underfull"))
    if r.returncode != 0 or errs:
        print("%s: TeX errors: %s" % (tex, "; ".join(errs[:5])))
    return os.path.join(d, base + ".dvi"), over, under


def build(doc):
    d, cfg = load(doc)
    fmtdir = era()
    pdfs = []
    for tex, tool in cfg["parts"]:
        dvi, over, under = run_tex(d, tex, tool, fmtdir)
        pdf = dvi[:-4] + ".pdf"
        mag = cfg.get("mag", 1.0)
        part = cfg.get("part_opts", {}).get(tex, {})
        mag = part.get("mag", mag)
        cmd = ["dvipdfmx", "-q", "-p", cfg.get("paper", "a4"), "-m", str(mag),
               "-x", part.get("xoff", cfg.get("xoff", "1in")),
               "-y", part.get("yoff", cfg.get("yoff", "1in")), "-o", pdf, dvi]
        subprocess.run(cmd, cwd=d, check=True)
        print("%s [%s] -> %s, %d pages, overfull %d, underfull %d" % (
            tex, tool, os.path.basename(pdf), ocr_lib.n_pages(pdf), over, under))
        pdfs.append(pdf)
    out = os.path.join(d, cfg["output"])
    if len(pdfs) == 1:
        shutil.copy(pdfs[0], out)
    else:
        subprocess.run(["qpdf", "--empty", "--pages"] + pdfs + ["--", out], check=True)
    if cfg.get("notes"):
        dvi, _, _ = run_tex(d, cfg["notes"], cfg.get("notes_tool", "latex209"), fmtdir)
        subprocess.run(["dvipdfmx", "-q", "-p", "a4", "-o", dvi[:-4] + ".pdf", dvi],
                       cwd=d, check=True)
    print("%s: %d pages, sha256 %s" % (out, ocr_lib.n_pages(out), sha256(out)[:16]))


def scan_path(cfg):
    return os.path.join(ocr_lib.nonlocal_dir(), cfg["scan"])


def check(doc, extra):
    d, cfg = load(doc)
    figs = sorted(set(cfg.get("fig_pages", [])) | set(cfg.get("title_pages", [])))
    cmd = [sys.executable, os.path.join(HERE, "rtcheck.py"), scan_path(cfg),
           os.path.join(d, cfg["output"]), os.path.join(d, "check"),
           "--lang", cfg.get("lang", "en")]
    if figs:
        cmd += ["--fig", ",".join(str(p) for p in figs)]
    if cfg.get("page_map"):
        cmd += ["--map", cfg["page_map"]]
    # standing page-offset exceptions, recorded in the document's notes
    if os.path.exists(os.path.join(d, "offset_allow.tsv")):
        cmd += ["--allow", os.path.join(d, "offset_allow.tsv")]
    cmd += extra
    r = subprocess.run(cmd)
    if r.returncode:
        sys.exit(r.returncode)


def ocrdraft(doc):
    d, cfg = load(doc)
    rel = cfg["scan"][:-4]
    root = os.path.join(ocr_lib.nonlocal_dir(), "ocr", rel)
    out = os.path.join(d, "ocr_draft.txt")
    with open(out, "w") as f:
        for p in range(1, ocr_lib.n_pages(scan_path(cfg)) + 1):
            f.write("%%%%PAGE %d\n" % p)
            t = os.path.join(root, "p%04d.vis.tsv" % p)
            if os.path.exists(t):
                for r in ocr_lib.read_tsv(t):
                    f.write(r[3] + "\n")
            else:
                f.write("%% no OCR held for this page\n")
    print(out)


def manifest():
    root = out_root()
    rows = []
    for doc in sorted(os.listdir(root)):
        j = os.path.join(root, doc, "doc.json")
        if not os.path.exists(j):
            continue
        d, cfg = load(doc)
        if cfg.get("status") == "check copy":
            continue  # a turned copy used only by the checkers (tm1074sk, tm0859sk)
        out = os.path.join(d, cfg["output"])
        scan = scan_path(cfg)
        rows.append([cfg["id"], cfg["title"], cfg["scan"], sha256(scan),
                     str(ocr_lib.n_pages(scan)),
                     sha256(out) if os.path.exists(out) else "-",
                     str(ocr_lib.n_pages(out)) if os.path.exists(out) else "0",
                     cfg["tool_record"], cfg["status"],
                     cfg.get("lines_pages_match", "-"), cfg.get("figures_match", "-"),
                     cfg.get("listings", "-"), cfg.get("terms", "disk-only (default)")])
    mf = os.path.join(HERE, "MANIFEST.tsv")
    # keep the rows of documents built elsewhere (a cloud session, another
    # machine): their output is not on this disk to re-hash
    have = {r[0] for r in rows}
    if os.path.exists(mf):
        for ln in open(mf, encoding="utf-8"):
            r = ln.rstrip("\n").split("\t")
            if ln.startswith("#") or r[0] == "id" or r[0] in have or len(r) < 13:
                continue
            rows.append(r)
    rows.sort(key=lambda r: r[0])
    with open(mf, "w") as f:
        f.write("# Generated by rt.py manifest.  Outputs are disk-only (see README.md, Terms).\n")
        f.write("id\ttitle\tsource\tsource_sha256\tsource_pages\toutput_sha256\t"
                "output_pages\ttool\tstatus\tline_page_breaks\tfigures\tlistings\tterms\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    print(mf, len(rows), "rows")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    c = sys.argv[1]
    if c == "era":
        if len(sys.argv) > 3 and sys.argv[2] == "--archive":
            era(sys.argv[3])
        elif len(sys.argv) == 2:
            era()
        else:
            sys.exit(__doc__)
    elif c == "build":
        build(sys.argv[2])
    elif c == "check":
        check(sys.argv[2], sys.argv[3:])
    elif c == "manifest":
        manifest()
    elif c == "ocrdraft":
        ocrdraft(sys.argv[2])
    else:
        sys.exit(__doc__)
