"""Registration check between reopened Blender meshes and the GLB rig."""
from audit import *
def run(level):
    glb=GLB(level,False)
    captures=DIR/(level+'-reopen')
    stats={};meshmap={}
    frames=(131,61,89,167,178,202,213,252)
    for f in frames:
        samples=np.load(captures/(str(f)+'.npz'))
        errors={}
        for name in set(glb.mats.values()):
            if name.startswith('Auto_'):continue
            expected=glb.surface(name)
            p=world(expected.at(f))
            v=np.vstack([samples[key] for key in samples.files if glb.mats.get(key)==name])
            if f==131:
                if abs(len(p)-len(v)):print('Vertex count changed',name,len(p),len(v))
                if p.shape==v.shape and abs(p-v).max()<.00006:meshmap[name]=np.arange(len(v))
                else:meshmap[name]=cKDTree(p).query(v)[1]
            error=length(v-p[meshmap[name]])*1.e3
            errors[name]=[round(float(x),6) for x in np.percentile(error,[50,95,100])]
        stats[f]=errors
        print(f,'mm P95+max',[(k,errors[k][1:]) for k in sorted(errors,key=lambda k:errors[k][-1],reverse=True)[:4]])
    write(DIR/(level+'-blender.json'),stats,True)
    assert max(a[-1] for f in stats.values() for a in f.values())<.047
if __name__=='__main__':run(sys.argv[1])
