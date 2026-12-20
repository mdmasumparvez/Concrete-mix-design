"""Dimensional inputs are entered in the chosen unit system and returned in SI."""

import report
from calculations import units as U
from calculations.exposure import CEMENT_TYPES
from data import aci_tables as T
from models import (Admixture, CoarseAggregate, ExposureSelection, FineAggregate, MixInputs, ProjectInfo, Scm)


class Back(Exception):
    pass


class Restart(Exception):
    pass


def _read(prompt):
    try:
        raw = input(prompt).strip()
    except EOFError:
        raise SystemExit("\nInput closed - exiting.")
    if raw.lower() in ("b", "back"):
        raise Back
    if raw.lower() in ("r", "restart"):
        raise Restart
    return raw


def ask_text(label, default=""):
    raw = _read(f"  {label}" + (f" [{default}]" if default else "") + ": ")
    return raw or default


def ask_float(label, lo=None, hi=None, default=None, kind=None):
    """lo, hi and default are in SI when `kind` is given (the user types the chosen unit)."""
    unit = f" ({U.label(kind)})" if kind else ""
    d = f" [{U.from_si(kind, default) if kind else default:g}]" if default is not None else ""
    while True:
        raw = _read(f"  {label}{unit}{d}: ")
        if raw == "" and default is not None:
            return float(default)
        try:
            v = float(raw)
        except ValueError:
            print("    ! Enter a number.")
            continue
        v_si = U.to_si(kind, v) if kind else v
        if (lo is not None and v_si < lo - 1e-9) or (hi is not None and v_si > hi + 1e-9):
            f = (lambda x: f"{U.from_si(kind, x):.4g}") if kind else (lambda x: f"{x:g}")
            print(f"    ! Value must be between {f(lo)} and {f(hi)}{' ' + U.label(kind) if kind else ''}.")
            continue
        return v_si


def ask_int(label, lo, hi):
    while True:
        v = ask_float(label, lo, hi)
        if v == int(v):
            return int(v)
        print("    ! Enter a whole number.")


def ask_choice(title, options, default=None):
    print(f"\n  {title}")
    for n, (_, text) in enumerate(options, 1):
        print(f"    {n}. {text}")
    while True:
        raw = _read("  Select" + (f" [{default}]" if default else "") + ": ")
        if raw == "" and default:
            raw = str(default)
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1][0]
        print("    ! Invalid selection.")


def ask_yes_no(label, default=False):
    while True:
        raw = _read(f"  {label} ({'Y/n' if default else 'y/N'}): ").lower()
        if raw == "":
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False


def _heading(t):
    print("\n" + "-" * 60 + f"\n  {t}\n" + "-" * 60)


def select_units():
    print("\n  B for Back | R for Restart Current Section")
    while True:
        try:
            U.set_system(ask_choice("Select unit system:", list(U.SYSTEM_TEXT.items()), default=1))
            return
        except Restart:
            print("  (restarting this section)")


def _scm(name, with_class=False):
    pct = ask_float(f"{name} (% of total cementitious, 0 if none)", 0, 99.9, 0)
    if pct == 0:
        return Scm()
    cls = ask_choice("Fly ash class (ASTM C618):", [("F", "Class F"), ("C", "Class C")]) if with_class else None
    return Scm(pct, ask_float(f"{name} specific gravity", 1.0, 4.0), cls)


# input sections
def sec_project(d):
    _heading("PROJECT INFORMATION (optional - press Enter to skip)")
    d["project"] = ProjectInfo(project=ask_text("Project name"), engineer=ask_text("Prepared by"))


