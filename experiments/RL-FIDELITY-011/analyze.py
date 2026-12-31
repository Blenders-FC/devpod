"""Offline safety-gate analysis. Never starts either simulator."""
import sys
from pathlib import Path
import numpy as np
import mujoco as mj
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

p = Path(sys.argv[1])
names = (p/'input.txt').read_text().splitlines()[0].split()
g = np.fromfile(p/'gazebo.bin').reshape(-1,183)
x = np.fromfile(p/'motion.bin').reshape(-1,240)
a = np.load(p/'mj.npz')
s = a['state']
t = g[:,0]
b = x[:,41:54]
target,motor,visc,loss,bias,cmd = g[:,1:121].reshape(len(t),20,6).transpose(2,0,1)
q,v,w = g[:,121:181].reshape(len(t),20,3).transpose(2,0,1)
prev = np.vstack([target[0],q[:-1]])
oldv = np.vstack([np.zeros(20),v[:-1]])
assert np.allclose(t,.001*np.arange(1,len(t)+1)) and np.array_equal(x[:,0],t)
assert all(np.isfinite(r).all() for r in (x,g,s,a['contacts']))
assert np.array_equal(target,np.broadcast_to(target[0],q.shape))
assert np.allclose(motor,np.clip(21.1*(target-prev),-5,5)) and abs(motor).max()<=5
assert np.allclose(visc,-1.084*oldv) and np.allclose(bias,45*oldv)
assert np.allclose(loss,np.clip(-.09/.019*oldv,-.03,.03))
assert np.allclose(cmd,motor+visc+loss+bias)
assert np.allclose(q-prev,.001*v) and np.allclose(q,x[:,80::8]) and np.allclose(v,x[:,81::8])
m = mj.MjModel.from_xml_path(str(p/'reference.xml'))
d = mj.MjData(m)
idx = np.array([m.joint(n).id-1 for n in names])
assert np.allclose(s[0,8+idx],target[0]) and np.allclose(m.dof_armature[6:],.045)
k = names.index('r_knee')
j = idx[k]+6
tilt = 2*np.arcsin(np.linalg.norm(b[:,3:5],axis=1))
points = [r.split() for r in (p/'contacts.txt').read_text().splitlines()]
force = np.zeros((len(t),3))
for r in points:
    assert 'ground_plane' in r[1]
    col = 0 if 'l_ank_roll' in r[2] else 1 if 'r_ank_roll' in r[2] else 2
    force[round(float(r[0])*1000)-1,col] -= float(r[8])
i = np.where(force.sum(1)>0)[0][0]
print('height initial',s[0,3],'mass',m.body_mass.sum(),'contact',t[i])
print('vertical force, first impulse',force[i],.001*force[i].sum())
print('first other',t[np.where(force[:,2]>0)[0][0]],'unloaded ticks after contact',(force[i:,:2]<=0).sum(0))
print('motor, viscous, friction, bias, solver, speed peaks',
      *[abs(y).max() for y in (motor,visc,loss,bias,cmd,v)])
print('sat all, knee, first time',np.mean(abs(motor)==5),np.mean(abs(motor[:,k])==5),t[np.where(abs(motor[:,k])==5)[0][0]])
print('knee at limit',t[np.where(abs(q[:,k])>=2.82743)[0][0]])
print('terminal tilt, xyz, angular rate',tilt[-1],b[-1,:3],b[-1,10:])
print('peak base xy displacement',np.linalg.norm(b[:,:2],axis=1).max())
print('A 312ms and final z, tilt, knee, peak speed, peak motor',s[[78,-1],3],
      2*np.arcsin(np.linalg.norm(s[[78,-1],5:7],axis=1)),s[[78,-1],j+2],
      abs(s[:,34:54]).max(),abs(s[:,54:74]).max())
print('C 312ms',b[311,2],tilt[311],q[311,k])
print('A initial contact',a['contacts'][0,0])
print('C peak absolute joint speed jump at impact, right knee speed before after, next bias, projected wrench',
      abs(v[i]-oldv[i]).max(),oldv[i,k],v[i,k],bias[i+1,k],w[i,k])
