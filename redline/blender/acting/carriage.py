"""One performance in world space. Shoulder sockets follow the rib cage while
the wrists stay registered to the wheel and sill. All distances are mm.
"""
from beats import *

def pose_at(t):
    # The road pose releases the bank of the head. A small dip accompanies
    # the first catch of the eyes, followed by a slower tilt and a settle.
    h=curve(t,.891,1.864,4.825,5.861,.289)
    tilt=curve(t,1.083,2.186,4.746,5.924,.188)
    neck=curve(t,.961,1.994,4.923,6.043,.204)
    ribs=curve(t,1.105,2.314,4.996,6.185,.157)
    hip=curve(t,1.184,2.305,5.072,6.264,.095)
    dip=curve(t,.837,1.193,1.214,1.895,.076)
    return_dip=curve(t,4.655,5.032,5.045,5.721,.092)
    settling=curve(t,1.392,1.785,1.807,2.299)
    listen=curve(t,2.395,3.218,4.117,4.996,.057)
    nod=curve(t,3.575,4.115,4.122,4.773,.25)
    # One slow intake as he turns forward, then a quieter second breath.
    # Clamp to exact zero for a registered photographic reference at f131.
    breath=.975*pulse(t,.642,.553)+.95*pulse(t,3.57,.766)+.54*pulse(t,5.887,.528)
    breath+=.975*pulse(t-PERIOD,.642,.553)+.54*pulse(t+PERIOD,5.887,.528)
    breath*=1.-curve(t,1.819,2.31,2.37,2.845)
    wake=1.-ribs
    shift=1.-hip
    head_yaw=31.8-25.85*(1.-h)+1.62*settling+.93*listen-.45*nod-.46*breath
    bank=11.2-9.47*(1.-tilt)-1.75*dip+1.09*listen+.38*breath-.69*return_dip
    pitch=1.28-2.455*(1.-h)+2.76*dip+2.19*return_dip-.754*listen+1.228*nod+.226*breath
    R=ROT.copy()
    R[1]=Z(-3.+1.064*shift)@Y(-1.6+.23*shift)@X(-24.+.93*shift+.139*breath)
    R[2]=Z(-10.5+4.35*wake-.45*listen)@Y(-2.5+1.136*wake+.249*listen)@X(-14.+1.17*wake+.39*breath+.25*listen)
    R[3]=Z(-15.+7.95*(1.-neck)-.55*listen)@Y(3.-2.72*(1.-neck)+.465*listen)@X(13.6-1.46*(1.-neck)+.83*dip+.759*return_dip+.52*nod+.11*breath)
    R[4]=Z(-head_yaw)@Y(bank)@X(pitch)
    nodes=[HIP]
    for a,b,r in zip(SPINE,SPINE[1:],R):nodes.append(nodes[-1]+r@(b-a))
    nodes=np.stack(nodes)
    trunk=nodes[2]
    mat=[matrix(r,a,b) for r,a,b in zip(R,SPINE,nodes)]
    # The collarbone glides. A planted elbow resists most of the change
    # in scapular height. The far shoulder has room to roll into the wheel.
    arms=GOAL[:2].copy()
    for i,(a,b,c,d) in enumerate(GOAL[:2]):
        delta=(R[2]@ROT[2].T-np.eye(3))@(a-TREE[2])+trunk-TREE[2]
        delta[2]*=.56
        if i==0:
            delta+=np.array([-.96*wake,-5.89*wake,-1.4*breath-1.84*listen])
            turn,off=wrist(t)
            C=turn@c+off
            A=a+delta
            # Elbow stays over its pad: choose the point on the intersection
            # of the two limb spheres lying at the padded height.
            z=b[2]-.86*handtime(t)+.36*wake-.15*breath
            u=unit(C[:2]-A[:2]); n=np.array([u[1],-u[0]])
            length_a,length_b=length(np.diff(ARM[:3],axis=0))
            ra2=length_a**2-(z-A[2])**2
            rb2=length_b**2-(z-C[2])**2
            dist=length(C[:2]-A[:2])
            run=(ra2-rb2+dist*dist)/(2.*dist)
            B=np.r_[A[:2]+run*u+np.sqrt(ra2-run*run)*n,z]
        else:
            delta+=np.array([2.38*wake,-2.81*wake,-2.38*breath-.68*listen])
            turn=np.eye(3);C=c;A=a+delta
            B,_=solve(A,c,b+np.array([-3.76*wake,-.75*wake,6.18*wake+2.67*breath+1.39*nod]),BASE[i])
        arms[i]=[A,B,C,C+turn@(d-c)]
        r=frame(BASE[i]);pose=frame(arms[i])
        mat.extend(matrix(pose[k]@r[k].T,BASE[i,k],arms[i,k]) for k in range(2))
        mat.append(matrix(turn@WRIST[i],BASE[i,2],C))
    return dict(nodes=nodes,rot=R,arms=arms,mat=np.stack(mat+list(TRANSFORMS[11:])),
                lean=shift,turn=wake,head=h,bank=bank,yaw=head_yaw,pitch=pitch,
                breathe=breath,hold=listen,nod=nod,dip=dip+return_dip)

def path():
    return [pose_at(t) for t in SECONDS]

if __name__=='__main__':
    states=path()
    def peak(q):return np.round([q.min(0),q.max(0)],3)
    print('registered',abs(states[STILL-FIRST]['mat']-TRANSFORMS).max())
    print('seam',abs(states[0]['mat']-states[-1]['mat']).max())
    q=np.stack([p['arms'] for p in states])
    print('anchors',peak(q[:,:,:3]-GOAL[:2,:3]))
    print('flex',peak(np.array([[angle(a) for a in f] for f in q])))
    assert np.allclose(states[STILL-FIRST]['mat'],TRANSFORMS,atol=1.e-5)
    assert np.allclose(states[0]['mat'],states[-1]['mat'],atol=.0001)
