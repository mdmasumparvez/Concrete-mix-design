"""ACI PRC-211.1-22 concrete mix design calculator."""
import sys

import cli
import report
import report_pdf
from calculations.adjustments import trial_batch_adjustment
from calculations.final_mix import design_mix
from models import InputError

MENU = ("1. Start New Mix Design", "2. Show Calculation Details",
        "3. Trial Batch Adjustment", "4. Exit")


def details_menu(r):
    while True:
        print("\n  CALCULATION DETAILS\n    1. Show all calculation steps\n    2. Show equations and substituted values"
              "\n    3. Show ACI reference sections and tables\n    4. Show material quantities"
              "\n    5. Show moisture correction\n    6. Exit to main menu")
        c = input("  Select Option: ").strip()
        if c == "1": report.all_steps(r)
        elif c == "2": report.equations(r)
        elif c == "3": report.references(r)
        elif c == "4": report.material_table(r); report.final_mix(r)
        elif c == "5": report.moisture_table(r)
        elif c == "6": return
        else: print("  Invalid option.")


def save_pdf(make, *args):
    try:
        print(f"\n  PDF report saved: {make(*args)}")
    except ImportError:
        print("\n  PDF report skipped: install reportlab  ->  pip install reportlab")


def run_design(inp, last_menu=True):
    """Design, print, and save a PDF report. Returns the MixResult."""
    r = design_mix(inp)
    report.full_report(r)
    save_pdf(report_pdf.generate_pdf, r)
    return r


def trial_flow(last):
    while True:
        try:
            r = last
            V = cli.ask_float("Trial batch size (designed volume)", 0.0001, 10, kind="vol")
            default_w = r.moisture["water_to_add"] * V
            w = cli.ask_float("Total water actually added to the trial batch (incl. any extra)", 0.001, 1e5,
                              default_w, "mass")
            dens = cli.ask_float("Measured fresh density", 1000, 6500, kind="uw")
            air = cli.ask_float("Measured air content (%)", 0, 15)
            slump = cli.ask_float("Measured slump", 0, 300, kind="length")
            st = cli.ask_float("Measured 28-day strength of the trial batch (0 if not yet known)", 0, 150, 0, "stress")
            t = trial_batch_adjustment(r, V, w, dens, air, slump, st or None)
            report.trial_report(t)
            report.full_report(t.result)
            save_pdf(report_pdf.generate_trial_pdf, t)
            return t.result
        except cli.Restart:
            print("  (restarting this section)")


def need(last):
    if last is None:
        print("\n  No mix design yet - run option 1 first.")
    return last is not None


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    last = None
    while True:
        report.banner()
        print("\n  " + "\n  ".join(MENU) + "\n")
        try:
            c = input("  Select Option: ").strip()
        except EOFError:
            return
        try:
            if c == "1":
                cli.select_units()
                last = run_design(cli.collect_inputs())
                details_menu(last)
            elif c == "2" and need(last):
                details_menu(last)
            elif c == "3" and need(last):
                last = trial_flow(last)
            elif c == "4":
                print("\n  Goodbye.")
                return
            elif c not in ("2", "3"):
                print("\n  Invalid option.")
        except InputError as e:
            print("\n  DESIGN NOT POSSIBLE:")
            for m in e.messages:
                print("   * " + m)
        except cli.Back:
            print("\n  Returning to main menu.")
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"\n  Could not complete the request: {e}")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n  Goodbye.")
