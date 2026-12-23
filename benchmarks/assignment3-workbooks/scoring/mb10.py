"""Adapter exposing the sealed MB10 v4 package through the unified scoring entry.

The MB10 package lives in a dash-named directory (``mb10-v4``) and keeps its own
business rules: source-preservation snapshot, formula-only Model report, header
contract and external-reference rejection. The unified entry only needs the
``grade(answers, tasks, image, log)`` signature used by the other suites; this
module loads the package's own ``score.py`` by file path and forwards each
sealed workbook to its sealed-package grader.
"""

import importlib.util
import sys
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook

PACKAGE = Path(__file__).resolve().parents[1] / 'mb10-v4'

_mb = None
_keys = None


def _load():
    """Load the sealed MB10 package grader once (module name is kept distinct)."""
    global _mb
    if _mb is None:
        if str(PACKAGE) not in sys.path:
            sys.path.insert(0, str(PACKAGE))
        spec = importlib.util.spec_from_file_location('mb10_v4_score', PACKAGE / 'score.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _mb = mod
    return _mb


def _frozen_keys():
    """Rebuild the frozen check table (hashes verified by verify_keys.rebuild)."""
    global _keys
    if _keys is None:
        _keys = _load().rebuild()
    return _keys


def grade(answers, tasks, image, log):
    """Unified entry adapter.

    ``answers`` maps case id to the sealed submission ``xlsx`` path; ``tasks``
    maps case id to ``(task, {asset_name: bytes})`` as prepared by
    ``workflow_harness.inputs``.
    """
    mb = _load()
    keys = _frozen_keys()
    details: dict[str, dict] = {}
    for case, submission in answers.items():
        _, assets = tasks[case]
        raw = submission.read_bytes()
        public = assets['input.xlsx']
        wb = load_workbook(BytesIO(public))
        src = {sheet.title: mb.cells(sheet) for sheet in wb}
        wb.close()
        details[case] = mb.grade(raw, src, keys[case], image)
    return details
