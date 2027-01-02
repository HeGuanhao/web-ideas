"""Package the camera plates and unmodified 3D stills for offline inspection."""
from pathlib import Path
from base64 import b64encode
from argparse import ArgumentParser
import json
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT/'art'/'driver-v2'
PLATES = [
    ['脸型','平视脸型','同一帧、同一焦距，视线保持朝向车前。', [
        ('front','正面','FRONT'), ('turn','四分之三侧面','THREE QUARTER'), ('profile','侧面','PROFILE')]],
    ['肩胸','肩胸与腰线','正交相机，隐藏车身。第一张平视前方，后两张转向车窗。', [
        ('rest-body','正面平视','FRONT'), ('turn-body','转身','TURN'), ('side-body','侧面','PROFILE')]],
    ['坐姿','全身坐姿','保持手腕、方向盘和踏板的接触位置，隐藏支撑物便于看轮廓。', [
        ('seat-front','前方','FRONT'), ('seat','侧前方','SIDE'), ('back-body','肩背','BACK')]],
    ['车窗','车内偏头','Blender 渲染。保留完整车辆、镜框投影和车窗反光。', [
        ('studio','偏正面','CYCLES'), ('glass','车窗近景','CYCLES')]],
    ['驾驶位','上身与车门','观察肩膀、手臂和窗沿之间的关系。', [
        ('atwheel','车窗前侧','CYCLES'), ('coast','车门外侧','CYCLES')]],
    ['对照','与原画对照','左侧是设计参考，右侧是三维模型。两者采用各自的原始构图。', [
        ('reference','角色原画','CONCEPT'), ('atwheel','车内渲染','CYCLES')]],
    ['反面','反方向观察','另一侧的脸部轮廓，以及上身在转头前后的姿势。', [
        ('left','另一侧脸型','REVERSE'), ('front-body','正面转头','TURN'), ('rest-side','侧面平视','PROFILE')]]
]

def pack(plates, portraits, output, web=None):
    paths={'reference':ART/'REDLINE-V2-AtWheel.png'}
    groups=list(PLATES)
    if web is not None:
        paths['realtime']=web/'hero.png'
        paths['realtime-body']=web/'driver.png'
        groups.append(['网页','实时模型','浏览器内直接取帧，可在实时场景中拖动、缩放。',[
            ('realtime','回眸','WEBGL'),('realtime-body','车手','WEBGL')]])
    media={}
    for _,_,_,photos in groups:
        for key,*_ in photos:
            if key in media:continue
            path=paths.get(key,plates/(key+'.png'))
            if not path.exists():path=portraits/(key+'.png')
            payload=path.read_bytes()
            if not payload.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError(str(path))
            media[key]='data:image/png;base64,'+b64encode(payload).decode('ascii')
    mark=re.search(r'<svg class="brand".*?</svg>',(ROOT/'index.html').read_text('utf8'),re.S).group()
    html=(HERE/'review.html').read_text('utf8')
    html=html.replace('<!--brand-->',mark).replace('/*gallery*/null',json.dumps(groups,ensure_ascii=False))
    html=html.replace('/*pictures*/null',json.dumps(media,separators=(',',':')))
    if output.resolve() in (HERE/'review.html',ROOT/'index.html') or output.suffix!='.html':raise ValueError(str(output))
    output.parent.mkdir(parents=True,exist_ok=True)
    pending=output.with_suffix('.html.part')
    pending.write_bytes(html.encode('utf8'));pending.replace(output)
    print(output,len(media),'plates',output.stat().st_size,'bytes')

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    for name in ['plates','portraits','output']:args.add_argument(name,type=Path)
    args.add_argument('--web',type=Path)
    pack(**vars(args.parse_args()))
