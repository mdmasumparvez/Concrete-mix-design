"""Formatted terminal output."""

from calculations import units as U
from data import aci_tables as T

W = 64


def banner():
    print("=" * 52 + "\n       ACI CONCRETE MIX DESIGN CALCULATOR\n                 ACI PRC-211.1-22\n" + "=" * 52)


def head(t):
    print("\n" + "=" * W + f"\n  {t}\n" + "=" * W)


def table(headers, rows, aligns=None):
    aligns = aligns or ["<"] + [">"] * (len(headers) - 1)
    rows = [[str(c) for c in r] for r in rows]
    w = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = "  +" + "+".join("-" * (x + 2) for x in w) + "+"
    fmt = lambda r: "  | " + " | ".join(f"{c:{a}{x}}" for c, a, x in zip(r, aligns, w)) + " |"
    print(line); print(fmt(headers)); print(line)
    for r in rows:
        print(fmt(r))
    print(line)


def size_text(mm):
    inch, metric = f"{T.SIZE_LABEL_IN[mm]} in.", f"{mm:g} mm"
    return f"{inch} ({metric})" if U.label("length") == "in." else f"{metric} ({inch})"


def design_summary(r):
    i, e = r.inputs, r.inputs.exposure
    head("A. DESIGN SUMMARY")
    table(["Parameter", "Value"], [
        ["Specified strength f'c", U.fmt("stress", i.fc_mpa)],
        ["Required average strength f'cr", U.fmt("stress", r.fcr_mpa)],
        ["   basis", r.fcr_basis],
        ["Selected slump", U.fmt("length", i.slump_mm) + ("" if U.label("length") == "in." else
                                                          f" ({r.slump_in:.2f} in. used for Table 5.3.3)")],
        ["Nominal max. aggregate size", size_text(i.ca.nmas_mm)],
        ["Concrete type", "Air-entrained" if i.air_entrained else "Non-air-entrained"],
        ["Air content", f"{r.air_pct:.1f} %"],
        ["Exposure classes", f"{e.freeze}{'(plain)' if e.f3_plain else ''}, {e.sulfate}, {e.water}, {e.corrosion}"],
        ["w/cm from strength", f"{r.wcm_strength:.2f}"],
        ["w/cm maximum from exposure", "none" if r.exposure.max_wcm is None else f"{r.exposure.max_wcm:.2f}"],
        ["Selected w/cm", f"{r.wcm_selected:.2f}  ({r.wcm_source})"],
        ["Actual w/cm in mix", f"{r.wcm_actual:.3f}"],
        ["Paste volume (water + cementitious)", f"{r.paste_volume * 100:.1f} % of concrete volume"],
    ] + ([["Oven-dry density check", f"{r.density_check['status']}  (est. {U.fmt('uw', r.density_check['est_low'])} to "
                                     f"{U.fmt('uw', r.density_check['est_high'])}, required {U.fmt('uw', r.density_check['required'])})"]]
         if r.density_check else []), ["<", "<"])


def material_table(r):
    head(f"B. MATERIAL QUANTITIES (per {'m3' if U.label('vol') == 'm3' else 'yd3'}, design / SSD basis)")
    rows = [[k, U.num("conc", m, 2 if k == "Admixture" else None), U.num("absvol", r.volumes.get(k, 0))]
            for k, m in r.masses.items() if m > 0]
    rows.append(["Air", "-", U.num("absvol", r.volumes["Air"])])
    rows.append(["TOTAL", U.num("conc", sum(r.masses.values())), U.num("absvol", sum(r.volumes.values()), 3)])
    table(["Material", f"Quantity ({U.label('conc')})", f"Abs. volume ({U.label('absvol')})"], rows)
    print(f"  Cementitious total: {U.fmt('conc', r.cm)}   Fresh density: {U.fmt('conc', r.density['fresh'])}   "
          f"Air-free: {U.fmt('conc', r.density['air_free'])}")


