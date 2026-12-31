"""Recompute figures and metrics from immutable native samples."""
import csv
import json
from pathlib import Path
import sys
import tarfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import lfilter

JOINTS = {"r_hip_pitch": "Hip pitch", "r_knee": "Knee",
          "r_ank_pitch": "Ankle pitch", "r_sho_pitch": "Shoulder pitch"}
COLORS = {"MuJoCo": "#006a78", "Gazebo": "#c44919", "Ideal": "#544993"}
ROOT = Path(__file__).resolve().parent
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT/"raw"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT/"results"
OUT.mkdir(exist_ok=True, parents=True)


def rms(x):
    return np.sqrt(np.mean(x*x))


def predict(x, q0, dt):
    # Exact sampled continuous first order response to a staircase input.
    decay = np.exp(-7.5*dt)
    return lfilter([1-decay], [1, -decay], x, zi=[decay*q0])[0]


def fit(t, x, f):
    w = 2*np.pi*f
    return 2*np.mean((x-x.mean())*np.exp(-1j*w*t))


def step(t, x, y, baseline):
    final = y[t > 1.3].mean()
    size = final - baseline
    rise = (y-baseline)/size

    def crossing(level):
        k = np.flatnonzero(rise >= level)[0]
        return np.interp(level, rise[k-1:k+1], t[k-1:k+1])

    def settling(ref):
        outside = np.flatnonzero(abs(y-ref) > .05*.06)
        k = outside[-1]+1 if len(outside) else 0
        return t[k]*1000 if k < len(t) else np.nan

    return dict(ratio=size/.06, rise_ms=1000*(crossing(.9)-crossing(.1)),
                settle_final_ms=settling(final), settle_command_ms=settling(x[-1]),
                overshoot_pct=max(0, 100*(rise.max()-1)), error_rad=x[-1]-final,
                baseline_rad=baseline)


def save(name, rows):
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def evaluate(mode):
    path = RAW/mode
    c = np.load(path/"command.npz")
    names = list(c["names"])
    blocks = json.loads((path/"segments.json").read_text())
    traces, metrics, diagnostics = {}, [], []
    for engine in ("MuJoCo", "Gazebo"):
        with np.load(path/(engine.lower()+".npz")) as file:
            d = dict(file)
        repeat = 5 if engine == "MuJoCo" else 20
        dt = .02/repeat
        assert np.array_equal(c["command"].repeat(repeat, axis=0), d["target"])
        assert np.max(abs(c["issue"]-d["apply"])) < 1e-8
        assert np.max(abs(d["t"]-dt*np.arange(1,len(d["t"])+1))) < 1e-8
        assert np.max(abs(d["q"][0]-dt*d["dq"][0]-c["q0"])) < 1e-10
        if engine == "Gazebo":
            assert abs(d["base_error"]).max() < 1e-9
            feedback = np.vstack([c["q0"], d["q"][1::2][:-1]]).repeat(2, axis=0)
            assert abs(d["velocity_cmd"]-7.5*(d["target"]-feedback)).max() < 1e-9
        else:
            before = np.vstack([c["q0"], d["q"][:-1]])
            assert abs(d["effort"]-np.clip(21.1*(d["target"]-before), -5, 5)).max() < 1e-9
        for joint in JOINTS:
            j = names.index(joint)
            ref = predict(d["target"][:,j], c["q0"][j], dt)
            for block in blocks:
                kind, f = block["kind"], block["hz"]
                if kind != "replay" and block["joint"] != joint:
                    continue
                a, b = block["start"]*repeat, block["end"]*repeat
                start = block["start"]*.02
                sl = slice(a, b)
                t = d["t"][sl]-start
                x, y = (d[k][sl,j] for k in ("target", "q"))
                ideal = ref[sl]
                traces[joint, kind, f, engine] = (t, x, y, ideal)
                use = slice(100*repeat, None) if kind == "sine" else slice(None)
                row = dict(mode=mode, joint=joint, engine=engine, kind=kind, hz=f,
                           rmse_rad=rms((y-x)[use]), ideal_residual_rad=rms((y-ideal)[use]))
                if engine == "MuJoCo":
                    torque = d["effort"][sl,j][use]
                    row.update(peak_Nm=abs(torque).max(), saturation_pct=100*np.mean(abs(torque)>=5-1e-9))
                if kind == "step":
                    row.update(step(t, x, y, d["q"][a-10*repeat:a,j].mean()))
                    if engine == "Gazebo":
                        # Fit log error on the 10-90% interval, allowing an intercept.
                        err = x-y
                        band = (err > .006) & (err < .054)
                        row["tau_ms"] = -1000/np.polyfit(t[band], np.log(err[band]), 1)[0]
                elif kind == "sine":
                    # Fourier coefficient of the continuous zero-order held input.
                    u = fit(t[use][::repeat]-dt+.01, x[use][::repeat], f)*np.sinc(f*.02)
                    response = fit(t[use], y[use], f)/u
                    theory = 1/(1+2j*np.pi*f/7.5)
                    row.update(ratio=abs(response), lag_deg=-np.angle(response, deg=True),
                               ideal_ratio=abs(theory), ideal_lag_deg=-np.angle(theory, deg=True))
                else:
                    row.update(ratio=np.ptp(y)/np.ptp(x), range_rad=np.ptp(y),
                               target_range_rad=np.ptp(x))
                metrics.append(row)
            if mode == "gravity":
                load = d["gravity_bias"][0,j] if engine == "MuJoCo" else d["wrench"][999,j]
                diagnostics.append(dict(joint=joint, engine=engine, static_load_Nm=load))
    return metrics, traces, diagnostics


