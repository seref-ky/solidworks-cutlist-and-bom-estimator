import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from sw_cutlist.parser import read, normalize, FIELDS
from sw_cutlist.nesting import estimate

ROOT = Path(__file__).resolve().parents[1]
GOOD = ROOT/"examples/industrial_conveyor_frame_cutlist.csv"
BAD = ROOT/"examples/bad_cutlist_overlength.csv"


@pytest.mark.parametrize("raw,expected", [
    (" rhs60 X 40 × 3 ", "RHS 60x40x3"), ("shs50x50x3","SHS 50x50x3"),
    ("ipe100","IPE 100"),("l 40x40x4","L 40x40x4")])
def test_profile(raw, expected):
    assert normalize(raw) == expected


@pytest.mark.parametrize("method", ["ffd","bfd","auto"])
@pytest.mark.parametrize("kerf", [0,3,"2.75"])
def test_balance(method, kerf):
    r = estimate(read(GOOD), kerf=kerf, method=method)
    assert len(r["families"]) == 3
    cuts = []
    for f in r["families"]:
        for b in f["bars"]:
            cuts.extend(b["cuts"])
            assert sum(p["mm"] for p in b["cuts"]) + len(b["cuts"])*r["kerf_mm"] + 20 + b["tail_mm"] == 6000
            assert b["reuse"] == (b["tail_mm"] >= 500)
    assert len(cuts) == 42
    assert r["totals"]["kerf_mm"] == 42*r["kerf_mm"]


@pytest.mark.parametrize("key,value", [
    ("Profile",""), ("Material",""), ("PartNo",""), ("Qty","1.5"), ("Qty","0"),
    ("Qty","-2"), ("Length_mm","NaN"), ("Length_mm","0"), ("Length_mm","-1"),
    ("Length_mm","5980"), ("Length_mm","6250"), ("UnitMass_kg","bad")])
def test_bad_row(key,value):
    r = estimate([{**read(GOOD)[0],key:value}])
    assert r["status"] == "FAIL" and not r["families"]


@pytest.mark.parametrize("length,reuse", [(5477,True),(5478,False),(5977,False)])
def test_boundary(length,reuse):
    r = estimate([dict(read(GOOD)[0], Length_mm=length, Qty=1)])
    assert r["families"][0]["bars"][0]["reuse"] == reuse


def test_mass():
    t = estimate(read(GOOD),rates={"s235jr":2})["totals"]
    assert t["count"] == 12 and t["cut_mm"] == 56960
    assert float(t["net_kg"]) == pytest.approx(306.4404)
    assert float(t["gross_kg"]) == pytest.approx(387.24)
    assert t["cost_eur"] == 2*t["gross_kg"]
    assert estimate(read(GOOD),rates={})["totals"]["cost_eur"] is None


def test_xlsx(tmp_path):
    book = Workbook()
    book.active.append(FIELDS)
    book.active.append([1,"B","IPE100","Steel",1000,2])
    path = tmp_path/"sample.xlsx"
    book.save(path)
    r = estimate(read(path))
    assert r["totals"]["net_kg"] is None and r["totals"]["cut_mm"] == 2000


@pytest.mark.parametrize("file,code", [(GOOD,0),(BAD,2)])
def test_cli(tmp_path,file,code):
    cmd = [sys.executable,"-m","sw_cutlist",str(file),"--out-dir",str(tmp_path)]
    result = subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True)
    assert result.returncode == code, result.stderr
    workbook = load_workbook(tmp_path/"rfq_bom.xlsx")
    assert workbook.sheetnames == ["Purchasing_Summary","Bar_Cut_Plan","QA_Audit"]
    report = json.loads((tmp_path/"rfq_summary.json").read_text(encoding="utf8"))
    assert (tmp_path/"rfq_summary.md").is_file()
    assert (tmp_path/"cut_plan.png").exists() == (code == 0)
    if code:
        assert report["status"] == "FAIL"
        assert [msg.split()[0] for _,msg in report["errors"]] == ["Overlength","Missing","Qty"]
    else:
        assert workbook["Bar_Cut_Plan"].max_row == 43


def test_vba():
    src = next((ROOT/"macros").glob("*.bas")).read_text(encoding="utf8")
    for token in ["Option Explicit","SldWorks.SldWorks",'GetTypeName2 = "CutListFolder"',
                  "mgr.Get4", "ADODB.Stream","utf-8",",".join(FIELDS),
                  "DESCRIPTION","LENGTH","QUANTITY","MATERIAL","MASS","ANGLE1","ANGLE2"]:
        assert token in src
    assert src.count("End Sub") == 2 and src.count("End Function") == 3
    assert all(line.count('"') % 2 == 0 for line in src.splitlines())


def test_portability():
    forbidden = re.compile(rb"(?i)(?:\b[a-z]:[\\/]|obsi" + rb"dian|\x2esecr" + rb"ets|/(?:home|users)/)")
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(p in {".git",".venv","__pycache__",".pytest_cache","build","dist"} for p in path.relative_to(ROOT).parts):
            continue
        if path.suffix == ".xlsx":
            with zipfile.ZipFile(path) as archive:
                for name in archive.namelist():
                    assert not forbidden.search(archive.read(name)), name
        elif path.suffix != ".png":
            assert not forbidden.search(path.read_bytes()), path