def sec_concrete(d):
    _heading("A. CONCRETE REQUIREMENTS")
    d["fc"] = ask_float("Specified compressive strength f'c", 5, 120, kind="stress")
    d["method"] = ask_choice("Required average strength f'cr:", [
        ("user", "I know f'cr"), ("std_dev", "I have a standard deviation from >= 15 tests (Table 4.7.4.4)"),
        ("no_data", "No strength-test data (Table 4.7.4.1)")], default=3)
    d["fcr"] = d["sd"] = d["n"] = None
    if d["method"] == "user":
        d["fcr"] = ask_float("f'cr", 5, 150, kind="stress")
    elif d["method"] == "std_dev":
        d["sd"] = ask_float("Standard deviation s", 0.1, 15, kind="stress")
        d["n"] = ask_int("Number of tests", 15, 10000)
    d["slump"] = ask_float("Slump (Table 5.3.3 covers 1 to 7 in.)", 25, 180, kind="length")
    d["nmas"] = ask_choice("Nominal maximum aggregate size (ACI table sizes):",
                           [(k, report.size_text(k)) for k in T.SIZE_KEYS], default=3)
    d["ae"] = ask_yes_no("Air-entrained concrete?", False)


def sec_exposure(d):
    _heading("EXPOSURE CONDITIONS (ACI 318 / ACI 301 classes, Tables 4.7.3a-d)")
    fr = ask_choice("Freezing and thawing:", [("F0", "F0 - not exposed"), ("F1", "F1 - limited exposure"),
                    ("F2", "F2 - frequent, moist"), ("F3", "F3 - frequent, de-icing salts")])
    plain = ask_yes_no("Plain (unreinforced) concrete?", False) if fr == "F3" else False
    su = ask_choice("Sulfate exposure:", [("S0", "S0 - negligible"), ("S1", "S1 - moderate"),
                    ("S2", "S2 - severe"), ("S3", "S3 - very severe")])
    s3 = 1
    if su == "S3":
        s3 = ask_choice("Table 4.7.3a S3 option:", [(1, "Option 1 (w/cm 0.45, 4500 psi, Type V + pozzolan/slag)"),
                                                     (2, "Option 2 (w/cm 0.40, 5000 psi, Type V)")])
    wa = ask_choice("Water contact:", [("W0", "W0 - dry/no concern"), ("W1", "W1 - water, permeability not required"),
                    ("W2", "W2 - water, low permeability required")])
    co = ask_choice("Corrosion protection:", [("C0", "C0 - dry/protected"), ("C1", "C1 - moist, no external chlorides"),
                    ("C2", "C2 - external chlorides")])
    pre = ask_yes_no("Prestressed concrete?", False) if co != "C0" else False
    red = ask_yes_no("Reduce required air by 1.0 point (allowed when f'c >= 5000 psi, Table 4.7.3.1)?", False) \
        if fr in ("F1", "F2", "F3") and d["fc"] >= 34.4 else False
    d["exposure"] = ExposureSelection(fr, plain, su, s3, wa, co, pre, red)
    d["target_air"] = ask_float("Target total air content (%)", 1, 10) if d["ae"] and fr == "F0" else None


def sec_conditions(d):
    _heading("BATCH AND SITE CONDITIONS")
    d["vol"] = ask_float("Required concrete volume", 0.001, 10000, kind="vol")
    d["mincm"] = ask_float("Minimum cementitious content required by specification (0 if none)", 0, 1500, 0, "conc")
    d["temp"] = ask_float("Concrete temperature (Table 5.3.3.1 adjusts outside 20-25 C / 68-77 F)", -5, 50, kind="temp") \
        if ask_yes_no("Is the concrete temperature outside the standard 20-25 C (68-77 F) range?", False) else None
    d["less_workable"] = ask_yes_no("Less workable concrete, e.g. pavement (+10 % coarse aggregate, Table 5.3.6 note)?", False)
    d["dry_density"] = ask_float("Required oven-dry density", 1000, 6000, kind="uw") \
        if ask_yes_no("High-density concrete with a required oven-dry density (Appendix B)?", False) else None


