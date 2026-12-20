"""Browser interface for the ACI concrete mix design calculator.

Designed by Md Masum Parvez
"""
import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from calculations.adjustments import trial_batch_adjustment
from calculations.final_mix import design_mix
from models import (
    Admixture,
    CoarseAggregate,
    ExposureSelection,
    FineAggregate,
    MixInputs,
    ProjectInfo,
    Scm,
)
from models import InputError


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")
RESULTS = {}
RESULT_LOCK = threading.Lock()
MAX_RESULTS = 200   # the page recalculates as the user types, so old results are dropped


def store_result(result):
    result_id = uuid.uuid4().hex
    with RESULT_LOCK:
        RESULTS[result_id] = result
        while len(RESULTS) > MAX_RESULTS:
            del RESULTS[next(iter(RESULTS))]
    return result_id


def number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def integer(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def bool_value(value):
    return value is True or str(value).lower() in ("1", "true", "yes", "on")


def build_inputs(data):
    return MixInputs(
        fc_mpa=number(data.get("fc_mpa")),
        strength_method=data.get("strength_method", "no_data"),
        slump_mm=number(data.get("slump_mm")),
        air_entrained=bool_value(data.get("air_entrained")),
        exposure=ExposureSelection(
            freeze=data.get("freeze", "F0"),
            f3_plain=bool_value(data.get("f3_plain")),
            sulfate=data.get("sulfate", "S0"),
            s3_option=integer(data.get("s3_option"), 1),
            water=data.get("water", "W0"),
            corrosion=data.get("corrosion", "C0"),
            prestressed=bool_value(data.get("prestressed")),
            reduce_air_high_strength=bool_value(data.get("reduce_air_high_strength")),
        ),
        volume_m3=number(data.get("volume_m3")),
        cement_type=data.get("cement_type", "C150-I"),
        cement_sg=number(data.get("cement_sg"), 3.15),
        fa=FineAggregate(
            sg_ssd=number(data.get("fa_sg")),
            absorption_pct=number(data.get("fa_absorption")),
            moisture_pct=number(data.get("fa_moisture")),
            fineness_modulus=number(data.get("fineness_modulus")),
            manufactured=bool_value(data.get("fa_manufactured")),
        ),
        ca=CoarseAggregate(
            sg_ssd=number(data.get("ca_sg")),
            absorption_pct=number(data.get("ca_absorption")),
            moisture_pct=number(data.get("ca_moisture")),
            dry_rodded_kg_m3=number(data.get("dry_rodded")),
            nmas_mm=number(data.get("nmas_mm")),
            rounded=bool_value(data.get("ca_rounded")),
        ),
        fcr_user_mpa=number(data["fcr_mpa"]) if data.get("fcr_mpa") not in (None, "") else None,
        std_dev_mpa=number(data["std_dev_mpa"]) if data.get("std_dev_mpa") not in (None, "") else None,
        n_tests=integer(data["n_tests"]) if data.get("n_tests") not in (None, "") else None,
        target_air_pct=number(data["target_air_pct"]) if data.get("target_air_pct") not in (None, "") else None,
        min_cm_kg_m3=number(data.get("min_cm")),
        fly_ash=Scm(
            pct=number(data.get("fly_pct")),
            sg=number(data["fly_sg"]) if data.get("fly_sg") not in (None, "") else None,
            fly_ash_class=data.get("fly_class") if number(data.get("fly_pct")) > 0 else None,
        ),
        slag=Scm(pct=number(data.get("slag_pct")), sg=number(data["slag_sg"]) if data.get("slag_sg") not in (None, "") else None),
        silica_fume=Scm(pct=number(data.get("silica_pct")), sg=number(data["silica_sg"]) if data.get("silica_sg") not in (None, "") else None),
        admixture=Admixture(
            name=data.get("adm_name", ""),
            sg=number(data.get("adm_sg"), 1.0),
            dosage_pct=number(data.get("adm_dosage")),
            water_content_pct=number(data.get("adm_water_pct")),
            water_basis=data.get("adm_water_basis", "none"),
            water_reduction_pct=number(data.get("adm_reduction")),
        ),
        concrete_temp_c=number(data["temperature_c"]) if data.get("temperature_c") not in (None, "") else None,
        less_workable=bool_value(data.get("less_workable")),
        required_dry_density_kg_m3=number(data["dry_density"]) if data.get("dry_density") not in (None, "") else None,
        lab_curve=data.get("lab_curve") or None,
        project=ProjectInfo(project=data.get("project", ""), engineer=data.get("engineer", "")),
    )


def result_payload(result, result_id=None):
    return {
        "id": result_id,
        "project": {
            "project": result.inputs.project.project,
            "engineer": result.inputs.project.engineer,
        },
        "summary": {
            "fc": result.inputs.fc_mpa,
            "fcr": result.fcr_mpa,
            "fcr_basis": result.fcr_basis,
            "slump_mm": result.inputs.slump_mm,
            "nmas_mm": result.inputs.ca.nmas_mm,
            "air_pct": result.air_pct,
            "wcm_strength": result.wcm_strength,
            "wcm_selected": result.wcm_selected,
            "wcm_source": result.wcm_source,
            "wcm_actual": result.wcm_actual,
            "cementitious": result.cm,
            "paste_pct": result.paste_volume * 100,
            "fresh_density": result.density["fresh"],
            "air_free_density": result.density["air_free"],
        },
        "masses": {k: round(v, 3) for k, v in result.masses.items()},
        "volumes": {k: round(v, 6) for k, v in result.volumes.items()},
        "batch": {k: round(v, 3) for k, v in result.batch.items()},
        "moisture": {k: round(v, 3) if isinstance(v, (int, float)) else v for k, v in result.moisture.items()},
        "density_check": result.density_check,
        "warnings": result.log.warnings,
        "notes": result.log.notes,
        "steps": [
            {
                "number": s.number,
                "title": s.title,
                "equation": s.equation,
                "substitution": s.substitution,
                "result": s.result,
                "reference": s.reference,
            }
            for s in result.log.steps
        ],
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "ACI-Mix-Web/1.0"

    def do_HEAD(self):
        path = urlparse(self.path).path
        if path in ("", "/"):
            file_path = os.path.join(TEMPLATE_DIR, "index.html")
            try:
                size = os.path.getsize(file_path)
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(size))
            self.end_headers()
        else:
            self.send_error(404)

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, content_type):
        try:
            with open(path, "rb") as handle:
                body = handle.read()
        except (FileNotFoundError, OSError):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("", "/"):
            self.send_file(os.path.join(TEMPLATE_DIR, "index.html"), "text/html; charset=utf-8")
        elif path.startswith("/static/"):
            file_name = os.path.normpath(path[len("/static/"):]).replace("/", os.sep)
            file_path = os.path.join(STATIC_DIR, file_name)
            if os.path.commonpath([STATIC_DIR, file_path]) != STATIC_DIR:
                self.send_error(403)
                return
            content_type = "text/css" if file_name.endswith(".css") else "application/javascript"
            self.send_file(file_path, content_type)
        else:
            self.send_error(404)

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            length = integer(self.headers.get("Content-Length"), 0)
            data = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        except json.JSONDecodeError:
            self.send_json(400, {"errors": ["Invalid JSON request."]})
            return

        try:
            if path == "/api/design":
                result = design_mix(build_inputs(data))
                result_id = store_result(result)
                self.send_json(200, result_payload(result, result_id))
            elif path == "/api/trial":
                result_id = data.get("id")
                with RESULT_LOCK:
                    result = RESULTS.get(result_id)
                if result is None:
                    self.send_json(404, {"errors": ["The original mix design is no longer available. Run the design again."]})
                    return
                trial = trial_batch_adjustment(
                    result,
                    number(data.get("trial_volume_m3")),
                    number(data.get("water_batched_kg")),
                    number(data.get("density_kg_m3")),
                    number(data.get("air_pct")),
                    number(data.get("slump_mm")),
                    number(data["strength_mpa"]) if data.get("strength_mpa") not in (None, "") else None,
                )
                adjusted_id = store_result(trial.result)
                payload = result_payload(trial.result, adjusted_id)
                payload["trial"] = {
                    "relative_yield": round(trial.relative_yield, 4),
                    "water_old": trial.water_old,
                    "water_new": trial.water_new,
                    "cm_old": trial.cm_old,
                    "cm_new": trial.cm_new,
                    "rows": trial.rows,
                }
                payload["warnings"] = trial.log.warnings + payload["warnings"]
                payload["notes"] = trial.log.notes + payload["notes"]
                payload["steps"] = [
                    {"number": s.number, "title": s.title, "equation": s.equation,
                     "substitution": s.substitution, "result": s.result, "reference": s.reference}
                    for s in trial.log.steps
                ] + payload["steps"]
                self.send_json(200, payload)
            else:
                self.send_error(404)
        except InputError as exc:
            self.send_json(422, {"errors": exc.messages})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.send_json(400, {"errors": [str(exc)]})

    def log_message(self, format_string, *args):
        return

def run(host="127.0.0.1", port=8000):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"ACI Concrete Mix Design Web Calculator")
    print(f"Open http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
