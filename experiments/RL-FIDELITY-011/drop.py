"""Small bilateral touchdown. Run from workspace with the 010 bench on PYTHONPATH."""
import sys
import subprocess as sp
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import mujoco as mj
from bench import frozen, generate, scenarios
from foot_support import instrument_world

names, pose, _, _ = scenarios('smoke')
world = Path("src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/empty.sdf")


def reference():
    tree = ET.parse(frozen.EVIDENCE/'feet.xml')
    frozen.strip(tree, {'asset','camera','light','sensor'})
    for body in tree.iter('body'):
        for g in body.findall('geom'):
            if 'mesh' in g.attrib:
                body.remove(g)
    ET.SubElement(tree.find('worldbody'),'geom',name='floor',type='plane',
                  size='0 0 .01',contype='1',conaffinity='0')
    tree.find('option').set('gravity','0 0 -9.8')
    m = mj.MjModel.from_xml_string(ET.tostring(tree.getroot(),encoding='unicode'))
    m.opt.ccd_iterations = 10
    idx = np.array([m.joint(n).id-1 for n in names])
    assert np.array_equal(m.actuator_trnid[:,0],1+np.arange(20))
    d = mj.MjData(m)
    mj.mj_resetDataKeyframe(m,d,0)
    assert np.allclose(d.qpos[7+idx],pose) and not d.qvel.any()
    d.ctrl[idx] = pose
    mj.mj_forward(m,d)
    bottom = min(d.geom_xpos[i,2]-abs(d.geom_xmat[i,6:])@m.geom_size[i]
                 for i in range(m.ngeom) if m.geom_type[i]==mj.mjtGeom.mjGEOM_BOX)
    d.qpos[2] += .002-bottom
    return m,d,idx,tree


def run(path):
    path.mkdir(parents=True)
    m,d,idx,tree = reference()
    tree.write(path/'reference.xml')
    height = d.qpos[2]
    print('initial height',height)
    data = []
    points = []
    for _ in range(750):
        mj.mj_forward(m,d)
        for i,c in enumerate(d.contact):
            f = np.zeros(6)
            mj.mj_contactForce(m,d,i,f)
            points.append([d.time,*c.geom,*c.pos,*f])
        data.append([d.time,*d.qpos,*d.qvel,*d.actuator_force[idx],
                     *d.qfrc_passive[6+idx],*d.qfrc_constraint[6+idx],
                     *d.geom_xpos.flatten(),*d.geom_xmat.flatten()])
        mj.mj_step(m,d)
    np.savez_compressed(path/'mj.npz',state=data,contacts=points)
    generate(path,names,pose,-9.8,.001)
    model = ET.fromstring(sp.check_output(['gz','sdf','-p','fixture.urdf'],cwd=path)).find('model')
    frozen.strip(model,{'sensor','visual','plugin'})
    ET.SubElement(model,'pose').text = f'0 0 {height} 0 0 0'
    for plugin in ['Response','Monitor']:
        ET.SubElement(model,'plugin',filename='libresponse.so',name=plugin)
    sdf = ET.parse(instrument_world(world,path/'contact_world.sdf'))
    sdf.find('world/physics/real_time_factor').text='0'
    sdf.find('world').append(model)
    sdf.write(path/'fixture.sdf')
    np.savetxt(path/'input.txt',np.tile(pose,(150,1)),header=' '.join(names),comments='',fmt='%.17g')
    with (path/'run.log').open('w') as log:
        for cmd in [['gz','sdf','-k','fixture.sdf'],
                    ['gz','sim','-s','-r','-v','4','--iterations','3000','fixture.sdf']]:
            sp.run(cmd,cwd=path,stdout=log,stderr=sp.STDOUT,check=True,timeout=60)


if __name__=='__main__':
    run(Path(sys.argv[1]))
