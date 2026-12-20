"""Input validation (values are SI). Returns (errors, warnings)."""
from calculations import units as U
from data import aci_tables as T


def validate_inputs(i):
    e, w = [], []

    def rng(name, v, lo, hi, warn_lo=None, warn_hi=None, kind=None):
        f = (lambda x: U.fmt(kind, x)) if kind else (lambda x: f"{x:g}")
        if v is None or v != v:
            e.append(f"{name}: a numeric value is required.")
        elif v < lo or v > hi:
            e.append(f"{name} = {f(v)} is outside the accepted range {f(lo)} to {f(hi)}.")
        elif (warn_lo is not None and v < warn_lo) or (warn_hi is not None and v > warn_hi):
            w.append(f"{name} = {f(v)} is unusual (typical {f(warn_lo)} to {f(warn_hi)}); please re-check.")

    rng("Specified strength f'c", i.fc_mpa, 5, 120, kind="stress")
    if i.strength_method == "user":
        rng("Required average strength f'cr", i.fcr_user_mpa, 5, 150, kind="stress")
        if i.fcr_user_mpa is not None and i.fcr_user_mpa <= i.fc_mpa:
            w.append("f'cr entered is not greater than f'c; ACI 4.7.4 requires f'cr to exceed f'c.")
    elif i.strength_method == "std_dev":
        rng("Standard deviation s", i.std_dev_mpa, 0.1, 15, kind="stress")
        if i.n_tests is None or i.n_tests < 15:
            e.append("Standard deviation needs at least 15 tests (Table 4.7.4.3); "
                     "choose 'no data' (Table 4.7.4.1) otherwise.")
    elif i.strength_method != "no_data":
        e.append("Unknown strength method.")

    rng("Slump", i.slump_mm, 25, 180, kind="length")
    if T.canonical_size(i.ca.nmas_mm) is None:
        e.append(f"Nominal maximum aggregate size {i.ca.nmas_mm} mm is not an ACI table size.")
    rng("Concrete volume", i.volume_m3, 0.001, 10000, kind="vol")
    rng("Minimum cementitious content", i.min_cm_kg_m3, 0, 1500, kind="conc")
    rng("Cement specific gravity", i.cement_sg, 2.5, 3.3, 3.0, 3.2)

    tot = 0.0
    for name, s, lo, hi in (("Fly ash", i.fly_ash, 1.5, 3.2), ("GGBS/slag", i.slag, 2.5, 3.3),
                            ("Silica fume", i.silica_fume, 1.9, 2.6)):
        if s.pct < 0 or s.pct >= 100:
            e.append(f"{name} percentage must be 0 to <100.")
        if s.pct > 0:
            if s.sg is None:
                e.append(f"{name}: specific gravity is required when percentage > 0.")
            elif s.sg < lo or s.sg > hi:
                e.append(f"{name} specific gravity {s.sg} is outside {lo}-{hi}.")
        tot += max(s.pct, 0)
    if tot >= 100:
        e.append("Total SCM percentage must be less than 100 (some portland cement is required).")
    if i.fly_ash.pct > 0 and i.fly_ash.fly_ash_class not in ("F", "C"):
        e.append("Fly ash class (F or C) is required when fly ash is used.")

    for tag, a in (("Fine aggregate", i.fa), ("Coarse aggregate", i.ca)):
        rng(f"{tag} specific gravity (SSD)", a.sg_ssd, 2.0, 8.0)
        if a.sg_ssd is not None and a.sg_ssd > 3.2:
            w.append(f"{tag} SG {a.sg_ssd} suggests high-density aggregate - see ACI PRC-211.1 Appendix B "
                     "and ACI 304.3R.")
        rng(f"{tag} absorption (%)", a.absorption_pct, 0, 15, warn_hi=6)
        rng(f"{tag} total moisture content (%)", a.moisture_pct, 0, 40)
        if a.moisture_pct < a.absorption_pct:
            w.append(f"{tag}: moisture content is below absorption (aggregate is below SSD); "
                     "extra water will be added (Sec. 4.7.8).")
    rng("Fineness modulus", i.fa.fineness_modulus, 1.5, 4.0, 2.2, 3.2)
    rng("Dry-rodded unit weight", i.ca.dry_rodded_kg_m3, 800, 4500, 1300, 1900, kind="uw")

    if i.concrete_temp_c is not None:
        rng("Concrete temperature", i.concrete_temp_c, -5, 50, kind="temp")
    if i.required_dry_density_kg_m3 is not None:
        rng("Required oven-dry density", i.required_dry_density_kg_m3, 1000, 6000, kind="uw")
    if i.lab_curve is not None:
        if len(i.lab_curve) < 3:
            e.append("Laboratory curve needs at least 3 results.")
        for wc, f in i.lab_curve:
            rng("Laboratory w/cm", wc, 0.2, 1.2)
            rng("Laboratory strength", f, 5, 150, kind="stress")

    ad = i.admixture
    if ad.dosage_pct < 0 or ad.dosage_pct > 10:
        e.append("Admixture dosage must be 0-10 % of cementitious mass.")
    elif ad.dosage_pct > 0:
        rng("Admixture specific gravity", ad.sg, 0.8, 2.0)
    if not 0 <= ad.water_content_pct <= 100:
        e.append("Admixture water content must be 0-100 % of admixture mass.")
    if ad.water_basis == "user" and not (0 <= ad.water_reduction_pct <= 40):
        e.append("Verified admixture water reduction must be 0-40 %.")
    return e, w
