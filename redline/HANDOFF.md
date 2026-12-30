# REDLINE 接手说明

## 复制给下一台机器上的助手

> 请在 GitHub 私有仓库 `HeGuanhao/web-ideas` 的 `redline/` 目录继续制作。先读 `redline/HANDOFF.md`，在浏览器查看 `index.html` 和 `review.html`，对照 `art/00-driver.png`、`art/01-redline.png` 和 `art/02-close-up.png`。这是一个红黑白、可转动和缩放的实时 3D 互动网页。保留白发黑框车手、黑色复古敞篷车与正常人车比例。不要做驾驶游戏、循环赛道或强制裸眼出屏。
>
> 我认可的是静态设计稿里的角色和车，当前网页里用代码拼出的角色还不满意。第一轮请在 Blender 里导入 `models/redline-blockout.glb` 作尺度和坐姿参照，新建独立角色，先做头部、肩颈、上半身和握方向盘的双手。提交正面、四分之三、侧面三张统一尺度的灰模试渲，加一张坐进车内的近景，和设定对比后再推进。别先花时间加碎片和特效。保留可编辑的 .blend 源文件，后面导出新 GLB，接回现有网页的整车、车手、内饰三个机位。旧文件保留作对照。Git 提交标题和正文使用中文。

## 换机第一步

```sh
git clone https://github.com/HeGuanhao/web-ideas.git
cd web-ideas/redline
```

使用有权访问私有仓库的 GitHub 账号。打开 [主页面](index.html) 和 [三视角校对页](review.html)，也可参考 [运行说明](README.md)。这两页直接使用目录内的 Three.js，浏览不依赖 Blender。请连同 `art/`、`src/`、`vendor/` 一起保留。

## 已有内容

| 资产 | 现状 |
| --- | --- |
| [人物造型](art/00-driver.png) 与 [驾驶位近景](art/02-close-up.png) | 静态设定。成人男性，白色侧分发束、粗黑方框透明眼镜、眼下痣、脸颊短线、红银耳环、黑色双白条夹克和红领扣。以这些图为准 |
| [全车](art/01-redline.png) 与 [车尾](art/03-departure.png) | 黑色老式敞篷车、细红腰线、镀铬、圆车灯、钢丝辐条轮、酒红座椅、木方向盘。保留车手坐低、眼睛在风挡上沿以下的关系 |
| [当前 v4](index.html) | 浏览器实时生成车、半身车手、灯光效果、地面倒影和立体字。支持拖动环视、滚轮或双指缩放、平移、时间线和三个机位。主画面由代码绘制，设计手记展示静态稿 |
| [校对工具](review.html) | 同步旋转三个视角，切换灰模、上色、线框，单独隐藏眼镜、头发和肩颈。当前读取程序角色 |
| [早期版本](archive/) | v1 是构图探索，v2 是递钥匙实验，v3 是点火及追车实验。保留作历史参考，后续沿 v4 推进 |

## 带进 Blender 的资产

在 Blender 使用文件菜单的导入功能，选择 glTF 2.0。先导入整车。两个文件里都有车手，若将单独角色再次导入同一场景，记得单独分组。

| 文件 | 用途 |
| --- | --- |
| [redline-blockout.glb](models/redline-blockout.glb) | 整车和就座车手，保留车身、四个车轮、车手层级。外包尺寸约为长 4.665 米、宽 1.950 米、高 1.314 米，包含保险杠、轮毂、车手等突出部分 |
| [driver-blockout.glb](models/driver-blockout.glb) | 独立半身，重置了头部转角和整体位置，适合正侧面对照。可分别隐藏 Pilot 下的 Jacket、Head，以及头部下的 Face、Eyeglasses、Swept hair |

这两个文件从网页几何导出，只提供静态三角网格、层级和近似的标准材质。原场景每单位一米，Three.js 中 Y 向上，车头朝 −Z。导入器会转换坐标轴。先核对整车长度，不要直接把头部局部毫米数值当成米。模型没有生产级布线、成品 UV、骨骼、权重、表情、动作或完整下半身。自定义反光、场景灯光、地面、机位和时间线留在网页代码里。

**尚无手工雕刻的 .blend 文件。** 两个 GLB 已通过 Three.js 回读和几何检查。交接时本机未装 Blender，尚未在 Blender 内做导入及试渲验证。

## 下一轮按这个顺序做

1. **角色灰模。** 正交正面、四分之三和侧面使用相同比例。先关掉头发、眼镜，比较颅顶、眉弓、眼窝、鼻尖、下颌转角和耳位。当前脸颊有水平折痕，下巴尖，颈肩衔接生硬。优先修轮廓和眼神。再打开黑框和头发，消除等距发片、镜框压眉和穿插。
2. **驾驶位关系。** 锁住车身和座椅尺寸，检查骨盆支撑、肩线、肘腕和手指环握。现有袖子、手套和立领仍是简化几何。放大人物时移动镜头，保持头身比。暂时只需做可见范围，若镜头会露出腿再补全。
3. **成品角色。** 造型确认后，整理眼口与关节布线、UV、烘焙与分色材质，做坐姿绑定和必要的眨眼、回头测试。分别检查中性光灰模、红色影棚灯光和浏览器中的效果。建议另存至 `blender/driver.blend`，导出到 `models/driver.glb`。
4. **内饰。** 目前有基础方向盘、简化圆表、座椅和风挡。细做木纹方向盘、金属辐板、刻度和指针、皮革缝线、挡把与门板。用内饰机位检查穿模和近景精度。
5. **网页接入。** v4 暂时没有 GLB 加载逻辑。用匹配版本的 GLTFLoader 替换程序角色，保留加载失败回退，主页面和校对页同时更新。若使用外部模型加载，请通过本地 HTTP 服务测试。验证手机、桌面和缩放极限。
6. **最后再做动作。** 参考里最吸引人的是物件突然慢下来后还能转动镜头看遮挡。可选少数有厚度、能折射的碎片和弯折的海报，沿可回放轨迹展开。构图要先服务于人和车。旧版追车、玻璃和广告牌效果没有通过，当前 v4 尚未实现这组道具。

## 从哪里改代码

| 路径 | 内容 |
| --- | --- |
| [src/main.js](src/main.js) | 机位、拖动与缩放、回放、设计手记。搜索 `RedlineCar` 和 `car.driver.head` 找到替换角色时需要适配的地方 |
| [src/driver.js](src/driver.js) · [src/portrait.js](src/portrait.js) | 肩颈、袖子、手套、头部、眼镜和发型的程序几何 |
| [src/roadster.js](src/roadster.js) | 车、车轮与基础内饰，末尾组装车手 |
| [src/studio.js](src/studio.js) · [src/set.js](src/set.js) | 材质、影棚、反光与字标 |
| [src/review.js](src/review.js) | 角色校对页。现在按子节点顺序开关部位，换模型后建议按节点名称寻找 |
| [src/cockpit.js](src/cockpit.js) · [src/objects.js](src/objects.js) | 预留入口。目前前者仅有注释，后者为空组 |
| [tools/export.mjs](tools/export.mjs) · [tools/check.mjs](tools/check.mjs) | 重新生成和检查参考 GLB。不要用原型导出脚本覆盖正式模型 |

可查阅 [Blender Studio 风格化角色工作流](https://studio.blender.org/training/stylized-character-workflow/) 和 [Blender glTF 2.0 导出说明](https://docs.blender.org/manual/en/4.2/addons/import_export/scene_gltf2.html)。