def archive():
    with tarfile.open(ROOT/"evidence/trials.tar.gz") as source:
        stream = source.extractfile("op3-stop6/forward-1/frames.jsonl")
        header = json.loads(next(stream))
        frames = [row for row in map(json.loads, stream) if row["action"] is not None]
    assert np.allclose(np.diff([r["t"] for r in frames]), .02)
    results = []
    for name in JOINTS:
        q = np.array([r["q"][header["policy_joints"].index(name)] for r in frames])
        u = np.array([r["targets"][header["controller_joints"].index(name)] for r in frames])
        # Historical q precedes each publication. Do not fit delays to this trace.
        y = predict(u[:-1], q[0], .02)
        actual, pred = q[100:250], y[99:249]
        results.append(dict(joint=name, measured_range_rad=np.ptp(actual),
                            predicted_range_rad=np.ptp(pred), residual_rad=rms(actual-pred),
                            relative_rms=rms(actual-pred)/np.std(actual)))
    return results


def plots(mode, rows, traces):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.labelcolor": "#263447", "text.color": "#162a3b"})
    fig, axes = plt.subplots(4, 2, figsize=(12, 9), sharex="col", width_ratios=[1, 1.65])
    for i, (joint, label) in enumerate(JOINTS.items()):
        for col, kind in enumerate(("step", "replay")):
            ax = axes[i, col]
            for engine in ("MuJoCo", "Gazebo"):
                t, x, y, ideal = traces[joint, kind, 0, engine]
                if engine == "MuJoCo":
                    ax.step(t-t[0], x, where="post", lw=1.25, color="#8793a1", label="Target")
                ax.plot(t, y, color=COLORS[engine], lw=1.8, label=engine)
            ax.plot(t, ideal, "--", color=COLORS["Ideal"], lw=1.05, label="First order")
            ax.set_xlim(0, .88 if col == 0 else t[-1])
            ax.grid(alpha=.18)
            if col == 0:
                ax.set_ylabel(label+" (rad)")
            if i == 3:
                ax.set_xlabel("Simulation time from input onset (s)")
    axes[0,0].set_title("0.06 rad step", loc="left")
    axes[0,1].set_title("Forward trial   /   all 20 targets", loc="left")
    title = "Zero gravity" if mode == "supported" else "Gravity load"
    fig.suptitle(title+"   ·   right-side joint tracking", x=.09, ha="left", weight="bold", fontsize=16)
    fig.legend(*axes[0,0].get_legend_handles_labels(), loc="upper right", ncol=4, frameon=False)
    fig.tight_layout(rect=(0,0,1,.95))
    fig.savefig(OUT/f"{mode}.png", dpi=155)
    plt.close(fig)
    if mode != "supported":
        return
    fig, axes = plt.subplots(2, 4, figsize=(13, 6), sharex=True, sharey="row")
    for i, (name, label) in enumerate(JOINTS.items()):
        for engine in ("MuJoCo", "Gazebo"):
            sel = [r for r in rows if r["joint"] == name and r["engine"] == engine and r["kind"] == "sine"]
            f = [r["hz"] for r in sel]
            for ax, key in zip(axes[:,i], ("ratio", "lag_deg")):
                ax.plot(f, [r[key] for r in sel], "o-", lw=2, ms=6, color=COLORS[engine], label=engine)
                if engine == "Gazebo":
                    ax.plot(f, [r["ideal_"+key] for r in sel], "--", color=COLORS["Ideal"],
                            lw=1.5, label="First order")
                ax.grid(alpha=.18)
                ax.set_xticks(f, [".5","1","2","3","4"])
        axes[0,i].set_title(label)
        axes[1,i].set_xlabel("Frequency (Hz)")
        axes[0,i].set_ylim(0, 1.25)
        axes[1,i].set_ylim(0, 120)
    axes[0,0].set_ylabel("Amplitude ratio")
    axes[1,0].set_ylabel("Phase lag (degrees)")
    fig.suptitle("Supported response   ·   50 Hz held inputs", x=.06, ha="left", weight="bold", fontsize=16)
    fig.legend(*axes[0,0].get_legend_handles_labels(), loc="upper right", ncol=3, frameon=False)
    fig.tight_layout(rect=(0,0,1,.92))
    fig.savefig(OUT/"frequency.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    summary = []
    for case in ("supported", "gravity"):
        rows, traces, loads = evaluate(case)
        plots(case, rows, traces)
        summary.extend(rows)
        if loads:
            save("loads.csv", loads)
    save("metrics.csv", summary)
    save("historical.csv", archive())
    print(len(summary), "metric rows, native input and actuation checks passed")
