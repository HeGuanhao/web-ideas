# REDLINE · B2 回眸

[人车定版](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-b2-roadster.blend)　·　[全身台架与踏板](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-cruise-b2-motion.blend)　·　[上一步的坐姿与承托测试](../cruise/README.md)

第三步检查已确认的 B2 高模在驾驶位上动起来以后的轮廓、关节、衣料和人车接触。以下车窗试光与全身台架是同一套动作的两种检查方式，车窗试光可由脚本重建。车窗工程包含取景所需的车身、风挡、门沿和座椅。全身工程移去遮挡，保留方向盘、踏板、脚舱、座椅和实际支撑面。集合 `74` 中的黑色小板取自同位置的车门外板，检查腿部时可隐藏。

## 怎么看

如需重新生成旧版检查片，可使用下方脚本，原输出目录为 `outputs/REDLINE-V3-Motion`。解压审阅包后双击 `index.html`，不用启动服务器。主镜头在 `media/window.mp4`，四镜同步在 `media/all.mp4`。片段无声。审阅页的切换、放大和逐帧查看使用已渲染的视频，原生三维场景在上方的两份工程中。

| Blender 帧 | 建议机位 | 核对内容 |
| --- | --- | --- |
| 1、49 | 全身台架 | B 站姿和 B2 参考坐姿，二者间的过渡仅用于检查绑定 |
| 61–85 | 车窗与头颈 | 看路时的头肩比例、呼吸、右手和双脚的支点 |
| 86–96 | 头颈 | 视线先移，第一次合眼在 89 帧，注意闭合边缘和睫毛 |
| 96–131 | 侧面、握盘侧 | 头颈、肩带和胸廓先后转动，检查肩线、袖窿、下颌及衣领。131 帧回到 49 帧的确认姿势 |
| 133–155 | 车身侧面 | 左腕以门沿为支点内转，手指准备落下 |
| 163、167、173、178 | 搭门手特写 | 小指、无名指、中指、食指依次敲击 |
| 196、202、207、213 | 搭门手与头颈 | 中指、无名指、中指、食指。第二次合眼与 202 帧的无名指落下重合 |
| 214–252 | 全身、车窗 | 视线回到路面，放松手腕，肩膀随后回稳 |

视频为 30 fps，播放 61–252 帧，共 192 帧，6.4 秒。第 253 帧是循环检查键，不重复编码。打开工程后已启用这段预览区，初始停在第 131 帧。高模视口允许丢帧，判断快慢和节奏请用成片。工程内的文本编辑器有使用说明，关闭自动执行脚本也可查看动画。

审阅页用数字 1–7 切镜头，空格播放或暂停，方向键逐帧，Shift 加方向键跳 5 帧。按 G 叠加骨架投影。握盘侧用浅色，搭门侧用红色。手部特写中显示指根转轴与手套指节横截面中心的连线，落指时点亮相应手指。放大后可拖动，F 进入全屏。

## 动作来源

- 保留 B 站姿的网格和骨长、B2 的手套掌弓、双臂袖窿、肩线及第 49 帧的驾驶位。四条不拉伸的双骨 IK 控制手脚。Plant 是落点，Pole 约束肘膝弯曲朝向。胸廓和锁骨带动上臂，肘部随肩和腕的位置求解。
- 头颈和躯干分别定时，视线先行。眼珠、虹膜、湿润高光沿眼球曲面一起运动。上下眼睑和睫毛根共用闭合曲线，睫毛尖有独立的摆角。观察点固定在车外，换机位时不会把眼睛重新对准每台相机。
- `tapping.json` 固定了 `blender/seat/score.cjs` 输出中的 fps、touch 和 beats，原始手势来自项目的 `src/rhythm.js`。每秒 60 个采样，保留两组八次落指的顺序并对齐 30 fps 整帧。指根主导弯曲，近端和远端指间关节跟随。四指按各自长度和漆面弧度求落点。
- 颈部、双袖和手腕在骨架前应用随姿势变化的校形。肘内侧利用原有受压褶皱，双白条、滚边和线迹沿对应衣片三角形移动。这里是离线计算的姿势校形，布料和风吹头发的独立动力学留在后续。
- 动画保存在原生关键帧、骨架、形态键和几何节点中。`03A` 处理眼睑与眉毛，`03B` 处理视线，`03C` 驱动搭门手的四指，`03D` 处理喉颈、袖子和腕部。改动幅度较大时应重新校形并测量接触面。

## 复核方法

