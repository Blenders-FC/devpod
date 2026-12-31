"""Three-way comparison using the frozen 009 metric conventions."""
import csv
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"RL-FIDELITY-009"
RAW = Path(sys.argv[1]) if len(sys.argv)>1 else HERE/"raw"
OUT = Path(sys.argv[2]) if len(sys.argv)>2 else HERE/"results"
# The 009 module creates its plot destination on import.
sys.argv[:] = [sys.argv[0], str(RAW), str(OUT)]
sys.path.insert(0,str(OLD))
from analyze import fit, step, rms, plt, JOINTS

ENGINES = ("mujoco","gazebo","reference")
COLORS = ("#13578b","#b64b13","#098475")
LABELS = ("MuJoCo","Velocity","Experimental")


def table(file, rows):
    with (OUT/file).open("w",newline="") as f:
        fields = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def measure():
    traces, scores, balance = {}, {}, []
    for mode in ("supported","gravity","extra","half"):
        src = RAW/mode
        cmd = np.load(src/"command.npz")
        blocks = json.loads((src/"segments.json").read_text())
        for engine in (["reference"] if mode=="half" else ENGINES):
            path = OLD/"raw"/mode if mode in ("supported","gravity") and engine!="reference" else src
            with np.load(path/f"{engine}.npz") as raw:
                d = dict(raw)
            r = round(.02/d["t"][0])
            assert np.array_equal(d["target"],cmd["command"].repeat(r,axis=0))
            assert abs(cmd["issue"]-d["apply"]).max() < 1e-8
            assert all(np.isfinite(v).all() for v in d.values())
            if engine == "reference":
                # Independent post-step momentum balance, never controller feedback.
                accel = np.diff(d["dq"],axis=0,prepend=cmd["dq0"][None,:] if "dq0" in cmd
                                else np.zeros((1,20))) / d["t"][0]
                residual = d["motor"]+d["viscous"]+d["friction"]-.045*accel-d["wrench"]
                assert np.max(abs(residual)) < 1e-9
                balance.append(dict(mode=mode,steps=len(residual),peak_Nm=abs(residual).max(),
                                    rms_Nm=rms(residual)))
            for name in JOINTS:
                j = list(cmd["names"]).index(name)
                for b in blocks:
                    if b["joint"] and b["joint"]!=name:
                        continue
                    kind, hz = b["kind"], b["hz"]
                    a, z = b["start"]*r,b["end"]*r
                    t = d["t"][a:z]-.02*b["start"]
                    x, y = d["target"][a:z,j],d["q"][a:z,j]
                    key = (mode,engine,name,kind,hz)
                    traces[key] = (t,x,y)
                    use = slice(100*r,None) if hz else slice(None)
                    row = dict(mode=mode,engine=engine,joint=name,kind=kind,hz=hz,
                               rmse_rad=rms((y-x)[use]),range_rad=np.ptp(y[use]),
                               max_speed=abs(d["dq"][a:z,j][use]).max())
                    if engine!="gazebo":
                        force=d["motor" if engine=="reference" else "effort"][a:z,j][use]
                        row.update(peak_Nm=abs(force).max(),sat_pct=100*np.mean(abs(force)>=5-1e-9))
                    if kind=="step":
                        row.update(step(t,x,y,d["q"][a-10*r:a,j].mean()))
                    elif hz:
                        u=fit(t[use][::r]-.02/r+.01,x[use][::r],hz)*np.sinc(hz*.02)
                        h=fit(t[use],y[use],hz)/u
                        row.update(ratio=abs(h),lag_deg=-np.angle(h,deg=True))
                    else:
                        row.update(ratio=np.ptp(y)/np.ptp(x))
                    scores[key]=row
    table("balance.csv",balance)
    return scores,traces


