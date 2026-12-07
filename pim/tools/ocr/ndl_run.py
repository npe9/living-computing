"""Run NDLOCR-Lite's own ocr.py with its CPU threads capped.

    <ndlocr venv>/bin/python ndl_run.py SRC_DIR ocr.py-args...

NDLOCR-Lite (National Diet Library, CC BY 4.0; README.md "Round 2")
creates its layout detector's onnxruntime session with the default thread
pool (every core) and recognises lines in a ThreadPoolExecutor of default
size.  The OCR batch runs up to four of these at once on a shared
machine, so this wrapper caps both at NDL_THREADS (default 2) before
running ocr.py unchanged.  The vendor source is not edited.
"""
import concurrent.futures as cf
import os
import runpy
import sys

N = int(os.environ.get("NDL_THREADS", "2"))
src = sys.argv[1]

import onnxruntime  # noqa: E402

_Orig = onnxruntime.SessionOptions


class CappedOptions(_Orig):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.intra_op_num_threads = N
        self.inter_op_num_threads = 1


onnxruntime.SessionOptions = CappedOptions

_OrigPool = cf.ThreadPoolExecutor


class CappedPool(_OrigPool):
    def __init__(self, max_workers=None, *a, **k):
        super().__init__(max_workers=min(max_workers or N, N), *a, **k)


cf.ThreadPoolExecutor = CappedPool

sys.path.insert(0, src)
os.chdir(src)
sys.argv = ["ocr.py"] + sys.argv[2:]
runpy.run_path(os.path.join(src, "ocr.py"), run_name="__main__")