# Use matched link model to estimate free-base energy and first impulse.
def load(z):
    d.qpos[:3] = b[z,:3]
    d.qpos[3:7] = b[z,[6,3,4,5]]
    d.qpos[7+idx] = q[z]
    d.qvel[:3] = b[z,7:10]
    rot = np.empty(9)
    mj.mju_quat2Mat(rot,d.qpos[3:7])
    d.qvel[3:6] = rot.reshape(3,3).T@b[z,10:13]
    d.qvel[6+idx] = v[z]
    mj.mj_forward(m,d)
    mj.mj_energyPos(m,d)
    mj.mj_energyVel(m,d)
    return d.energy.sum()

energy = np.array([load(z) for z in range(len(t))])
rotor = .5*.045*(v**2).sum(1)
work = np.cumsum(((q-prev)*motor).sum(1))
load(i)
dv = d.qvel.copy()
load(i-1)
dv -= d.qvel
momentum = np.empty(m.nv)
mj.mj_mulM(m,d,momentum,dv)
required = momentum+.001*d.qfrc_bias
required[6+idx] -= .001*(motor+visc+loss)[i]
external = np.zeros(m.nv)
for r in points:
    if float(r[0])==t[i]:
        body = m.body(r[2].split('::')[1]).id
        mj.mj_applyFT(m,d,-.001*np.array(r[6:],float),np.zeros(3),np.array(r[3:6],float),body,external)
print("max impulse residual link only, with rotors",abs(required-m.dof_armature*dv-external).max(),abs(required-external).max())
print("first loss of bilateral load after contact",t[i+np.where((force[i:,:2]<=0).any(1))[0][0]])
print("C peak right knee jump",abs(v[:,k]-oldv[:,k]).max(),"time",t[abs(v[:,k]-oldv[:,k]).argmax()])
print("A peak right knee jump",abs(np.diff(s[:,j+28])).max())
print("motor work at energy peak",work[energy.argmax()])
print('knee impulse contact, required with rotor, link only',external[j],required[j],required[j]-.045*dv[j])
print('energy jump total, rotor, link, motor work',*[np.diff(y)[i-1] for y in (energy,rotor,energy-rotor,work)])
print('max inferred energy increase and time',energy.max()-energy[0],t[energy.argmax()])
print('solver residual on right knee prior / impact / 40ms',(cmd-45*v-w)[[i-1,i,39],k])
print('peak force',force.sum(1).max(),'vertical impulses',force.sum(0)*.001)
fig,axes = plt.subplots(3,2,figsize=(11,8),sharex=True,layout='constrained')
def pair(ax,y,ref,label):
    ax.plot(s[:,0]*1000,ref,label='MuJoCo',color='#176ca4')
    ax.plot(t*1000,y,label='Gazebo reference',color='#c04922')
    ax.set_title(label)
pair(axes[0,0],b[:,2]*1000,s[:,3]*1000,'Base height (mm)')
pair(axes[0,1],tilt,2*np.arcsin(np.linalg.norm(s[:,5:7],axis=1)),'Base tilt (rad)')
pair(axes[1,0],q[:,k],s[:,j+2],'Right knee (rad)')
pair(axes[1,1],v[:,k],s[:,j+28],'Right knee speed (rad/s)')
axes[0,0].legend()
axes[1,0].axhline(target[0,k],color='gray',ls=':')
axes[2,0].plot(t*1000,force[:,:2].sum(1),label='Feet')
axes[2,0].plot(t*1000,force[:,2],label='Other links')
axes[2,0].set_title('Gazebo vertical ground reaction (N)')
axes[2,1].plot(t*1000,energy-energy[0],label='Including intended rotors')
axes[2,1].plot(t*1000,energy-energy[0]-rotor,label='Links only')
axes[2,1].plot(t*1000,work,label='Motor work')
axes[2,1].set_title('Gazebo inferred energy change and work (J)')
for ax in axes.flat:
    ax.axvline(t[i]*1000,color='gray',ls='--',lw=.9)
    ax.set_xlim(0,t[-1]*1000)
    ax.grid(alpha=.2)
for ax in axes[2]:
    ax.legend(fontsize=8)
    ax.set_xlabel('Simulation time (ms)')
fig.savefig(p/'contact.png',dpi=160)