def compare(scores,traces):
    tests,extra = [],[]
    for name in JOINTS:
        def get(engine,kind,hz=0,mode="supported"):
            return scores[mode,engine,name,kind,hz]
        def error(key,kind,hz=0,mode="supported",relative=False):
            a,c = (get(e,kind,hz,mode)[key] for e in ("mujoco","reference"))
            return abs(c-a) if not relative else 100*abs(c/a-1)
        checks = {}
        for mode in ("supported","gravity"):
            checks[mode+"_rise_pct"]=(error("rise_ms","step",mode=mode,relative=True),15)
            checks[mode+"_overshoot_pp"]=(error("overshoot_pct","step",mode=mode),5)
            checks[mode+"_replay_pct"]=(error("range_rad","replay",mode=mode,relative=True),15)
        checks["max_gain_error"]=(max(error("ratio","sine",f) for f in (.5,1,2)),.1)
        checks["max_lag_error_deg"]=(max(error("lag_deg","sine",f) for f in (.5,1,2)),10)
        checks["gravity_error_rad"]=(error("error_rad","step",mode="gravity"),.003)
        checks["max_motor_Nm"]=(max(row["peak_Nm"] for k,row in scores.items()
                                     if k[1:3]==("reference",name)),5)
        for metric,(v,lim) in checks.items():
            tests.append(dict(joint=name,metric=metric,value=v,limit=lim,
                              result="PASS" if v<=lim else "FAIL"))
        for kind in ("held","saturation"):
            series = [traces["extra",e,name,kind,0][2] for e in ENGINES]
            half = traces["half","reference",name,kind,0][2]
            a,b,c=series
            extra.append(dict(joint=name,kind=kind,velocity_vs_mj_rms=rms(b[3::4]-a),
                              experimental_vs_mj_rms=rms(c[3::4]-a),
                              timestep_rms=rms(half[1::2]-c),
                              timestep_peak=abs(half[1::2]-c).max()))
    table("acceptance.csv",tests)
    table("validation.csv",extra)
    print(len(tests),"checks, failures:",[t for t in tests if t["result"]!="PASS"])


def figures(scores,traces):
    plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"font.size":10})
    fig,axs=plt.subplots(2,4,figsize=(13,6),sharex=True,sharey="row")
    for i,(name,title) in enumerate(JOINTS.items()):
        axs[0,i].set_title(title)
        for engine,color,marker,label in zip(ENGINES,COLORS,("o","s","^"),LABELS):
            freqs=[.5,1,2,3,4]
            for ax,k in zip(axs[:,i],("ratio","lag_deg")):
                vals=[scores["supported",engine,name,"sine",f][k] for f in freqs]
                ax.plot(freqs,vals,marker=marker,color=color,label=label,
                        linestyle="--" if engine=="reference" else "-",lw=1.6,
                        markerfacecolor="white" if engine=="reference" else color)
                ax.set_xticks(freqs,[".5","1","2","3","4"])
                ax.grid(alpha=.15)
        axs[1,i].set_xlabel("Frequency (Hz)")
    axs[0,0].set_ylabel("Amplitude ratio")
    axs[1,0].set_ylabel("Lag (degrees)")
    def finish(fig,ax,file,title):
        fig.suptitle(title,x=.065,ha="left",weight="bold",fontsize=15)
        fig.legend(*ax.get_legend_handles_labels(),loc="upper right",ncol=4,frameon=False)
        fig.tight_layout(rect=(0,0,1,.94))
        fig.savefig(OUT/file,dpi=145)
        plt.close(fig)
    finish(fig,axs[0,0],"frequency.png","Fixed-base frequency response")
    for mode in ("supported","gravity","extra"):
        fig,axs=plt.subplots(4,2,figsize=(12,9),sharex="col",width_ratios=[1,1.5])
        kinds = ("saturation","held") if mode=="extra" else ("step","replay")
        for i,(name,title) in enumerate(JOINTS.items()):
            for col,kind in enumerate(kinds):
                ax=axs[i,col]
                for n,(e,color,label) in enumerate(zip(ENGINES,COLORS,LABELS)):
                    t,x,y=traces[mode,e,name,kind,0]
                    if n==0:
                        ax.step(t-t[0],x,where="post",color="#97a0ab",lw=1,label="Target")
                    ax.plot(t,y,color=color,lw=2 if n==0 else 1.5,
                            linestyle="--" if n==2 else "-",label=label)
                ax.set_xlim(0,.75 if kind=="step" else t[-1])
                ax.grid(alpha=.18)
                if not col:
                    ax.set_ylabel(title+" (rad)")
                if i==3:
                    ax.set_xlabel("Time since input onset (s)")
        axs[0,0].set_title("Torque limit challenge" if mode=="extra" else "0.06 rad step")
        axs[0,1].set_title("Held-out mixed frequencies" if mode=="extra" else "Walking target replay")
        finish(fig,axs[0,0],mode+".png",{"supported":"Zero gravity","gravity":"Gravity load",
                                         "extra":"Independent validation"}[mode])


if __name__=="__main__":
    scores,traces=measure()
    table("metrics.csv",scores.values())
    compare(scores,traces)
    figures(scores,traces)
