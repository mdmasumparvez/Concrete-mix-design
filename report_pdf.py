"""PDF report."""

import math
import os
import re
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.graphics.widgets.markers import makeMarker
from reportlab.platypus import (HRFlowable, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

from calculations import units as U
from calculations.exposure import CEMENT_TYPES
from data import aci_tables as T

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
NAVY, LIGHT, GRID, ZEBRA = colors.HexColor("#1F3A5F"), colors.HexColor("#DCE6F2"), colors.HexColor("#B8C4D2"), colors.HexColor("#F4F7FB")
WIDTH = A4[0] - 36 * mm

_base = dict(fontName="Helvetica", fontSize=8.5, leading=11)
S = {
    "body": ParagraphStyle("body", **{**_base, "fontSize": 9, "leading": 12.5}),
    "cell": ParagraphStyle("cell", **_base),
    "cellr": ParagraphStyle("cellr", alignment=TA_RIGHT, **_base),
    "hdr": ParagraphStyle("hdr", **{**_base, "fontName": "Helvetica-Bold", "textColor": colors.white}),
    "hdrr": ParagraphStyle("hdrr", alignment=TA_RIGHT, **{**_base, "fontName": "Helvetica-Bold", "textColor": colors.white}),
    "sec": ParagraphStyle("sec", **{**_base, "fontName": "Helvetica-Bold", "fontSize": 9, "textColor": NAVY}),
    "label": ParagraphStyle("label", **{**_base, "fontName": "Helvetica-Bold", "textColor": NAVY}),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=12, spaceAfter=2),
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.white),
    "subtitle": ParagraphStyle("subtitle", fontName="Helvetica", fontSize=10, leading=14, textColor=colors.white),
    "note": ParagraphStyle("note", **{**_base, "fontSize": 8.5, "leftIndent": 8, "bulletIndent": 0}),
}


def P(text, style="cell"):
    """Escape text and render unit superscripts (m3 -> m^3) with markup, never Unicode glyphs."""
    t = re.sub(r"\b(m|ft|yd)3\b", r"\1<super>3</super>", escape(str(text)))
    return Paragraph(t, S[style])


def PM(markup, style="body"):
    """Paragraph from markup the caller has already escaped; unit superscripts still applied."""
    return Paragraph(re.sub(r"\b(m|ft|yd)3\b", r"\1<super>3</super>", markup), S[style])


def heading(text):
    return [P_raw(text, "h1"), HRFlowable(width="100%", thickness=1, color=NAVY, spaceAfter=5)]


def P_raw(text, style):
    return Paragraph(escape(text), S[style])


def grid(rows, widths, right_from=None, header=True):
    """rows: list of lists of strings. Columns >= right_from are right aligned."""
    data = []
    for ri, row in enumerate(rows):
        hdr = header and ri == 0
        data.append([P(c, ("hdr" if hdr else "cell") + ("r" if right_from is not None and ci >= right_from else ""))
                     for ci, c in enumerate(row)])
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    for i in range(1 if header else 0, len(rows)):
        if (i % 2) == 0:
            st.append(("BACKGROUND", (0, i), (-1, i), ZEBRA))
    t.setStyle(TableStyle(st))
    return t


