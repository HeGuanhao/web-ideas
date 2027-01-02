# REDLINE · Blender 车手工程

**2.0**　[当前网页与动态壁纸](realtime/scroll/README.md) · [下载六份源工程](../masters/README.md) · [各阶段定版图](../masters/index.html)

先看 [头模、全身 B](figure/README.md)、[坐姿绑定](cruise/README.md)和[驾驶动作](acting/README.md)。车手和车的合模以第 131 帧为准。网页中的手动挡和踏板动作在 B2 骨架上实时解算。

[轻量版工程](../models/b2/Redline-tour.blend) 与 [近景版工程](../models/b2/Redline-detail.blend) 可直接打开。查看[低模制作说明](realtime/README.md)。

## 1.0 历史工程

[单手搭门彩色工程](driver-live.blend)　·　[彩色试渲](review/index.html#live)　·　[双手握盘灰模](driver.blend)　·　[互动网页](../index.html)

[![戴黑框眼镜的车手，单手搭门，右手扶着木方向盘](review/live/poster-12.webp)](review/live/poster-12.webp)

两个工程均用 Blender 5.3.1 制作，可以直接打开。先读工程文本编辑器里的中文说明。彩色工程默认显示实体着色，按数字键盘 0 切换摄影机，按 F12 看 Cycles 灯光与材质，空格播放。

## 校对与取景

[审看页](review/index.html) 使用实际相机试渲的本地图片。1–4 分别为三视图、环视、驾驶位和细节，5 切到 18 张新版彩色试渲。R 对照设定，点图放大，滚轮或双指缩放，左右键换图，Esc 退出。灰模三视图视幅 368 毫米，72 个静态环视角度每档 5 度。任意俯仰可在 Blender 和主网页里看。

| 部位 | 画面与检查方法 |
| --- | --- |
| 眉眼、眼镜和嘴 | [去眼镜](review/studio/open_three.webp) · [眼口布线](review/studio/bare_loop.webp) · [眼神](review/live/macro-12.webp) · [虹膜](review/live/eyes-12.webp)。对照 [近景设定](../art/02-close-up.png)，检查镜片透明度、上眼睑压住虹膜的幅度、眉峰、嘴角和下巴转折 |
| 发束和耳朵 | [侧面](review/studio/profile.png) · [后颈静风](review/live/napeview-12.webp) · [后颈迎风](review/live/napeview-35.webp)。看耳轮、鬓角、发根覆盖和不同长度的发尾 |
| 皮手套与衣袖 | [左手搭门](review/live/drape-12.webp) · [右手扶轮](review/live/gloveR-12.webp)。看指节、手背压线、打孔、袖口与衣片接缝 |
| 人车尺度 | [车身](review/live/car-12.webp) · [车尾](review/live/carRear-12.webp) · [俯视](review/live/topshot-12.webp) · [驾驶位](review/live/interior-12.webp)。核对视线、肩线、风挡、扶手和中控 |

## 彩色工程

| 场景 | 用途 |
| --- | --- |
| 01 · Portrait | 面部、耳朵、眼镜、眉毛、头发。集合 88 保留两张原始设定。编辑基型前先暂停并选 Basis |
| 02 · Seated | 单手搭门的全身坐姿。集合 81 是当前车身，82 是座舱。80、87 和 89 保留原始车、旧内饰和旧车手，默认隐藏。集合 97 放置摄影机 |
| 03 · Driver + wheel | 修改衣身、袖管、手套、裤装、鞋履与方向盘接触。与就座场景共享网格 |
| 04 · Scale | 检查完整车身和人物比例。原参考车长约 4.665 米，宽约 1.950 米，特写通过移机完成 |
| 05 · Cloth lab | 布料源网格、固定组和碰撞体。共三块，13,430 个模拟顶点。用于重新解算，平时回放前四个场景即可 |

**时间线**　前四个场景为 42 fps、1–90 帧。12 帧是低风量，27–28 帧为闭眼，约 35 帧为强风。衣身与袖管、129 束头发各使用七个形态基向量，17 个眼部网格同步眨眼。三组权重也保存在工程文本 `Motion channels.json`。彩色源文件内含两张设定、六张材料贴图、表盘和车牌共十张图像，无须外部布料缓存。

**动作范围**　左臂落在门槛，胶底鞋放在脚垫上。姿态按单一驾驶坐姿制作，未配置全身通用骨架。网页用颈部权重和角膜曲面约束做轻微转头与注视。浏览器还负责破镜道具、时间伸缩、灯光后期和镜头移动，直接在 Blender 播放只会看到车手的烘焙动作。

**物理与压缩**　[布料](performance/drape.py) 在风场和接触约束下解算三块布片。[头发](performance/wind.py) 以发束为导向用质量弹簧和碰撞限制控制，根部固定。冲击段去掉 20 帧预热，用 [animate.py](performance/animate.py) 压缩为形态键，发束和衣片保留本版位移方差的 99.07% 和 98.96%。[breeze.py](performance/breeze.py) 独立求解 504 帧微风，[ambient.py](performance/ambient.py) 做首尾过渡与投影，导出 420 个安静状态样本。回放数据无须浏览器再次执行布料求解。

## 网格来源与修改位置

- [骨相和面部](study/sculpture.py)、[眼神](study/gaze.py)、[嘴与表情](study/expression.py)、[眉毛](study/brow.py)、[耳廓](study/pinna.py)、[颈后发束](study/occiput.py)、[发型与眼镜](study/coiffure.py) 保留可编辑控制网格。人物几何按设定建立，原 [整车 GLB](../models/redline-blockout.glb) 供尺度与接触校对。
- [双手握盘版](driver.blend) 是较早的上半身造型检查。有 322 个可编辑网格和 110,763 个基础顶点。脸与颈 2,976 个四边面，每只耳朵 5,330 个四边面，每只手套 1,754 个四边面。三视图与双手握姿保留当时的制作状态。
- [当前坐姿](performance/direction.py) 从造型脚本组装，再用 [couture.py](performance/couture.py)、[haberdashery.py](performance/haberdashery.py) 等处理服装和姿势。[finish.py](performance/finish.py) 装配颜色、材质、车身、内装和灯光。网页的车壳及座舱通过 [build-shell.mjs](../tools/build-shell.mjs) 与 [build-cabin.mjs](../tools/build-cabin.mjs) 传回 Blender。
- [broadcast.py](performance/broadcast.py) 生成实时 GLB 和浏览器内嵌副本。不要用 [参考网格导出器](../tools/export.mjs) 发布新车手。它只负责早期两份比例 GLB。

## 验证现有文件

以下命令在 `redline` 目录下使用 PowerShell。按本机情况修改 Blender 路径。第一条审计彩色工程，第二条检查灰模，第三条从当前彩色源文件另存两张试渲。

```powershell
$env:BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
& $env:BLENDER -b blender/driver-live.blend --python-exit-code 1 -P blender/performance/audit.py
& $env:BLENDER -b blender/driver.blend --python-exit-code 1 -P blender/study/verify.py
& $env:BLENDER -b blender/driver-live.blend --python-exit-code 1 -P blender/performance/reel.py -- test poster,macro 12 1280 32 webp draft
```

[灰模验证](study/verify.py) 检查连通性、镜框与脸部、双手握盘和自交。[灰模试渲](study/proofs.py) 可在灰模工程上执行并加 `-- --set main`。默认写入 scratch，使用 `--publish` 会替换审看图片。

## 从脚本重新制作

**修改过 .blend 后请先另存工作副本。** 重建从脚本重新创建网格，不会读回在源文件中手动捏过的点。已发布文件和重算目录分开保存。

```powershell
npm.cmd --prefix tools ci --ignore-scripts
python tools/build-performance.py --proofs --verify --posters
```

完整重建会执行碰撞检查、布料、头发、表情、微风、实时导出和 Cycles 出图。可设 `BLENDER` 环境变量或传 `--blender`。本机用 OptiX 渲染，速度取决于设备。输出在 `blender/scratch/performance/`。保留此处和 `blender/scratch/breeze/` 的中间结果后，可按需复用。

- `--reuse --verify` 重读烘焙，复核 90 个冲击样本和 420 个安静样本。
- `--reuse --repaint --proofs --posters` 重新装配颜色、车身、内饰和灯光并出图。人物拓扑、手势或风场改变后，改用完整重建。
- 发布时将 `live.blend` 复制到 `blender/driver-live.blend`，将 `driver-web.glb`、`driver-web.js` 和 `breeze.js` 一起放到 `models/`，将 18 张 `live/*.webp` 复制到 `blender/review/live/`。海报为 `poster-12.png` 和 `cover-12.png`。运行 `npm.cmd --prefix tools run check`，最后按 [运行说明](../README.md) 重新打包。