def moisture_table(r):
    m = r.moisture
    head(f"C. MOISTURE CORRECTION (per unit volume, {U.label('conc')})")
    n = lambda x: U.num("conc", x)
    table(["Item", U.label("conc")], [
        ["Fine aggregate SSD weight", n(m["fa_ssd"])],
        ["Fine aggregate wet batch weight", n(m["fa_wet"])],
        ["Coarse aggregate SSD weight", n(m["ca_ssd"])],
        ["Coarse aggregate wet batch weight", n(m["ca_wet"])],
        ["Water contributed by aggregates (net)", n(m["free_total"])],
        ["   from fine / coarse", f"{n(m['fa_free'])} / {n(m['ca_free'])}"],
        ["Design mixing water", n(m["design_water"])],
        *([["Water contained in admixture (counted)", n(m["adm_water"])]] if m["adm_water"] > 0 else []),
        ["Additional water to be added", n(m["water_to_add"])],
    ])


def final_mix(r):
    head("D. FINAL MIX PROPORTION")
    cm, m = r.cm, r.moisture
    print(f"  Cementitious : Fine agg. : Coarse agg. (SSD, by mass) = 1 : {r.masses['Fine Aggregate']/cm:.2f} : "
          f"{r.masses['Coarse Aggregate']/cm:.2f}")
    print(f"  Wet batch basis                                        = 1 : {m['fa_wet']/cm:.2f} : {m['ca_wet']/cm:.2f}")
    print(f"  w/cm = {r.wcm_actual:.3f}    Design water = {U.fmt('conc', r.water)}    "
          f"Water to add = {U.fmt('conc', m['water_to_add'])}")
    print(f"\n  Total batch quantities for {U.fmt('vol', r.inputs.volume_m3)} ({U.label('mass')}):")
    table(["Material", f"Quantity ({U.label('mass')})"], [[k, U.num("mass", v)] for k, v in r.batch.items()])
    print("  (Aggregates 'wet' and 'Water to add' are the batching values; other rows are design values.)")


def warnings(r):
    if r.log.warnings or r.log.notes:
        head("WARNINGS AND NOTES")
        for w in r.log.warnings:
            print("  ! " + w)
        for n in r.log.notes:
            print("  - " + n)


def full_report(r):
    design_summary(r); material_table(r); moisture_table(r); final_mix(r); warnings(r)


def all_steps(r):
    head("CALCULATION STEPS")
    for s in r.log.steps:
        print(f"  {s.number:>2}. {s.title}\n      -> {s.result}")


def equations(r):
    head("EQUATIONS AND SUBSTITUTED VALUES")
    for s in r.log.steps:
        print(f"  {s.number:>2}. {s.title}\n      Equation : {s.equation}\n      Values   : {s.substitution}"
              f"\n      Result   : {s.result}\n")


def references(r):
    head("ACI PRC-211.1-22 REFERENCES (printed page numbers; PDF page = printed + 2)")
    for s in r.log.steps:
        print(f"  {s.number:>2}. {s.title}\n      {s.reference}")
    print("\n  Equations used: 4.7.8.1-4.7.8.5 and 5.3.9.1 (moisture), absolute volume method 4.7.7.")
    print("  Information outside ACI PRC-211.1-22: ACI 301-20 Table 4.2.1.1(b) and Sec. 4.2.2.6(a) "
          "(F3 / W2 extras); ASTM C127/C128/C29/C566 (aggregate tests); manufacturer data for admixtures.")


def trial_report(t):
    head("TRIAL BATCH ANALYSIS (ACI Sec. 5.3.10)")
    table(["Item", "Value"], [list(r) for r in t.rows], ["<", "<"])
    for w in t.log.warnings:
        print("  ! " + w)
    for n in t.log.notes:
        print("  - " + n)
    print("\n  ADJUSTED MIX PROPORTIONS FOR THE NEXT TRIAL BATCH")


