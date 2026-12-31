"""Verify fixture invariants and optionally compare an independent replication."""
from pathlib import Path
import sys
import numpy as np

root = Path(__file__).resolve().parent/"raw"
other = Path(sys.argv[1]) if len(sys.argv) > 1 else None
for mode in ("supported", "gravity"):
    directory = root/mode
    c = np.load(directory/"command.npz")
    if other:
        cmd = np.load(other/mode/"command.npz")
        assert all(np.array_equal(c[k], cmd[k]) for k in c.files)
        assert (directory/"segments.json").read_bytes() == (other/mode/"segments.json").read_bytes()
    assert not np.any(c["dq0"])
    assert c["gravity"] == (-9.8 if mode == "gravity" else 0)
    for engine in ("mujoco", "gazebo"):
        path = directory/(engine+".npz")
        with np.load(path) as f:
            d = dict(f)
        assert all(np.isfinite(a).all() for a in d.values())
        dt = d["t"][0]
        delta = np.diff(d["q"], axis=0, prepend=c["q0"][None,:])
        assert np.max(abs(delta-dt*d["dq"])) < 1e-10
        print(mode, engine, len(delta), "max apply offset (s)", abs(c["issue"]-d["apply"]).max())
        if engine == "gazebo":
            # Keep first-motion coupling in the raw data. Check whether a
            # commanded axis misses its own velocity setpoint under excitation.
            err = abs(d["dq"]-d["velocity_cmd"])
            driven = abs(d["target"]-c["q0"]) > 1e-9
            print("velocity residual >1e-6", (err>1e-6).sum(), "driven max", err[driven].max())
            assert err[driven].max() < 1e-6
            if mode == "gravity":
                j = [list(c["names"]).index(n) for n in
                     ("r_hip_pitch", "r_knee", "r_ank_pitch", "r_sho_pitch")]
                mismatch = max(abs(d["wrench"][999,j]-bias[j]))
                print("nominal gravity torque difference (Nm)", mismatch)
                assert mismatch < 1e-6
        else:
            bias = d["gravity_bias"][0]
            print("torque-limited samples by joint",
                  dict(zip(c["names"], (abs(d["effort"]) >= 5-1e-9).sum(axis=0).tolist())))
        if other:
            with np.load(other/mode/path.name) as f:
                errors = {k: np.max(abs(d[k]-f[k])) for k in d}
            print("replication maximum absolute differences", errors)
            assert max(errors.values()) < 1e-8
