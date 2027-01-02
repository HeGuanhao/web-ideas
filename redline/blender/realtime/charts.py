"""Use the settled pattern grain for cloth. Cut new glove UVs at changes in
curvature. The high model's portrait chart is inherited by the adaptive cage.
"""
from common import *
import xatlas
def glove(i):
    d=cage(i)
    a=xatlas.Atlas()
    a.add_mesh(d['p'],d['t'].astype('I'),d['n'])
    opt=xatlas.PackOptions()
    opt.padding=5;opt.resolution=1024
    opt.rotate_charts=True;opt.bilinear=True
    chart=xatlas.ChartOptions()
    chart.max_iterations=3
    chart.normal_deviation_weight=2.1
    chart.roundness_weight=.085
    a.generate(chart,opt)
    j,t,uv=a[0];j=j.astype('i');t=t.astype('i')
    assert len(t)==len(d['t']) and np.all(j[t]==d['t'])
    assert np.isfinite(uv).all() and np.min(uv)>=0 and np.max(uv)<=1.
    # Preserve true texel density for directional leather grain.
    s=uv*[a.width,a.height]/a.texels_per_unit
    print(i,a.width,a.height,a.chart_count,'islands',a.utilization,'efficiency',len(j),'corners',flush=True)
    save(UV/f'{i}.npz',j=j,t=t,uv=uv,grain=s/148.)

def inspect(i):
    d=cage(i)
    t=d['t'];p=d['p']
    if i in (208,242):
        table=np.load(UV/f'{i}.npz')
        uv=table['grain'];t=table['t'];p=p[table['j']]
    elif 'uv' in d:uv=d['uv']
    else:return
    a,b,c=p[t].transpose(1,0,2)
    area=.5*length(np.cross(b-a,c-a))
    a,b,c=uv[t].transpose(1,0,2)
    det=(b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0]
    valid=area>1.e-6
    stats=dict(n=int(len(area)),degenerate=int(np.sum(abs(det)<1.e-11)),square_mm=round(float(area.sum()),2),
               cycles_per_m=np.percentile(1000.*np.sqrt(.5*abs(det[valid])/area[valid]),[2,50,98]).round(3).tolist())
    if i==0:assert np.min(det)>0
    if i in (108,109,110,113,123,126,208,242,167):assert stats['degenerate']==0
    return stats

if __name__=='__main__':
    for i in [208,242]:glove(i)
    stats={i:inspect(i) for i in list_cages()}
    write(RT/'uv-check.json',{k:v for k,v in stats.items() if v},True)