def sec_cementitious(d):
    _heading("B. CEMENTITIOUS MATERIALS")
    d["ct"] = ask_choice("Cement type:", list(CEMENT_TYPES.items()), default=1)
    d["csg"] = ask_float("Cement specific gravity (3.15 typical for ASTM C150)", 2.5, 3.3, 3.15)
    d["fly"] = _scm("Fly ash", True)
    d["slag"] = _scm("GGBS / slag cement")
    d["sf"] = _scm("Silica fume")


def sec_fine(d):
    _heading("C. FINE AGGREGATE")
    d["fa"] = FineAggregate(ask_float("Specific gravity (SSD)", 2.0, 8.0), ask_float("Water absorption (%)", 0, 15),
                            ask_float("Total moisture content (% of oven-dry mass)", 0, 40),
                            ask_float("Fineness modulus", 1.5, 4.0), ask_yes_no("Manufactured (crushed) sand?", False))


def sec_coarse(d):
    _heading("D. COARSE AGGREGATE")
    print(f"  Nominal maximum size: {report.size_text(d['nmas'])} (selected earlier)")
    d["ca"] = CoarseAggregate(ask_float("Specific gravity (SSD)", 2.0, 8.0), ask_float("Water absorption (%)", 0, 15),
                              ask_float("Total moisture content (% of oven-dry mass)", 0, 40),
                              ask_float("Dry-rodded unit weight", 800, 4500, kind="uw"), d["nmas"],
                              ask_yes_no("Rounded (e.g. river gravel) coarse aggregate?", False))


def sec_admixture(d):
    _heading("E. ADMIXTURE (optional)")
    adm = Admixture()
    if ask_yes_no("Use a chemical admixture?", False):
        adm.name = ask_text("Admixture name/type")
        adm.sg = ask_float("Admixture specific gravity", 0.8, 2.0)
        adm.dosage_pct = ask_float("Dosage (% of cementitious mass)", 0, 10)
        adm.water_content_pct = ask_float("Water content of the admixture (% by mass, 0 if unknown)", 0, 100, 0)
        adm.water_basis = ask_choice("Water reduction to apply:", [
            ("none", "None (e.g. air-entraining, retarder)"),
            ("table_wra", "Normal WRA - Table 5.3.3.1 (-5 %)"),
            ("table_hrwra", "High-range WRA - Table 5.3.3.1 (-12 %)"),
            ("user", "Verified value from supplier/trial data")])
        if adm.water_basis == "user":
            adm.water_reduction_pct = ask_float("Verified water reduction (%)", 0, 40)
    d["adm"] = adm


def sec_curve(d):
    _heading("F. LABORATORY w/cm-STRENGTH CURVE (optional, Sec. 4.7.4.5)")
    d["curve"] = None
    if not ask_yes_no("Use your own trial-batch results instead of Table 5.3.4 (needed for f'cr beyond the table)?", False):
        return
    pts = []
    while True:
        w = ask_float(f"Result {len(pts) + 1}: w/cm", 0.2, 1.2)
        pts.append([w, ask_float(f"Result {len(pts) + 1}: 28-day average strength", 5, 150, kind="stress")])
        if len(pts) >= 3 and not ask_yes_no("Add another result?", False):
            break
    d["curve"] = pts


SECTIONS = (sec_project, sec_concrete, sec_exposure, sec_conditions, sec_cementitious, sec_fine, sec_coarse,
            sec_admixture, sec_curve)


def collect_inputs():
    d, i = {}, 0
    while i < len(SECTIONS):
        try:
            SECTIONS[i](d)
            i += 1
        except Back:
            if i == 0:
                print("  (already at the first section)")
            else:
                i -= 1
                print("  <- back")
        except Restart:
            print("  (restarting this section)")
    return MixInputs(d["fc"], d["method"], d["slump"], d["ae"], d["exposure"], d["vol"], d["ct"], d["csg"],
                     d["fa"], d["ca"], d["fcr"], d["sd"], d["n"], d["target_air"], d["mincm"], d["fly"], d["slag"],
                     d["sf"], d["adm"], d["temp"], d["less_workable"], d["dry_density"], d["curve"], d["project"])
