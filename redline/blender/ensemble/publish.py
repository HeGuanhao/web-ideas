"""Copy verified photos straight from Cycles and tile them with FFmpeg.
The two confirmed sculpt .blend files and their approval records are read only.
"""
import argparse,hashlib,json,math,os,shutil,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BLEND=HERE.parent
MASTERS=BLEND.parent/'masters'
PROOFS=MASTERS/'previews'
STATIONS=[30,90,150,210,270,330]
def checksum(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(file):
    return json.loads(file.read_text('utf8'))
def check_base():
    for name in ('head','body'):
        record=read(MASTERS/(name+'-v2.lock.json'))
        assert record['status']=='approved'
        for src,sha in [('source','sha256'),('proof','proofSha256'),('detail','detailSha256')]:
            if src in record:assert record[sha]==checksum(MASTERS/record[src]),(name,src)
        assert all((MASTERS/r).exists() for r in record['references'])
        print('BASE',name,record['sha256'][:12],flush=True)
def proof(master,input,name):
    png=input/(name+'.png')
    m=read(input/(name+'.json'))
    assert master['meshTransforms']==m['geometry']
    assert master['sha256']==m['sha256'] and master['filename']==m['source']
    assert master['pose']==m['pose'] and master['frame']==m['frame']==131
    # The original high surface is used at level 0. This is the camera
    # render subdivision limit, independent of the glTF reduction.
    assert m['subdivision']>=0 and m['samples']>=24
    assert m['width']>=1900
    with png.open('rb') as f:
        header=f.read(24)
    assert header[:4]==b'\x89PNG' and struct.unpack('>II',header[16:])==(m['width'],m['height'])
    m['fileSha256']=checksum(png)
    return m
def output(master,src,relabel):
    png=PROOFS/(relabel+'.png')
    shutil.copyfile(src,png)
    master['file']='previews/'+png.name
    assert checksum(png)==master['fileSha256']
    return master
def sheet(ff,paths,save,width):
    args=[ff,'-y','-nostdin','-loglevel','error']
    for path in paths:args+=['-threads','1','-i',str(path)]
    graph=';'.join(f'[{i}:v]scale={width}:-2:flags=lanczos[x{i}]' for i in range(6))
    graph+=';[x0][x1][x2][x3][x4][x5]xstack=inputs=6:layout=0_0|w0_0|w0+w1_0|0_h0|w0_h0|w0+w1_h0'
    subprocess.run(args+['-filter_complex_threads','2','-filter_complex',graph,'-frames:v','1','-threads','2','-update','1',str(save)],check=True)
def publish(root,ff,kind):
    solo=kind=='car'
    locked=MASTERS/'ensemble-v2.lock.json'
    archived=read(locked) if locked.exists() else None
    if kind=='orbit' and archived:
        assert checksum(BLEND/archived['filename'])==archived['sha256']
        assert checksum(MASTERS/archived['proof'])==archived['proofSha256']
        assert all(checksum(MASTERS/m['file'])==m['fileSha256'] for m in archived['shots'])
        print('APPROVED',kind,archived['sha256'][:12])
        return
    source=root/('pure' if solo else 'final')
    code='roadster-v2' if solo else 'driver-v2-b2-roadster'
    meta=read(root/(code+'.json'))
    assert meta['status']=='review'
    if archived and not solo:assert archived['sha256']==meta['sha256']
    if archived and (MASTERS/(kind+'-v2.proof.json')).is_file():
        previous=read(MASTERS/(kind+'-v2.proof.json'))
        assert previous['sha256']==meta['sha256']
        assert checksum(MASTERS/previous['source'])==meta['sha256']
        assert checksum(MASTERS/previous['proof'])==previous['proofSha256']
        assert all(checksum(MASTERS/m['file'])==m['fileSha256'] for m in previous['shots'])
        print('PRESERVED',kind,previous['sha256'][:12])
        return
    asset=root/meta['filename']
    assert checksum(asset)==meta['sha256']
    setname='orbit' if solo else kind
    sequence=[setname+'-%03d'%a for a in STATIONS]
    records=[proof(meta,source,k) for k in sequence]
    assert [r['station'] for r in records]==STATIONS
    assert len({(r['height'],r['width'],r['lens'],r['location'][2],r['samples'],r['subdivision']) for r in records})==1
    pairs=list(zip(records,records[1:]+records[:1]))
    dist=[math.dist(a['location'],b['location']) for a,b in pairs]
    assert max(dist)-min(dist)<1e-5
    if solo:extras=['controls','cabinet']
    elif kind=='driver':extras=['focus']
    else:extras=[]
    for key in extras:records.append(proof(meta,source,key))
    target=BLEND/meta['filename']
    if not target.exists() or checksum(target)!=meta['sha256']:
        if target.exists() and not os.access(target,os.W_OK):raise ValueError('Locked asset')
        shutil.copyfile(asset,target)
    assert checksum(target)==meta['sha256']
    for item,key in zip(records,sequence+extras):
        id=key.replace('orbit-',kind+'-') if solo else key
        output(item,source/(key+'.png'),id)
    overview=PROOFS/(kind+'-six.png')
    sheet(ff,[MASTERS/r['file'] for r in records[:6]],overview,1104 if kind!='driver' else 1032)
    meta.update(source='../blender/'+meta['filename'],shots=records,proof='previews/'+overview.name,proofSha256=checksum(overview))
    if archived:
        meta.update(status='component' if solo else 'additional-views',parent=archived['sha256'])
    ext='proof' if archived else 'review'
    (MASTERS/(kind+'-v2.'+ext+'.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n','utf8')
    print('PUBLISHED',kind,meta['sha256'][:12],len(records),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('ffmpeg')
    parser.add_argument('sets',nargs='*')
    args=parser.parse_args()
    check_base()
    for key in args.sets:publish(args.folder,args.ffmpeg,key)
