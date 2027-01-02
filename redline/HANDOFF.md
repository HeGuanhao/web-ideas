# REDLINE 制作交接

**当前版本 2.0**　[网页与桌面壁纸下载](README.md) · [网页实拍](art/scroll/Preview.jpg) · [换挡与踩油门](art/scroll/Shift.jpg) · [桌面取景](art/scroll/Desktop.jpg)

1. [六份 Blender 文件及校验](masters/README.md)独立发布。确认过的头模、站姿 B、车辆和人车合模以 `masters` 下的记录为准。第三步以第 131 帧为基准。另保留坐姿绑定、无车身遮挡的动作台架。
2. [Tour](models/b2/Tour.html) 和 [Detail](models/b2/Detail.html) 是两套可独立取景的模型，也是网页打包输入。两者共用一套动作。对应 GLB、可编辑低模和 [校验记录](models/b2/manifest.json) 在同一目录。
3. 当前 [V6 源码、复现和验证](blender/realtime/scroll/README.md) 支持滚动、倒放、定格待机、选撞点、敲指和手脚联动。壁纸使用同一套变形与灯光，Windows 宿主见 [wallpaper](wallpaper/)。制作时保留三个已经配准的近景数据包和三个首屏封面。
4. [角色参考](art/driver-v2/README.md)、[服装](blender/figure/README.md)、[动作](blender/acting/README.md)、[汽车](tools/CAR.md)和[材质](textures/README.md)随仓库保存。旧分镜单独保留用于重建和对照，V6 的运行无需旧版成片。

以下旧版的快捷键与下载仅适用于 1.0。

## 换机先看

