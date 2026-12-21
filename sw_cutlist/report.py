import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from matplotlib.figure import Figure


def fmt(n):
    return "N/A" if n is None else f"{n:,.2f}"


def plot(r, path):
    t = r["totals"]
    n = t["count"]
    fig = Figure(figsize=(15, 2.4 + .64*n), facecolor="#101927")
    ax = fig.add_axes([.15, .95/fig.get_figheight(), .61, .64*n/fig.get_figheight()])
    ax.set_xlim(0, r["stock_mm"])
    ax.set_ylim(n-.5, -.5)
    ax.axis("off")
    fig.text(.035, 1-.55/fig.get_figheight(), "01   /   STOCK CUTTING PLAN", color="white", size=19, weight="bold")
    fig.text(.035, .42/fig.get_figheight(),
             f'Stock {r["stock_mm"]:g} mm     /     Trim {r["trim_mm"]:g} mm     /     White ticks = {r["kerf_mm"]:g} mm kerf',
             color="#bed2ed", size=10)
    fig.text(.55, .42/fig.get_figheight(), "■   Reusable", color="#48d8a6")
    fig.text(.68, .42/fig.get_figheight(), "■   Scrap", color="#ff7575")
    i = 0
    for family in r["families"]:
        for bar in family["bars"]:
            ax.text(-.018, i, f'{i+1:02}   {family["profile"]}\n{family["material"]}',
                    transform=ax.get_yaxis_transform(), ha="right", va="center", color="#c7d9ea", size=9)
            x = r["trim_mm"]
            for j, piece in enumerate(bar["cuts"]):
                width = piece["mm"]
                ax.barh(i, width, left=x, height=.8, color=["#79c9fa","#a7a5fd","#ffc680"][j%3])
                label = f'{piece["part"]}\n{width:g}'
                size = min(9, 950*width/r["stock_mm"]/max(map(len,label.splitlines())))
                if size >= 5:
                    ax.text(x+width/2, i, label, ha="center", va="center", size=float(size), weight="bold", color="#102039")
                x += width
                ax.vlines(x, i-.4, i+.4, color="white", linewidth=.8)
                x += r["kerf_mm"]
            tail = bar["tail_mm"]
            ax.barh(i, tail, left=x, height=.8, color="#48d8a6" if bar["reuse"] else "#ff7575")
            if tail > .07*r["stock_mm"]:
                ax.text(x+tail/2, i, f"{tail:g}", ha="center", va="center", size=8)
            i += 1
    panel = fig.add_axes([.79,.12,.185,.76], facecolor="#1b2b40")
    panel.set_xticks([])
    panel.set_yticks([])
    panel.spines[:].set_visible(False)
    for j,(name,value) in enumerate([("BARS TO BUY",str(n)),("UTILIZATION",fmt(t["cut_pct"])+"%"),
                                    ("GROSS  /  kg",fmt(t["gross_kg"])),("NET  /  kg",fmt(t["net_kg"]))]):
        panel.text(.12,.91-j*.24,name,color="#a6bed7",size=9)
        panel.text(.12,.79-j*.24,value,color="#72dfc4",size=16,weight="bold")
    fig.savefig(path,dpi=160)


def write(report, out):
    out.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(report, default=float, indent=2, ensure_ascii=False)
    (out/"rfq_summary.json").write_text(raw, encoding="utf8")
    r = json.loads(raw)
    book = Workbook()
    order = book.active
    order.title = "Purchasing_Summary"
    plan = book.create_sheet("Bar_Cut_Plan")
    qa = book.create_sheet("QA_Audit")
    qa.append(["Source row", "QA • "+r["status"]])
    for issue in r["errors"]:
        qa.append(issue)
    md = ["# Stock RFQ • "+r["status"], ""]
    md.extend(f"- Row {line} — {issue}" for line, issue in r["errors"])
    keys = "count cut_mm cut_pct trim_mm kerf_mm scrap_mm scrap_pct reusable_mm reusable_pct net_kg gross_kg cost_eur".split()
    order.append(["Profile","Material","Reference EUR/kg", *keys])
    plan.append(["Bar","Profile","Material","PartNo","Length mm","Angle1 deg","Angle2 deg","Tail mm","Disposition"])
    png = out/"cut_plan.png"
    if r["errors"]:
        png.unlink(missing_ok=True)
    else:
        plot(r, png)
        t = r["totals"]
        md += [f'Buy **{t["count"]} × {r["stock_mm"]:g} mm** • {fmt(t["cut_pct"])}% utilization • '
               f'{fmt(t["gross_kg"])} kg gross / {fmt(t["net_kg"])} kg net • EUR {fmt(t["cost_eur"])} (editable reference rates)',
               "", f'Trim {r["trim_mm"]:g} mm/bar • kerf {r["kerf_mm"]:g} mm/cut • '
               f'reusable {t["reusable_mm"]:g} mm • scrap tails {t["scrap_mm"]:g} mm']
        source = {row["line"]: row for row in r["rows"]}
        i = 0
        for f in r["families"]:
            rate = r["reference_eur_kg"].get(f["material"])
            order.append([f["profile"],f["material"],rate,*[f[k] for k in keys]])
            md += ["",f'## {f["count"]} bars • {f["profile"]} / {f["material"]} • EUR {fmt(f["cost_eur"])}', ""]
            for b in f["bars"]:
                i += 1
                disposition = "reuse" if b["reuse"] else "scrap"
                labels = []
                for j,p in enumerate(b["cuts"]):
                    row = source[p["line"]]
                    labels.append(f'{p["part"]} ({p["mm"]:g})')
                    plan.append([i,f["profile"],f["material"],p["part"],p["mm"],row["Angle1_deg"],row["Angle2_deg"],
                                 None if j else b["tail_mm"],None if j else disposition])
                md.append(f'- **{i:02}**  '+ " · ".join(labels)+f' → {b["tail_mm"]:g} mm {disposition}')
        order.append(["TOTAL",None,None,*[t[k] for k in keys]])
    for sheet in book:
        sheet.freeze_panes = "A2"
        for col in sheet.columns:
            sheet.column_dimensions[get_column_letter(col[0].column)].width = max(15,max(len(str(c.value)) for c in col)+3)
            col[0].font = Font(bold=True,color="FFFFFF")
            col[0].fill = PatternFill("solid",fgColor="183452")
            for cell in col:
                if cell.data_type == "f":
                    cell.data_type = "s"
                if isinstance(cell.value,float):
                    cell.number_format = "0.00"
    book.save(out/"rfq_bom.xlsx")
    (out/"rfq_summary.md").write_text("\n".join(md)+"\n", encoding="utf8")
