"""Run the TX supply load sweep and a powered copy of the d05 TX circuit."""
from pathlib import Path
import re
import subprocess
import tempfile
import sys

HERE = Path(__file__).resolve().parent
TX = HERE.parent / "stage_am_alt3_20261115/round2_20261116/netlists/d05.cir"
ENGINE = sys.argv[1] if len(sys.argv) > 1 else "ngspice"
module = (HERE / "tx_power.lib").read_text(encoding="ascii")

def run(deck, names):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "test.cir"
        path.write_text(deck, encoding="ascii")
        log = subprocess.run([ENGINE, "-b", path.name], cwd=folder,
                             capture_output=True, text=True, check=True)
        values = {}
        for name in names:
            match = re.search(rf"^{name}\s*=\s*([-+.\deE]+)", log.stdout, re.M)
            if not match:
                raise RuntimeError(log.stdout[-4000:] + log.stderr[-2000:])
            values[name] = float(match[1])
        return values

for voltage in (7.5, 9.0, 9.6):
    for load in (0.006, 0.030, 0.045):
        deck = f"""TX power DC check
{module}
Vbat vin 0 {voltage}
Xreg vin 0 out TX_POWER
Iload out 0 {load}
.control
op
let rail = v(out)
let power = -v(vin)*i(vbat)
print rail power
quit
.endc
.end
"""
        data = run(deck, ("rail", "power"))
        assert 4.75 <= data["rail"] <= 5.25
        assert abs(data["power"] - voltage * (load + 0.008)) < 1e-6
        print(voltage, load, data)

tx = TX.read_text(encoding="ascii").split(".control")[0]
for old, new in [
    ("VSUP vcc 0 PWL(0 0 1u 5)", module + "\nVbat vin 0 PWL(0 0 100u 9)\nXreg vin 0 rail TX_POWER\nVSUP rail vcc 0"),
    ("V5 V5 0 5", "V5 rail V5 0"),
]:
    assert tx.count(old) == 1
    tx = tx.replace(old, new)
result = run(tx + """
.control
save v(vin) v(rail) i(vbat) v(v1)
tran 1n 500u 300u 1n uic
let pin = -v(vin)*i(vbat)
meas tran p_avg AVG pin from=400u to=500u
meas tran v_min MIN v(rail) from=400u to=500u
meas tran v_max MAX v(rail) from=400u to=500u
meas tran bb_pp PP v(v1) from=400u to=500u
quit
.endc
.end
""", ("p_avg", "v_min", "v_max", "bb_pp"))
assert 4.75 <= result["v_min"] <= result["v_max"] <= 5.25
assert 0 < result["p_avg"] < 0.5
print("d05", result)