def kv_table(rows):
    """rows: (key, value) pairs, or ("#", "Section title") for a section band."""
    data, st = [[P("Parameter", "hdr"), P("Value", "hdr")]], [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    for k, v in rows:
        if k == "#":
            data.append([P(v, "sec"), ""])
            st += [("SPAN", (0, len(data) - 1), (1, len(data) - 1)), ("BACKGROUND", (0, len(data) - 1), (-1, len(data) - 1), LIGHT)]
        else:
            data.append([P(k), P(v)])
    t = Table(data, colWidths=[WIDTH * 0.42, WIDTH * 0.58], repeatRows=1)
    t.setStyle(TableStyle(st))
    return t


PALETTE = ["#1F3A5F", "#3E7CB1", "#81A4CD", "#B8C4D2", "#E0A458", "#C8553D", "#6B9080", "#A4C3B2", "#8E7DBE"]


def pie_chart(r):
    items = [(k, v) for k, v in r.volumes.items() if v > 0]
    d = Drawing(WIDTH, 58 * mm)
    pie = Pie()
    pie.x, pie.y, pie.width, pie.height = 6 * mm, 4 * mm, 50 * mm, 50 * mm
    pie.data = [v for _, v in items]
    pie.labels = None
    pie.sideLabels = 0
    pie.slices.strokeColor = colors.white
    pie.slices.strokeWidth = 0.6
    for i in range(len(items)):
        pie.slices[i].fillColor = colors.HexColor(PALETTE[i % len(PALETTE)])
    d.add(pie)
    y = 54 * mm - 6
    for i, (k, v) in enumerate(items):
        d.add(Rect(70 * mm, y - 1, 4 * mm, 4 * mm, fillColor=colors.HexColor(PALETTE[i % len(PALETTE)]), strokeColor=None))
        d.add(String(77 * mm, y, f"{k}: {v * 100:.1f} %  ({U.num('absvol', v)} {U.label('absvol')})", fontSize=8,
                     fontName="Helvetica"))
        y -= 5.2 * mm
    return d


def wcm_chart(r):
    """w/cm vs f'cr: Table 5.3.4 curve with the selected design point."""
    sk = lambda mpa: U.from_si("stress", mpa)
    col = 2 if r.inputs.air_entrained else 1
    if r.curve:
        a, b, pts = r.curve["a"], r.curve["b"], r.curve["points"]
        lo, hi = pts[0][0], pts[-1][0]
        line = [(lo + (hi - lo) * i / 20, sk(math.exp(a + b * (lo + (hi - lo) * i / 20)))) for i in range(21)]
        meas = [(w, sk(f)) for w, f in pts]
        name = "Laboratory curve"
    else:
        line = [(row[col], sk(U.psi_to_mpa(row[0]))) for row in T.WCM_TABLE if row[col] is not None]
        meas, name = [], "Table 5.3.4"
    line.sort()
    sel = [(r.wcm_selected, sk(r.fcr_mpa))]
    d = Drawing(WIDTH, 66 * mm)
    lp = LinePlot()
    lp.x, lp.y, lp.width, lp.height = 16 * mm, 11 * mm, WIDTH - 26 * mm, 48 * mm
    lp.data = [line, sel] + ([meas] if meas else [])
    lp.lines[0].strokeColor, lp.lines[0].strokeWidth = colors.HexColor("#3E7CB1"), 1.6
    lp.lines[1].strokeColor, lp.lines[1].symbol = None, makeMarker("FilledCircle", size=6, fillColor=colors.HexColor("#C8553D"))
    if meas:
        lp.lines[2].strokeColor, lp.lines[2].symbol = None, makeMarker("FilledDiamond", size=5, fillColor=NAVY)
    ws = [p[0] for p in line] + [r.wcm_selected]
    ys = [p[1] for p in line + meas + sel]
    lp.xValueAxis.valueMin, lp.xValueAxis.valueMax = max(0.2, min(ws) - 0.05), max(ws) + 0.05
    lp.xValueAxis.valueStep = 0.1
    lp.yValueAxis.valueMin, lp.yValueAxis.valueMax = min(ys) * 0.9, max(ys) * 1.08
    lp.xValueAxis.labels.fontSize = lp.yValueAxis.labels.fontSize = 7
    lp.xValueAxis.labelTextFormat = "%.2f"
    lp.yValueAxis.labelTextFormat = "%.0f"
    lp.xValueAxis.visibleGrid = lp.yValueAxis.visibleGrid = 1
    lp.xValueAxis.gridStrokeColor = lp.yValueAxis.gridStrokeColor = colors.HexColor("#E3E8EF")
    d.add(lp)
    d.add(String(WIDTH / 2, 2 * mm, "w/cm", fontSize=8, textAnchor="middle", fontName="Helvetica"))
    d.add(String(2 * mm, 62 * mm, f"f'cr ({U.label('stress')})", fontSize=8, fontName="Helvetica"))
    d.add(String(WIDTH - 70 * mm, 62 * mm, f"- {name}     o design point (w/cm {r.wcm_selected:.2f})", fontSize=7.5,
                 fontName="Helvetica", fillColor=colors.HexColor("#444444")))
    return d


def signature_block():
    rows = [["", "Name", "Signature", "Date"], ["Prepared by", "", "", ""], ["Checked by", "", "", ""],
            ["Approved by", "", "", ""]]
    t = grid(rows, [30 * mm, WIDTH * 0.3, WIDTH * 0.3, WIDTH - 30 * mm - WIDTH * 0.6])
    t._argH[1:] = [11 * mm] * 3
    return KeepTogether(heading("Approval") + [t])


def _inputs_rows(r):
    i, e, ad = r.inputs, r.inputs.exposure, r.inputs.admixture
    size = f"{T.SIZE_LABEL_IN[i.ca.nmas_mm]} in. ({i.ca.nmas_mm:g} mm)"
    scm = lambda n, s: (f"{n}", f"{s.pct:g} % of cementitious, SG {s.sg:g}" + (f", Class {s.fly_ash_class}" if s.fly_ash_class else "")
                        if s.pct > 0 else "none")
    wr = {"none": "none", "table_wra": "Table 5.3.3.1 WRA (-5 %)", "table_hrwra": "Table 5.3.3.1 HRWRA (-12 %)",
          "user": f"user-verified {ad.water_reduction_pct:g} %"}[ad.water_basis]
    rows = [("#", "Concrete requirements"),
            ("Specified strength f'c", U.fmt("stress", i.fc_mpa)),
            ("Strength basis", r.fcr_basis),
            ("Slump", U.fmt("length", i.slump_mm)),
            ("Nominal maximum aggregate size", size),
            ("Concrete type", "Air-entrained" if i.air_entrained else "Non-air-entrained"),
            ("Exposure classes", f"{e.freeze}{' (plain)' if e.f3_plain else ''}, {e.sulfate}"
                                  f"{' (Option %d)' % e.s3_option if e.sulfate == 'S3' else ''}, {e.water}, {e.corrosion}"
                                  f"{' (prestressed)' if e.prestressed else ''}"),
            ("Required concrete volume", U.fmt("vol", i.volume_m3)),
            ("Minimum cementitious content", U.fmt("conc", i.min_cm_kg_m3) if i.min_cm_kg_m3 else "none"),
            ("Concrete temperature", U.fmt("temp", i.concrete_temp_c) if i.concrete_temp_c is not None else "standard (20-25 C)"),
            ("Workability class", "Less workable (+10 % coarse aggregate)" if i.less_workable else "Usual reinforced construction"),
            *([("Required oven-dry density", U.fmt("uw", i.required_dry_density_kg_m3))] if i.required_dry_density_kg_m3 else []),
            *([("Strength - w/cm relationship", f"Laboratory curve, {len(i.lab_curve)} results")] if i.lab_curve else []),
            ("#", "Cementitious materials"),
            ("Cement type", CEMENT_TYPES[i.cement_type]),
            ("Cement specific gravity", f"{i.cement_sg:g}"),
            scm("Fly ash", i.fly_ash), scm("GGBS / slag", i.slag), scm("Silica fume", i.silica_fume),
            ("#", "Fine aggregate"),
            ("Specific gravity (SSD)", f"{i.fa.sg_ssd:g}"),
            ("Absorption / total moisture", f"{i.fa.absorption_pct:g} % / {i.fa.moisture_pct:g} %"),
            ("Fineness modulus", f"{i.fa.fineness_modulus:g}" + (" (manufactured sand)" if i.fa.manufactured else "")),
            ("#", "Coarse aggregate"),
            ("Specific gravity (SSD)", f"{i.ca.sg_ssd:g}"),
            ("Absorption / total moisture", f"{i.ca.absorption_pct:g} % / {i.ca.moisture_pct:g} %"),
            ("Dry-rodded unit weight", U.fmt("uw", i.ca.dry_rodded_kg_m3)),
            ("Particle shape", "Rounded" if i.ca.rounded else "Angular / not rounded"),
            ("#", "Chemical admixture")]
    if ad.dosage_pct > 0 or ad.water_basis != "none":
        rows += [("Admixture", ad.name or "unnamed"), ("Specific gravity", f"{ad.sg:g}"),
                 ("Dosage", f"{ad.dosage_pct:g} % of cementitious mass"),
                 ("Water content of admixture", f"{ad.water_content_pct:g} %"), ("Water reduction applied", wr)]
    else:
        rows.append(("Admixture", "none"))
    return rows


def _step_block(s):
    lw = 24 * mm
    t = Table([[P(f"{s.number}.  {s.title}", "sec"), ""],
               [P("Equation", "label"), P(s.equation)], [P("Values", "label"), P(s.substitution)],
               [P("Result", "label"), P(s.result)], [P("Reference", "label"), P(s.reference)]],
              colWidths=[lw, WIDTH - lw])
    t.setStyle(TableStyle([("SPAN", (0, 0), (1, 0)), ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                           ("BOX", (0, 0), (-1, -1), 0.4, GRID), ("LINEBELOW", (0, 1), (-1, -2), 0.2, GRID),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
    return KeepTogether([t, Spacer(1, 5)])


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(GRID); canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
    canvas.setFont("Helvetica", 7.5); canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(18 * mm, 10 * mm, "Concrete Mix Design Report - ACI PRC-211.1-22 - first trial batch proportions")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def _header(title, subtitle, project, now):
    cells = [[P_raw(title, "title")], [P_raw(subtitle, "subtitle")]]
    banner = Table(cells, colWidths=[WIDTH])
    banner.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), NAVY), ("LEFTPADDING", (0, 0), (-1, -1), 12),
                                ("TOPPADDING", (0, 0), (0, 0), 14), ("BOTTOMPADDING", (0, -1), (-1, -1), 14)]))
    unit = "SI (MPa, mm, kg/m3)" if U.label("stress") == "MPa" else "Inch-pound (psi, in., lb/ft3, lb/yd3)"
    info = [["Project", project.project or "-", "Prepared by", project.engineer or "-"],
            ["Date", now.strftime("%d %B %Y, %H:%M"), "Unit system", unit]]
    t = grid(info, [22 * mm, WIDTH / 2 - 22 * mm, 32 * mm, WIDTH / 2 - 32 * mm], header=False)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), LIGHT), ("BACKGROUND", (2, 0), (2, -1), LIGHT)]))
    return [banner, Spacer(1, 6), t]


