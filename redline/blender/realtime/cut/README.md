# REDLINE · V5 连续互动分镜

[离线互动页](../../../art/cut/REDLINE.html)　·　[28 秒无声预览](../../../art/cut/REDLINE.mp4)　·　[八张关键帧](../../../art/cut/Preview.jpg)

下载 HTML 后用支持 WebGL 2 和 DecompressionStream 的 Chrome 或 Edge 打开。片名、印刷网点、光线、物体和裂纹在浏览器里实时绘制。MP4 和 JPG 单独供评审，播放网页不需要这两个文件。V4 分镜、定版模型、发行页和桌面壁纸分别保留。

打开时自动播放一次。滚轮、横向拖动、上下滑动和底部进度条都能接管进度。按空格继续。右下角立方体或 V 进入自由取景，拖动环视，滚轮缩放，按 Esc 回到短片。F 切换全屏，R 重播。系统偏好减少动态时从静态封面开始，主动播放才会连续运动。

## 镜头

| 时间 | 画面 | 点击 |
| --- | --- | --- |
| 0–3.91 秒 | 片名切片在车后对齐，棋盘与车漆高光反向运动 | 远光和红墨扫过车身 |
| 3.91–6.55 秒 | 镜头落到格栅高度，车头逼近，裂纹到撞击时才出现 | 从点击位置向外破裂 |
| 6.55–11.88 秒 | 穿过碎片看回眸，双色网点与实时眼神同步，推近双眼 | 停留并重放近景眨眼 |
| 11.88–15.08 秒 | 黑场斜切为双手分屏，落指带出短线 | 重放两组敲击，选中的一侧扩展 |
| 15.08–19.34 秒 | 掠过座舱、仪表、挡杆和踏板，刻度收成轮圈 | 循环切换内饰机位 |
| 19.34–26.56 秒 | 轮辐旋转，跟拍转到车尾，尾灯缩向消失点 | 加速离场 |
| 26.56–28 秒 | 棋盘擦回封面 | 片尾点击重播 |

## 模型与镜头

- 默认打包读取 [Tour 和 Detail 的校验记录](../../../models/b2/manifest.json)。基础车身和远景使用 Tour，近景从 Detail 保留虹膜、眼睑、睫毛、眉毛、银发和手套皮革。两份输入都先校验 SHA-256。组装只拷贝已经编码的几何、贴图和动作数据，并按解码后的坐标重算包围盒。
- 当前组合有 322,392 个绘制三角面，沿用 31 个关节、59 个动画通道和 203 个形变目标。双手分屏共用同一时刻和阴影贴图。落指线条根据对应指骨投影定位。发梢扰动是着色器效果。网页沿用已烘焙的驾驶动作。
- [camera.js](camera.js) 管时间、机位和动作帧。[main.js](main.js) 管输入、回放、后台暂停及渲染分辨率。[light.js](light.js) 调整头发和眼周光线。[press.js](press.js) 负责合成。[print.glsl](print.glsl) 绘制纸张、套色、速度线、分屏和转场。[fracture.glsl](fracture.glsl) 只在撞击后采样已调色画面。车模和人物使用同一台实时相机系统。
- 小屏幕优先降低阴影分辨率，省去多重采样和景深。横竖屏取景、分屏方向和字标随比例变化。低帧率持续一段时间会降低渲染分辨率。页面隐藏时暂停，片尾和手动暂停后停止持续绘制。

## 本地重建

使用 Node.js 20 以上和上级目录的 [package.json](../package.json)。浏览器验证需要本地 Chrome，导出 MP4 还需要带 libx264 的 FFmpeg。可用环境变量 OUTPUT 指定产物目录，CHECK 指定检查图与缓存目录，FFMPEG 指定可执行文件。

在 redline 目录运行以下命令。默认生成到 dist/REDLINE-V5。

~~~sh
npm install --prefix blender/realtime
node blender/realtime/cut/build.cjs
node blender/realtime/cut/verify.cjs
node blender/realtime/cut/export.cjs
~~~

若修改封面机位，先构建一次，执行 `node blender/realtime/cut/export.cjs --cover` 更新无 WebGL 时的静态封面，然后重新构建。只导出八帧预览可用 `--sheet`。用 `node blender/realtime/cut/bench.cjs` 实测一次 28 秒播放。

验证脚本从独立 HTML 重新提取并解码模型，调用 glTF Validator，然后检查真实浏览器输入、横竖屏、减少动态与图形设备不可用时的提示。自动化使用 Chromium 的触摸模拟。
