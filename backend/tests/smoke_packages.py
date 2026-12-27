"""Manual smoke test on real packages (needs the internet; not collected by pytest).

    python tests/smoke_packages.py
Each sample line ending in `# !` is known to break or warn; the script lists the misses.
"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("GEMINI_API_KEY", "unused")
os.environ.setdefault("JWT_SECRET_KEY", "unused")

from services.migration.report_builder import build_report  # noqa: E402

SAMPLES = {
    ("flask", "2.2.5", "3.0.0"): """
from flask import Flask, jsonify
from flask import escape  # !
from flask import Markup  # !
from flask.json import JSONEncoder  # !
app = Flask(__name__)

@app.before_first_request  # !
def setup():
    pass

@app.route("/")
def home():
    return jsonify(a=escape("x"))  # !

print(app.env)  # !
app.json_encoder = JSONEncoder  # !
""",
    ("pydantic", "1.10.13", "2.5.0"): """
from pydantic import BaseModel, BaseSettings, Field, constr, validator, parse_obj_as  # !

class User(BaseModel):
    name: str = Field(..., regex="a+")  # !
    code: constr(regex="b+")  # !

    @validator("name")  # !
    def check(cls, value):
        return value

class Config(BaseSettings):  # !
    debug: bool = False

user = User(name="a", code="b")
user.dict()  # !
user.json()  # !
User.parse_obj({})  # !
parse_obj_as(int, "1")  # !
""",
    ("numpy", "1.24.4", "2.0.0"): """
import numpy as np

a = np.array([1.0, 2.0])
x = np.float_(1)  # !
y = np.NaN  # !
np.cumproduct(a)  # !
np.product(a)  # !
np.asfarray(a)  # !
np.round_(a)  # !
np.alltrue(a)  # !
np.in1d(a, a)  # !
np.trapz(a)  # !
a.ptp()  # !
np.mean(a)
a.reshape(2, 1)
""",
}

for (package, current, target), source in SAMPLES.items():
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "app.py"), "w", encoding="utf-8") as handle:
            handle.write(source.lstrip("\n"))
        started = time.time()
        report = build_report(folder, package, current, target, use_llm=False)
    print(f"\n=== {package} {current} -> {target} ({time.time() - started:.1f}s)")
    flagged = {}
    for rule in report["rules"]:
        for item in rule["occurrences"]:
            flagged.setdefault(item["line"], []).append((rule["status"], rule["symbol"]))
    for number, line in enumerate(source.lstrip("\n").splitlines(), 1):
        expected = line.endswith("# !")
        found = [f"{status} {symbol}" for status, symbol in flagged.get(number, [])
                 if status not in ("supported", "unverified")]
        unsure = [symbol for status, symbol in flagged.get(number, []) if status == "unverified"]
        if found:
            print(f"  L{number} {'FOUND ' if expected else 'EXTRA '} {found}")
        elif expected:
            print(f"  L{number} MISSED ({'unverified ' + str(unsure) if unsure else 'not listed'}) {line}")
    for warning in report["warnings"]:
        print("  warning:", warning[:160])
