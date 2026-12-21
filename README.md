# SolidWorks Cut-List & BOM Estimator

Turn exported SolidWorks Weldment Cut-List or assembly BOM CSV/XLSX tables into a stock order, saw sequence and material RFQ. Python runs headlessly. This MIT open-source toolkit ships no proprietary SolidWorks files. The optional standalone VBA macro is meant for your own licensed SolidWorks desktop installation. Use a license appropriate for your intended work, including commercial use.

![Conveyor support frame cutting plan](examples/output/conveyor_frame/cut_plan.png)

## Run with Python 3.10+

```sh
python -m pip install -r requirements.txt
python -m sw_cutlist examples/industrial_conveyor_frame_cutlist.csv --out-dir examples/output/conveyor_frame
python -m sw_cutlist examples/bad_cutlist_overlength.csv --out-dir rfq_bad
python -m pytest -v
```

The 18-row example yields 42 pieces on 12 bars at 79.11% utilization. The second command with a CSV exits 2 for a 6250 mm beam, missing material and zero quantity. Any row failure blocks the whole order. Use a dedicated output folder per job. Reports are replaced on rerun and a failed audit clears the previous chart.

- [Purchasing order and bar sequence](examples/output/conveyor_frame/rfq_summary.md) in mm
- [Workbook](examples/output/conveyor_frame/rfq_bom.xlsx) with purchasing, cut angles and QA
- [JSON](examples/output/conveyor_frame/rfq_summary.json) with source rows, family totals and per-bar cuts
- PNG with saw ticks and tails. Very narrow segments may omit labels. Refer to the workbook for full detail.

## Input contract

Comma-separated UTF-8 with optional BOM or active XLSX sheet with cached values. First row headers are case-insensitive.

```csv
ItemNo,PartNo,Profile,Material,Length_mm,Qty,UnitMass_kg,Angle1_deg,Angle2_deg
1,S01,SHS 60x60x4,S235JR,2010,2,13.7082,0,0
```

Filter assembly BOMs to linear members. Supply PartNo, Profile, Material, positive length and positive integer Qty. Use plain decimal numbers with a dot. ItemNo, mass per piece in kg and end angles in degrees are optional. Profile spacing, case and multiplication signs are normalized. Each profile and grade buys separate stock. Angles are recorded only. Verify long-point dimensions, mitre allowances, tolerances and machine constraints before cutting.

## Estimation model

Defaults are `--stock-length 6000 --kerf 3 --trim 20 --min-reusable-remnant 500 --method auto`. All dimensions are mm. One trim allowance per bar and one kerf per piece including the last. Each bar balances cut lengths + kerfs + trim + tail. Tails at or above the threshold are reusable. Scrap tails exclude trim and kerf. All percentages use purchased length as denominator.

Auto compares first-fit decreasing and best-fit decreasing per family, minimizing bar count then maximizing total reusable length and largest reusable tail. Force either with `--method ffd` or `--method bfd`. Counts are exact for the selected heuristic plan. Global optimality is not guaranteed.

Net mass sums quantity × piece mass. Gross mass scales each family's net mass by purchased length / cut length, assuming uniform linear density. Missing masses leave affected estimates blank. **Editable reference rates only**. Default S235JR is an illustrative EUR 1.20/kg. Replace the rate table with `--prices rates.json` or inline JSON such as `--prices '{"S235JR":1.35}'`. Unknown rates leave costs unavailable. Cost uses gross mass before tax, labor, freight or remnant credit.

## Desktop export

Update the active configuration's cut list in a saved weldment part. Import [the VBA module](macros/Export_WeldmentCutList_CSV.bas) in the SolidWorks VBA editor and run `main`. It writes a UTF-8 CSV alongside the part. Folder name becomes PartNo and DESCRIPTION becomes Profile. Verify LENGTH (mm), QUANTITY, MATERIAL, MASS (kg per piece), ANGLE1 and ANGLE2 mappings for your templates. Use ungrouped numeric properties. Decimal commas are converted to dots. No unit conversion is performed.

CI checks VBA source statically. Live desktop SolidWorks execution was not run in CI.