1. `verify.py` 重开两份工程，对照第 1 和 49 帧的 320 个部件。采样全部播放帧和循环键，核对骨长、IK 目标、肘膝角度和 29 个代表性部件的表面。按 0.25 毫米间距从头部前方抽查眼睑遮挡，排除眼镜、睫毛或发丝遮住缝隙的情况。
2. `check_hands.py` 与 `contact_sheet.py` 检查细分前指定区域的三角形相交和间隙，包括四指远段、手腕、外板、承托垫、靠背、领口及袖口。逐帧检查白条离衣片的距离。落指时保留约 0.16 毫米的细分前间隙，避免两个材质共面。
3. `safety_pass.py` 在两份工程中另取转头、回稳以及每次敲击前后等帧，按最多一级细分重新构造指定网格的碰撞树。网格检查不包含所有毛发、缝线、着色器位移或完整车辆。
4. 每帧 PNG 的同名 JSON 记录求值后的骨矩阵及形态键摘要、关节投影、镜头和采样设置。`editor.py` 逐项比较原始机位的姿态，并验证每段视频的解码帧数和时间戳。动眼和手指使用几何节点，另以实际表面采样和接触检查覆盖。
5. `lookback.py` 对解码画面检查亮度、最大帧间变化、循环接缝和若干原帧的颜色误差。`check.cjs` 用本地 Chrome 测试七种视图、定帧、速度、关节图层、放大、快捷键和窄屏布局。实际数值在审阅包的 `reports/summary.json` 和 `reports/playback.json`。

记录分开保留骨长偏差、IK 绝对误差以及相对第 49 帧的 IK 误差变化。原 B2 的脚踝控制器已有约 0.02 毫米的静态解算余差。两只脚在播放区间内的新增误差为零。眨眼抽查时眼角尚有少量光线能到达角膜，每只眼的数量均低于第 131 帧的 0.4%。

## 本机重建

用 Blender 5.3.1 制作。高模已打包，直接打开不需要构建缓存。下列命令从 `redline` 目录运行。仅重渲已有工程可使用 Blender 自带的 Python、`frames.py` 和 `blender/portrait/studio.py`。视频编码需要带 libx264 的 FFmpeg，可用环境变量 `REDLINE_FFMPEG` 指定路径。

```powershell
# 单独重渲已有动作工程的回眸定帧
$exe = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $exe -b --factory-startup blender/driver-v2-cruise-b2-motion-window.blend --disable-autoexec --python-exit-code 1 -P blender/acting/frames.py -- blender/scratch/review-frame 1920 26 1 'cab@131'
```

重新生成或复核绑定需要先保留上一步的 [B2 源文件与中间数据](../cruise/README.md)，包括 `scratch/seat/bind` 和 `scratch/cruise/panels` 及其依赖。构建环境用 NumPy、SciPy、point_cloud_utils、Node、Playwright Core 和 Chrome。以下步骤中的 source 会重新保存两份带 motion 后缀的文件，原 B2 保留。手工修改过的动作请先另存。每次新烘焙指定单独的缓存目录，同一次渲染中断后可用原目录续渲。

```powershell
$job = 'blender/acting/run.ps1'
$cache = 'D:/REDLINE-stage3-rebuild'
$dest = '../../outputs/REDLINE-V3-Rebuild'
& $job -CacheRoot $cache -PackageRoot $dest -Step source,check,reference,polish,reports
& $job -CacheRoot $cache -PackageRoot $dest -Step main,plates,closeups,angles
& $job -CacheRoot $cache -PackageRoot $dest -Step package,test
```

`survey.py` 从原 B2 车窗档提取参考表面，`knuckles.py` 和 `elastic.py` 计算关节与校形，`native.py` 和 `publish.py` 写入两份独立的工程。长序列每次只开一个 Cycles 进程。主镜头 1920 × 1080，最多一级细分，26 次采样。其余动态检查使用未附加细分的高密度源网格。高清定帧单独以最多一级细分和 32 次采样渲染。没有补帧或插帧。

## 形变对照数据

`reference_motion.py` 从保存后的车窗工程提取 38 个部件的 5,462 个跟踪点，包括眼睑每道边环、唇周、下颌、肩线、袖窿、四指关节和鞋底。[B2-motion.npz](B2-motion.npz) 保存站姿、B2 坐姿和每个播放帧的三维坐标。这份对照数据仅用于检查变形，不能当作完整网格或实时动画播放。重建时 `reference` 步骤将独立副本写入缓存目录。坐标单位为毫米，轴的正方向依次是驾驶员左侧、车头和下方。每帧先相对同一坐姿量化，再做差分。回读后点位与高模的最大距离误差为 0.0087 毫米以内。下面的例子从本目录运行。

```python
import numpy as np

with np.load('B2-motion.npz', allow_pickle=False) as r:
    # 部件更换拓扑后，先在站姿把参考点投射到新网格三角形，
    # 保留三角形和重心权重。每帧沿用该对应关系检查相对位移。
    pos = r['seat'][None] + r['scale_mm'] * np.cumsum(r['quantized_step'], axis=0)
    group = list(r['components']).index(208)
    lo, hi = r['starts'][group:group + 2]
    door_glove = pos[r['frames'] == 173, lo:hi, :]
```

## 下一步

本阶段保留实时网页和壁纸的原始资源。确认运动中没有需要回到高模修正的轮廓问题后，再进行第四步的实时重拓扑、UV、权重与校形转移及贴图烘焙。重点保留眼睑闭合、下颌到颈部的过渡、袖窿、肘内侧和指根的变形环线。轻量版本需要复用这套动作和机位，重新检查接触、外观和实际帧时间。