def _mix_sections(r, start=1):
    """Sections 1..7 for a MixResult (inputs, summary, charts, quantities, moisture, final mix, notes, steps)."""
    i, m, e = r.inputs, r.moisture, r.exposure
    cl, ab, mass = U.label("conc"), U.label("absvol"), U.label("mass")
    n = lambda x: U.num("conc", x)
    k = start
    story = heading(f"{k}. Design Inputs") + [kv_table(_inputs_rows(r))]
    k += 1
    summary = [("Specified strength f'c", U.fmt("stress", i.fc_mpa)),
               ("Required average strength f'cr", U.fmt("stress", r.fcr_mpa)),
               ("Selected slump", U.fmt("length", i.slump_mm) + ("" if U.label("length") == "in." else f" ({r.slump_in:.2f} in. used for Table 5.3.3)")),
               ("Nominal maximum aggregate size", f"{T.SIZE_LABEL_IN[i.ca.nmas_mm]} in. ({i.ca.nmas_mm:g} mm)"),
               ("Air content", f"{r.air_pct:.1f} %"),
               ("w/cm from strength", f"{r.wcm_strength:.2f}"),
               ("w/cm maximum from exposure", "none" if e.max_wcm is None else f"{e.max_wcm:.2f}"),
               ("Selected w/cm", f"{r.wcm_selected:.2f}  ({r.wcm_source})"),
               ("Actual w/cm in mix", f"{r.wcm_actual:.3f}"),
               ("Paste volume (water + cementitious)", f"{r.paste_volume * 100:.1f} % of concrete volume")]
    if r.density_check:
        dc = r.density_check
        summary.append(("Oven-dry density check", f"{dc['status']} (est. {U.fmt('uw', dc['est_low'])} to "
                        f"{U.fmt('uw', dc['est_high'])}; required {U.fmt('uw', dc['required'])})"))
    story.append(KeepTogether(heading(f"{k}. Design Summary") + [kv_table(summary)]))
    k += 1

    rows = [["Material", f"Quantity ({cl})", f"Abs. volume ({ab})"]]
    for name, v in r.masses.items():
        if v > 0:
            rows.append([name, U.num("conc", v, 2 if name == "Admixture" else None), U.num("absvol", r.volumes.get(name, 0))])
    rows.append(["Air", "-", U.num("absvol", r.volumes["Air"])])
    rows.append(["TOTAL", n(sum(r.masses.values())), U.num("absvol", sum(r.volumes.values()), 3)])
    story.append(KeepTogether(heading(f"{k}. Material Quantities (design, SSD basis)") + [
        grid(rows, [WIDTH * 0.46, WIDTH * 0.27, WIDTH * 0.27], right_from=1), Spacer(1, 4),
        P(f"Total cementitious material: {U.fmt('conc', r.cm)}.  Fresh density: {U.fmt('conc', r.density['fresh'])}.  "
          f"Air-free density: {U.fmt('conc', r.density['air_free'])} (per unit volume of concrete).", "body")]))
    k += 1
    story.append(KeepTogether(heading(f"{k}. Charts") + [P("Absolute volume composition", "label"), pie_chart(r),
                                                      P("Strength - w/cm relationship and design point", "label"), wcm_chart(r)]))
    k += 1

    mrows = [["Item", cl], ["Fine aggregate SSD weight", n(m["fa_ssd"])], ["Fine aggregate wet batch weight", n(m["fa_wet"])],
             ["Coarse aggregate SSD weight", n(m["ca_ssd"])], ["Coarse aggregate wet batch weight", n(m["ca_wet"])],
             ["Water contributed by aggregates (net)", n(m["free_total"])],
             ["of which fine aggregate / coarse aggregate", f"{n(m['fa_free'])} / {n(m['ca_free'])}"],
             ["Design mixing water", n(m["design_water"])]]
    if m["adm_water"] > 0:
        mrows.append(["Water contained in admixture (counted)", n(m["adm_water"])])
    mrows.append(["Additional water to be added", n(m["water_to_add"])])
    story.append(KeepTogether(heading(f"{k}. Moisture Correction") + [grid(mrows, [WIDTH * 0.7, WIDTH * 0.3], right_from=1)]))
    k += 1

    cm = r.cm
    ratio = [["Basis", "Cementitious : Fine agg. : Coarse agg."],
             ["SSD (design), by mass", f"1 : {r.masses['Fine Aggregate'] / cm:.2f} : {r.masses['Coarse Aggregate'] / cm:.2f}"],
             ["Wet batch, by mass", f"1 : {m['fa_wet'] / cm:.2f} : {m['ca_wet'] / cm:.2f}"]]
    brows = [["Material", f"Quantity ({mass})"]] + [[name, U.num("mass", v)] for name, v in r.batch.items()]
    story.append(KeepTogether(heading(f"{k}. Final Mix Proportion") + [
        grid(ratio, [WIDTH * 0.4, WIDTH * 0.6], right_from=1), Spacer(1, 4),
        P(f"w/cm = {r.wcm_actual:.3f}.  Design water = {U.fmt('conc', r.water)}.  "
          f"Water to add = {U.fmt('conc', m['water_to_add'])}.", "body"), Spacer(1, 6),
        PM(f"<b>Total batch quantities for {escape(U.fmt('vol', i.volume_m3))}</b> ({mass}). 'Wet' aggregates and "
           "'Water to add' are the actual batching values; other rows are design values."),
        Spacer(1, 3), grid(brows, [WIDTH * 0.6, WIDTH * 0.4], right_from=1)]))
    k += 1

    if r.log.warnings or r.log.notes:
        story += heading(f"{k}. Warnings and Notes")
        for w in r.log.warnings:
            story.append(Paragraph("<b>Warning:</b> " + escape(w), S["note"], bulletText="\u2022"))
        for note in r.log.notes:
            story.append(Paragraph(escape(note), S["note"], bulletText="\u2022"))
        k += 1

    story += heading(f"{k}. Calculation Details (equations, substituted values, ACI references)")
    story += [P("References are ACI PRC-211.1-22 printed page numbers.", "body"), Spacer(1, 4)]
    story += [_step_block(s) for s in r.log.steps]
    story.append(P("Information outside ACI PRC-211.1-22: ACI 301-20 Table 4.2.1.1(b) and Sec. 4.2.2.6(a) (F3 / W1 / W2 "
                   "additional requirements); ASTM aggregate test methods; admixture manufacturer data. "
                   "Proportions are a first approximation and must be verified by trial batches (ASTM C192).", "body"))
    return story


