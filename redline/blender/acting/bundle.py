"""Package only verified, local review media and reports; do not include
Blender caches, dependencies, old bind files or project sources in this ZIP.
"""
from pathlib import Path
import sys,zipfile,json,hashlib

INTRO="""REDLINE  /  B2    回眸
第三步  ·  驾驶坐姿的动作与形变检查

将整个压缩包解压到同一目录，双击 index.html。Chrome 和 Edge 均可离线播放。
直接看视频可打开 media/window.mp4。所有片段为无声动作检查，未加音乐或音效。

观看顺序
01   先看车窗主镜头。回眸前视线先移动，眼睛合上，脖子、胸廓和肩膀接着转。
02   切换到眼神与头颈，停在 F089 或 F202 检查眼睑，再点 F131 看原来的定姿。
03   切换到搭门手特写，选择任一落指，按左右方向键查看落下和抬起。
04   在车身侧面看手腕与门沿，在握盘侧看手臂和条纹，在全身台架看腿和踏板。
05   四镜同步可同时看车窗、表情、搭门手和全身。各机位均来自同一套动作。
点击「关节」可叠加骨骼投影。特写中的指节连线来自指根转轴与变形后手套截面的中心。
原始视频不带辅助线。台架的窄黑板取自车门外板，展示手指与车漆的相对位置。

操作
空格播放或暂停，左右方向键逐帧，Shift 加左右方向键跳 5 帧。
1 至 7 切换机位，G 显示关节，F 切换全屏。
在画面上滚轮放大，拖动画面，双击或按 Esc 复位。点击定帧后，可点图查看原始像素。
手机上横向滑动机位列表。若手机文件管理器禁止本地网页读取视频，可直接打开 media 文件夹。

动作范围
每个完整镜头从 Blender 第 61 帧至第 252 帧。共 192 帧，30 fps，6.4 秒。
F253 和 F061 重合，不重复编码。F131 回到已确认的第 49 帧坐姿。
F163  小指    F167  无名指    F173  中指    F178  食指
F196  中指    F202  无名指    F207  中指    F213  食指

文件
media/window.mp4       车窗主镜头
media/portrait.mp4     面部近景
media/tap.mp4          搭门手，内外双机位
media/side.mp4         车身侧面
media/rig.mp4          全身台架和踏板
media/wheel.mp4        握盘侧
media/all.mp4          四镜同步
media/turn-slow.mp4    仅前半段回眸，半速展示 F061 至 F131
stills                 Blender 高清定帧
reports/summary.json   两工程配准、眨眼、支撑和衣物检查。详细结果在同一文件夹。

范围
这是从高模工程离线渲出的动作样片。镜头可切换，当前包没有接入实时三维网页或桌面壁纸。
衣袖与颈部采用随姿态变化的校形。风吹头发、动态布料和完整车辆碰撞仍在后续流程。
两份可编辑的 Blender 高模工程保存在项目 redline/blender，独立于此审阅包。
"""

def checksum(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):h.update(chunk)
    return h.hexdigest()

def build(root):
    root=Path(root).resolve()
    info=json.loads((root/'reports/summary.json').read_text(encoding='utf8'))
    play=json.loads((root/'reports/playback.json').read_text(encoding='utf8'))
    assert len(play)==7 and all(p['frames']==192 for p in play.values())
    assert info['range']==[61,252] and info['fps']==30 and len(info['registered_cameras']['settings'])==7
    take=json.loads((root/'take.js').read_text(encoding='utf8').split('=',1)[1])
    guides=json.loads((root/'motion.js').read_text(encoding='utf8').split('=',1)[1])
    assert len(take['tracks'])==7 and len(take['photos'])==12 and len(take['impacts'])==8
    assert all(len(guides[t['id']])==192 for t in take['tracks'] if t['id']!='all')
    manual=root/'阅读说明.txt'
    manual.write_text(INTRO,encoding='utf-8-sig')
    keep={'index.html','player.js','style.css','take.js','motion.js','阅读说明.txt','media/turn-slow.mp4',
          'stills/b2-080.png','stills/b2-131.png'}
    for track in take['tracks']+take['photos']:
        keep.add(track.get('url',track.get('video')))
        keep.add(track['thumb'])
    keep.update('reports/'+s+'.json' for s in ['contacts-all','interfaces-all','window-test','full-test','window-polish','full-polish',
                                              'strain_0','strain_108','strain_109','strain_208','summary','playback'])
    directory=set(p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file())
    assert keep<=directory,keep-directory
    for name in sorted(keep):
        p=root/name
        assert p.is_file() and p.stat().st_size>100,name
        assert 'draft' not in name and 'test-' not in name
    digest=''.join(checksum(root/name)+'  '+name+'\n' for name in sorted(keep))
    (root/'sha256.txt').write_text(digest,encoding='utf8')
    keep.add('sha256.txt')
    archive=root.with_name(root.name+'.zip')
    draft=archive.with_suffix('.partial.zip')
    with zipfile.ZipFile(draft,'w') as z:
        for name in sorted(keep):
            method=zipfile.ZIP_STORED if name.endswith(('.mp4','.jpg','.png')) else zipfile.ZIP_DEFLATED
            z.write(root/name,arcname=name,compress_type=method)
    with zipfile.ZipFile(draft) as z:
        assert z.testzip() is None
        assert set(z.namelist())==keep
        for line in digest.splitlines():
            expected,name=line.split('  ',1)
            assert hashlib.sha256(z.read(name)).hexdigest()==expected,name
    draft.replace(archive)
    print('Verified',len(keep),'files',archive.name,round(archive.stat().st_size/1e6,2),'MB')
if __name__=='__main__':build(sys.argv[1])