1. 克隆 `HeGuanhao/web-ideas`，进入 `redline`。本目录保留工程、运行素材、制作脚本和 [高清原件](media/README.md)。不用复制旧电脑上的 `outputs`、`node_modules` 或 `blender/scratch`。可直接打开网页，复核与打包步骤见 [运行说明](README.md)。
2. 先看 [运行说明](README.md) 和 [互动网页](index.html)。从车手按 5 看细节，按 3 看内饰，按 4 观察碎片，再按空格继续。按 End 回到时间线末尾。左上角子镜头跟随当前机位切换。
3. 对照 [角色](art/00-driver.png)、[全车](art/01-redline.png)、[近景](art/02-close-up.png) 和 [车尾](art/03-departure.png)。静态原稿已经认可。保持透明镜片、琥珀色视线、眼下痣、颊纹、银红耳环、双白袖纹和红色领扣。下颌要有转折，嘴角仅保留轻微笑意。
4. 进入 [彩色审看页](blender/review/index.html#live)，按 R 同看原稿。当前工作源是 [driver-live.blend](blender/driver-live.blend)。[driver.blend](blender/driver.blend) 保留双手握盘的灰模阶段。[review.html](review.html) 单独保留旧程序半身的三视角校对。

## 资产和边界

| 文件 | 用途 |
| --- | --- |
| [整车比例](models/redline-blockout.glb) · [旧角色比例](models/driver-blockout.glb) | 初始 glTF 2.0 参考。车长 4.665 米、宽 1.950 米，包含外露件。网页 Y 向上，车头朝 −Z。旧网格保留在 Blender 隐藏集合，方便检查尺度 |
| [彩色源文件](blender/driver-live.blend) | Blender 5.3.1，五个场景。默认打开 02 Seated。12 帧观察静风，27–28 帧反射性眨眼，35 帧看风压。贴图已打包。制作和重建见 [Blender 说明](blender/README.md) |
| [实时车手](models/driver-web.glb) | 37 个网格，842,231 个三角面，含下半身、方向 UV、烘焙受光与形态键。RGB 外观、颈部权重、视线和风的回放还依赖项目着色器与动作数据。通用 glTF 查看器只能近似还原 |
| `models/driver-web.js` · `models/breeze.js` | 前者内嵌与 GLB 逐字节相同的压缩模型。后者是安静状态的 420 个样本。网页从这里加载，修改单独的 GLB 后需要同步内嵌文件。请一起更新本次烘焙的三个文件 |
| [材质来源](textures/README.md) | 皮革和针织各含颜色、切线空间法线、遮蔽与粗糙度等贴图。网页使用 `textures/maps.js`。修改原图后先运行 `python tools/maps.py` |
| [成片与原图](media/README.md) | 20 秒无声 MP4、十张带机位数据的网页原图和两张 Cycles 静帧。打包脚本只读取这些原件，不重算渲染 |
| [旧版本](archive/) | 早期构图、递钥匙、点火和追车实验，独立存档 |

## 定位代码

| 入口 | 位置 |
| --- | --- |
| 取景与交互 | [main.js](src/main.js) 管理输入、机位、触控、焦点与暂停。[sequence.js](src/sequence.js) 定义子镜头、秒数和破镜取景时刻。[framing.js](src/framing.js) 用车身外轮廓做透视取景 |
| 车手 | [pilot.js](src/pilot.js) 解包本项目 GLB 和权重，驱动眨眼、呼吸、颈部、眼神、发束和衣片。[atelier.js](src/atelier.js) 管理 GGX、贴图和柔影。[contact.js](src/contact.js) 在载入时从左手和衣袖三角面计算局部距离场，用于车门漆面和镀铬条的接触与反射。换姿势后要复核范围。旧的 driver.js、portrait.js 仍供历史校对使用 |
| 车身与座舱 | [roadster.js](src/roadster.js) 装配底盘、车轮和车手。[coachwork.js](src/coachwork.js) 处理外饰、灯和后视镜。[cockpit.js](src/cockpit.js)、[dials.js](src/dials.js)、[upholstery.js](src/upholstery.js) 处理内装、仪表和皮座椅 |
| 影棚 | [studio.js](src/studio.js)、[set.js](src/set.js)、[develop.js](src/develop.js) 处理车漆、影棚反射、地面、投影、HDR、边线、泛光与车灯光束。使用支持的多重采样数。局部体积光只出现在破镜镜头，避免遮住人脸 |
| 玻璃 | [fracture.js](src/fracture.js) 建立 1,071 块有厚度的碎片与 456 枚细屑。[objects.js](src/objects.js) 负责传播、折射、旋转、下落和淡出。轨迹可正反向拖动，调过的速度让主碎片避开破镜主镜头里的眼睛 |
| 拍摄 | [prints.js](src/prints.js) 管理冲印、预览与导入。[postcard.js](src/postcard.js) 读写带 CRC 的 PNG 文本记录。修改字段或范围时同步 [Photograph.cs](wallpaper/Photograph.cs) 和回读测试 |
| 桌面 | [Backdrop.cs](wallpaper/Backdrop.cs) 处理托盘、显示器、坐标、暂停、渲染档和窗口恢复。[ShellSurface.cs](wallpaper/ShellSurface.cs) 处理 Windows 桌面图层。桌面不可用时退回预览窗口。应用仅在用户主动选择时保存取景偏好 |

## 复核与发布

从 `redline` 运行 [README](README.md) 中的安装、检查和打包命令。测试覆盖本地链接、脚本语法、GLB 与网页压缩包的一致性、破镜几何、动作权重、镜头遮挡、透视构图、取景参数和桌面切换。近景审看仍要靠实际画面。

- **人物**　从左右极限观察黑框和鼻托。切到「后颈」看发根覆盖和发尾延迟，再切到「手套」检查指节、透气孔和袖口。网页中鼠标先带动视线，头颈和镜头跟随。当前是为这一坐姿制作的局部变形，换手势前需重新安排接触和衣片。
- **内饰**　「全景」看门板、木饰、挡杆、手刹和地毯。「脚舱」看鞋底、踏板和脚垫。低位镜头使用专门的近裁平面，离开时切镜以免穿过仪表台。
- **破镜**　一次约 5.59 秒。默认定格位于约 3.55 秒。改变玻璃速度或相机轨迹时，一并复核 [视线检查](tools/check-aperture.mjs) 和 [构图检查](tools/check-framing.mjs)，实机查看鼠标两端和竖屏。这些检查针对预设视角，自由转到碎片背后当然会发生遮挡。
- **桌面**　先用 `Preview.exe` 检查鼠标和构图，再试托盘。重新构建时，可给 `python wallpaper/build.py dist/REDLINE-Wallpaper --test` 追加一张由网页保存的 PNG 路径。测试会在独立的本地父子窗口验证 WebView2，不改用户桌面。程序未签名。
- **反光与采样**　`studioStrip` 根据反射方向在相邻像素间的变化过滤细长高光。壁纸的节能、均衡、高分辨率档分别限制为约 120、275 和 884 万像素。在 1 倍屏幕上，后两档会在预算内提高小窗口采样。玻璃的额外多重采样仅用于非触控、非节能且渲染尺寸不超过 280 万像素的壁纸，离开破镜机位会释放这部分显存。
- **壁纸取景册**　[wall.js](src/wall.js) 和 [缩略图](wallpaper/thumbnails.js) 用于窗口预览和浏览器，后台桌面只通过托盘切换。键位按 1 到 9 再到 0 对应内部编号 0 到 9。主网页的五组机位保持独立。更新 [十张横幅原图](media/views/) 后，运行 `node tools/build-wall-thumbs.mjs` 重新生成小图。
- **移交**　保留 art、blender、media、models、textures、src、tools、wallpaper、vendor 和归档。忽略缓存、依赖、临时渲染、可重建的发行包及 Blender 自动备份。需要提交时按项目习惯用中文写 Git 标题与说明。

## 可选的短片输出

[film.py](tools/film.py) 在本机开一个一次性的输出页面，[film.js](tools/film.js) 按固定时钟使用同一套几何、摄影机和着色器，先拍破镜，再切到人物、皮手套、内饰、车尾和海报。成片为 20 秒无声 MP4。FFmpeg 能从 PATH 找到时可跳过第一步。

```powershell
python -m pip install --no-deps --target blender/scratch/encoding imageio-ffmpeg==0.6.0
python tools/film.py --width 3200 --fps 60 --samples 4
```

打开命令打印的本地地址，点「渲染短片」。保持终端运行，帧只在本机传输。导出页中断后可重新打开同一地址继续。成片位于 `blender/scratch/REDLINE-Motion.mp4`，完成时本地服务自动结束。低成本分镜检查可用 `--width 960 --fps 2 --samples 1 --output blender/scratch/demo.mp4`。网页和壁纸运行时都不调用 FFmpeg。
