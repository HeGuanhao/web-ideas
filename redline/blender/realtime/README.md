# REDLINE · 第四步 / B2 人车低模与互动分镜

当前版本见 [2.0 互动网页与动态壁纸](scroll/README.md)。下文保留 B2 两套模型与 V4 六幕分镜的制作记录。

[六幕分镜图](../../art/storyboard/Storyboard.jpg)　·　[打开互动分镜](../../art/storyboard/REDLINE.html)　·　[人车六视图与细节](../../models/b2/Low.jpg)　·　[已定版高模](../../masters/index.html)

这一版供看构图、光影、转场和模型取舍。使用 Chrome 或 Edge 打开本地 HTML 即可。原网页、Windows 壁纸和 v1.0.0 下载包沿用原来的资源。

## 六幕 / 25.75 秒

分镜使用近景版低模拍摄的 12 张静帧、4 段无声动态镜头和画面内的实时交互。滚动或拖动时间线可以前后移动，空格连播，数字 1–6 选镜头。点右上角「自由取景」打开对应的 3D 机位。分镜页本身 6.86 MB，模型只在打开取景页时加载。

| 画面 | 镜头和光线 | 交互 |
| --- | --- | --- |
| [01 驶入](../../art/storyboard/frames/01.jpg) | 黑车进入朱红色片名，白色长条灯沿车身扫过 | 点击开关远光，滚动推近车头 |
| [02 破镜](../../art/storyboard/frames/02.jpg) | 低角度车头逼近，裂纹直接出现在屏幕平面 | 点击指定冲击点，重新打碎画面 |
| [03 回眸](../../art/storyboard/frames/03.jpg) | 暗红逆光，眼神先动，肩颈跟随 | 点击推近双眼，再点退回 |
| [04 指间](../../art/storyboard/frames/04.jpg) | 斜分屏并置敲门沿和握方向盘的手 | 点击重放落指 |
| [05 换挡](../../art/storyboard/frames/05.jpg) | 低调光扫过木饰面、镀铬仪表和控制件 | 点选仪表、挡杆、方向盘或踏板 |
| [06 驶离](../../art/storyboard/frames/06.jpg) | 切到车尾，尾灯拖出红色光轨 | 点击驶远，结尾可重播 |

## 实时模型

| 版本 | 取景页大小 | 绘制三角面 | 车手 / 车辆 | 源文件 |
| --- | ---: | ---: | ---: | --- |
| [轻量版](../../models/b2/Tour.html) | 6.19 MB | 228,139 | 114,067 / 114,072 | [GLB](../../models/b2/Redline-tour.glb) · [Blender](../../models/b2/Redline-tour.blend) |
| [近景版](../../models/b2/Detail.html) | 16.67 MB | 563,711 | 306,770 / 256,941 | [GLB](../../models/b2/Redline-detail.glb) · [Blender](../../models/b2/Redline-detail.blend) |

每份取景页都内嵌一套模型和播放代码，使用 WebGL 2。拖动环视、滚轮缩放、空格播放。W 看线框，H 隐藏界面，R 回到所选机位。轻量版适合看整车，近景版保留更多眼周、发束、手套和仪表细节。两个版本都保留第 61–252 帧的动作，30 帧/秒，共 6.4 秒。定版姿态在第 131 帧。

低模来自[人车高模](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-b2-roadster.blend)。脸部按原有拓扑环线减面，银发用原始梳理曲线采样出发片，车轮与部分装饰件共享几何。两套资产都转移了 31 根骨骼和 203 个校正形态通道。低模用于回放和编辑，动作中的布料形变已烘入，改动原始控制器或重算布料应回到高模。取景页另有棚灯、着色与后期，第三方 GLB 查看器提供的灯光会不同。

[核对记录](../../models/b2/manifest.json)包含定版源摘要、文件校验值、24 个采样帧的几何误差、两轮指尖落点、Blender 重开对照以及本机帧间隔。两份 GLB 均通过 glTF Validator。性能数据来自本机桌面浏览器，手机仅做布局和触控模拟。

## 重新打包

查看交付件无需安装依赖。要改动镜头或界面，在本目录使用 Node.js 20+、Python 3.11+。以下命令把新文件写到 `redline/dist/REDLINE-V4-Storyboard` 和 `redline/dist/REDLINE-V4-Low`，保留项目里的原件。

```sh
npm install
python -m pip install numpy fonttools brotli
python rebuild.py
```

- 默认读取分镜内嵌的镜头素材，重新打包版式和交互，复用两份取景页。修改文字、布局或玻璃效果时无需重新渲染。
- `python rebuild.py --models` 还会从标准 GLB 和 [机位文件](viewer/cameras.json) 重新打包两个独立取景页。
- `--prints` 输出六张 1920 × 1080 关键帧和分镜总图。`--check` 复核点击、滚动、触屏、键盘和完整连播。这两项需要本地 Chrome。
- `--reshoot` 使用 [拍摄脚本](story/plates.js) 重拍静帧和动画，包含 `--models`。需要 Chrome、WebGL 2 以及可编码 H.264 的 FFmpeg，允许用环境变量 `FFMPEG` 指定程序。

[分镜时长与机位](viewer/cuts.js) · [交互时间线](story/film.js) · [碎屏](story/fracture.js) · [灯光](viewer/stage.js) · [蒙皮与形态转移](retarget.py) · [车辆减面](coachwork.py) · [GLB 组装](edition.py) · [采样核对](audit.py)

字体许可随分镜内嵌，Three.js 许可随两份取景页内嵌。车内饰和衣料用到的纹理见[素材说明](../../textures/README.md)。