def _build(story, prefix, title):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, f"{prefix}_{datetime.now():%Y%m%d_%H%M%S}.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                            bottomMargin=20 * mm, title=title, author="ACI Concrete Mix Design Calculator")
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return path


def generate_pdf(r):
    """Mix design report for a MixResult in the currently selected unit system; returns the file path."""
    story = _header("CONCRETE MIX DESIGN REPORT", "Selecting Proportions for Normal-Density and High-Density Concrete"
                    " - ACI PRC-211.1-22", r.inputs.project, datetime.now())
    story += _mix_sections(r) + [Spacer(1, 8), signature_block()]
    return _build(story, "ACI_Mix_Design_Report", "Concrete Mix Design Report - ACI PRC-211.1-22")


def generate_trial_pdf(trial):
    r = trial.result
    story = _header("TRIAL BATCH ADJUSTMENT REPORT", "Post-trial batch adjustments - ACI PRC-211.1-22 Sec. 5.3.10",
                    r.inputs.project, datetime.now())
    story += heading("A. Trial Batch Analysis") + [kv_table([(k, v) for k, v in trial.rows])]
    story += heading("B. Adjustment Steps") + [_step_block(s) for s in trial.log.steps]
    for w in trial.log.warnings:
        story.append(Paragraph("<b>Warning:</b> " + escape(w), S["note"], bulletText="\u2022"))
    story.append(PageBreak())
    story += [P_raw("ADJUSTED MIX FOR THE NEXT TRIAL BATCH", "h1")] + _mix_sections(r)
    story += [Spacer(1, 8), signature_block()]
    return _build(story, "ACI_Trial_Batch_Adjustment", "Trial Batch Adjustment Report")


