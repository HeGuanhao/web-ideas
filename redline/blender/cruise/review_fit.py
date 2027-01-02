"""Collect B2 separately, leaving the original standing-to-seated audit intact."""
from pathlib import Path
import json,sys
from package import copy,check,read

HERE=Path(__file__).resolve().parent
# Previous frames under identical key and lighting have priority over the earlier studio.
TABLE=[
('road', '车窗', '搭门与握盘', '看肩线怎样过渡到两侧袖山，以及肩、肘、腕之间的距离。'),
('frame', '肩线', '胸廓与上臂', '握盘侧降低了大臂上缘的局部隆起，搭门侧将腋下的袖窿向上收。'),
('seam', '袖山', '搭门侧袖窿', '白色织带和接缝跟随同一块面料，贴着肩头转向大臂。'),
('palm', '手套', '掌背横弓', '观察指根错位、掌背横向弧度和拇指根部。掌心朝向车门，手腕仍由门沿承托。'),
('edge', '侧手', '从指侧看手掌', '观察掌背厚度和食指到小指的弧线。此处单独加了低位反光。'),
('wide', '车侧', '驾驶位远景', '用车门和挡风玻璃检查人物的整体比例。这里只装配了上半车。'),
('coach','半身','两侧肩臂','移开车身，观察大臂的轮廓与胸前衣片的衔接。'),
('sleeve','搭臂','搭门侧手臂','看搭门侧袖窿和上臂，承重点与初版相同。'),
('arms','握盘','握盘侧手臂','从另一侧检查肩、肘之间的轮廓和衣料。'),
('tap','搭腕','从手背看指节','这里是同一帧的静态手型，方便检查掌背和指根的体积。'),
('door','全身','驾驶位全身','第 49 帧的四肢位置沿用 B。头身尺度、坐垫、脚踏和轮圈保持不变。'),
('profile','正侧','正侧全身','从侧面确认肘部位置、骨盆、鞋跟与前掌支撑。')]
def publish(src,dst,preview=False):
    result={}
    pose=read(src/'film'/'door.json')['pose']
    for key,short,title,desc in TABLE:
        folder='project' if key in ('road','frame','seam','palm','edge','wide') else 'stand'
        meta=src/folder/(key+'.json')
        if not meta.is_file():
            if key=='edge' or preview:continue
            raise FileNotFoundError(meta)
        rec=read(meta)
        assert rec['frame']==49 and rec['pose']==pose
        check(meta.with_suffix('.png'),rec)
        path='refit/'+key+'.png'
        copy(meta.with_suffix('.png'),dst/path)
        before=None
        old=src/'previous'/(key+'.json')
        if not old.is_file():
            old=src.parent/'select'/('portrait/press' if folder=='project' else 'film')/(key+'.json')
        if old.is_file():
            a=read(old)
            assert a['pose']==pose and a['camera']==rec['camera'] and abs(a['azimuth']-rec['azimuth'])<.001
            assert abs(a['width']/a['height']-rec['width']/rec['height'])<.002
            for joint,ends in a['axes'].items():
                for p,q in zip(ends,rec['axes'][joint]):
                    assert abs((p[0]-.5)*a['width']/a['height']-(q[0]-.5)*rec['width']/rec['height'])<.00003
                    assert abs(p[1]-q[1])<.00001
            before='refit/previous/'+key+'.png' if old.parent.name=='previous' else 'color/'+key+'.png'
            check(old.with_suffix('.png'),a)
            copy(old.with_suffix('.png'),dst/before)
        result[key]=dict(label=short,title=title,note=desc,img=path,before=before,w=rec['width'],h=rec['height'])
    assert result
    folder=dst/'audit'/'refit'
    folder.mkdir(parents=True,exist_ok=True)
    for f in (src/'audit').glob('*.json'):
        audit=read(f)
        if isinstance(audit,dict):assert not audit.get('intersections') and not audit.get('hits')
        copy(f,folder/f.name)
    copy(HERE/'gallery'/'refit.html',dst/'refit.html')
    (dst/'refit-data.js').write_text('window.REFIT='+json.dumps(result,ensure_ascii=False)+';\n',encoding='utf8')
    print('B2',len(result),'registered views,',sum(v['before'] is not None for v in result.values()),'pairs',list(result),flush=True)
if __name__=='__main__':publish(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),'--preview' in sys.argv)
