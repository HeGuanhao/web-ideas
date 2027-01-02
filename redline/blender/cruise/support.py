"""A small load-release experiment for the four seated chains.

A reduced model, not a full body simulation. Rest lengths and axes come from
Standing B. The driver actively supports most of the weight. Wrist and ankles
slide along known directions until meeting the leather, mat and pedal planes.
The other free DOF on each chain is elbow/knee swivel about its root-tip axis.
The steering hand stays planted throughout. Coordinates use mm and seconds.
"""
from anatomy import *
FPS=24
SUBSTEPS=10
FRAMES=37
START=61
G=9810.
LIFT=np.array([21.,0.,13.,9.])
ROTATE=np.radians([3.15,-4.55,-1.14,1.06])
# An unloaded foot retreats a little from its pedal. On return both the
# heel and the sole hit their stops at zero. The hand lifts straight up.
SLIDE=unit(np.array([[0.,0.,1.],[0.,0.,1.],[0.,.21,1.],[0.,.13,1.]]))
PADS=unit(np.array([[0.,0.,1.],[0.,0.,1.],[0.,np.cos(.435),np.sin(.435)],[0.,np.cos(.41),np.sin(.41)]]))
HOLD=np.array([.954,1.,.961,.946])
# Effective endpoint masses (test rig parameters, not human measurements).
MASS=np.array([1.1,.98,3.1,3.25])
OMEGA=np.array([12.,8.9,11.,12.1])
DAMPING=np.array([.85,.77,.96,.87])

def solve_chain(i,lift,phi):
    a,b,c,d=GOAL[i]
    end=c-SLIDE[i]*lift
    base=solve(a,end,b,BASE[i])[0]
    axis=unit(end-a)
    hinge=a+rot(axis,phi)@(base-a)
    return np.stack([a,hinge,end,end+(d-c)])

def release():
    dt=1./(SUBSTEPS*FPS)
    travel=LIFT.copy()
    rate=np.zeros(4)
    phi=ROTATE.copy()
    speed=np.zeros(4)
    grav0=np.array([np.cross(unit(c-a),b-a)[2] for a,b,c,d in GOAL])
    loads=np.zeros(4)
    frames=[]
    for it in range((FRAMES-1)*SUBSTEPS+1):
        p=np.array([solve_chain(i,travel[i],phi[i]) for i in range(4)])
        if it%SUBSTEPS==0:
            frames.append(dict(joints=p.copy(),lift=travel.copy(),turn=np.degrees(phi),force=loads.copy()))
        # Semi-implicit step of the unloaded wrist/ankles. Support reactions
        # are one-sided at the rest position. No bounce from leather or rubber.
        force=-MASS*(G*(1.-HOLD)*SLIDE[:,2]+15.2*rate+39.*travel)
        rate+=dt*force/MASS
        trial=travel+dt*rate
        stops=trial<=0.
        loads=np.where(stops,-MASS*rate/(dt*1000.),0.)
        rate[stops]=0.
        travel=np.maximum(0.,trial)
        for i,(a,b,c,_) in enumerate(p):
            # Project gravity onto the swivel tangent. Resting muscle torque
            # cancels static torque, not its change as a joint moves.
            tangent=np.cross(unit(c-a),b-a)
            inertia=MASS[i]*dot(tangent,tangent)
            torque=MASS[i]*G*(tangent[2]-grav0[i])
            alpha=torque/inertia-OMEGA[i]**2*phi[i]-2.*DAMPING[i]*OMEGA[i]*speed[i]
            speed[i]+=dt*alpha
            phi[i]+=dt*speed[i]
            # The resting elbow also has a unilateral stop at the rail.
            if i==0:
                new=solve_chain(i,travel[i],phi[i])
                if new[1,2]>GOAL[0,1,2]:
                    slope=np.cross(unit(new[2]-a),new[1]-a)[2]
                    phi[i]-=(new[1,2]-GOAL[0,1,2])/slope
                    speed[i]=max(speed[i],0.)
    return frames

def check_release(frames):
    q=np.stack([f['joints'] for f in frames])
    free=GOAL[None,:,2]-q[:,:,2]
    assert np.max(abs(free[:,1]))<1.e-7
    assert np.min(free[:,:,2])>=-1.e-7 and np.min(dot(free,PADS))>=-1.e-7
    assert np.max(q[:,0,1,2]-GOAL[0,1,2])<.002
    diff=length(np.diff(q,axis=2))-length(np.diff(BASE,axis=1))[None]
    assert np.max(abs(diff))<1.e-6
    err=length(q[-1]-GOAL).max()
    assert err<.025,err
    print('Release: end residual',round(err,5),'mm. Max bone length error',abs(diff).max())
if __name__=='__main__':
    fs=release()
    check_release(fs)
    for j,f in enumerate(fs):
        if j<10 or j%4==0:print(j+START,f['lift'].round(2),f['turn'].round(2))
