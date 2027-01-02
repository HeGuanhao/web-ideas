# REDLINE V2 · 车手 B

用 Blender 打开 [穿衣站姿 B 定版](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-standing-b-hands.blend) 即可检查穿衣站姿。十张图片已打包入工程，查看和渲染都不需要先安装 Python 库。设计依据是[全身原稿](../../art/driver-v2/REDLINE-V2-Body-Turnaround.png)和[头肩原稿](../../art/driver-v2/REDLINE-V2-Head-Turnaround.png)。独立的[头部确认稿](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-head-v2-athlete.blend)予以保留。

这是用于定型的静态高模。衣服覆盖的身体内部没有完整人体，头发、手指和衣服没有实时骨骼或风场。[网页和动态壁纸](../realtime/scroll/README.md)采用由此绑定的 B2 坐姿。

## 查看

- 时间轴第 1 至 6 帧分别是正面、左前、左侧、背面、右侧和右前的正交相机。按小键盘 0 看相机，F12 渲染。在时间轴跳帧可以切换角度。
- 91 集合存有特写相机和轻微俯拍的 `catalog` 机位。时间轴只绑定全身六视图。特写需要按相机自定义属性 `width/height` 设定画幅。下方命令会自动处理。
- 08.1 中每侧上衣共用一张连续表面。在编辑模式中按 `Front`、`Back`、`Sleeve`、`Armscye` 顶点组选取裁片。短纤维在各组的 `Fine nap` 子集合内，默认只在渲染时显示。
- 10 是长裤，11 是手套，12 是鞋。近看掌心时，去掉挡镜头的远侧手臂和大腿可以看到虎口和指侧皮片。
- 打开独立的 `REDLINE-V2-B-Review.html` 可按机位查看成图。可以在地址后加 `#hem22`、`#knee54`、`#jersey`、`#cuff82` 或 `#spin` 直达裤脚、膝侧、针织、袖口或环视。对照原稿或上一版时拖动红线，按住空格看完整对照图。滚轮缩放，双击放大局部，0 复位。支持第二组灯光的机位按 L 切换。环视使用同一模型每隔 6° 的渲染帧，拖动或用方向键查看。

## 双手与拇指

[手部调整稿](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-standing-b-hands.blend)保留了上胸调整，双手拇指从虎口逐渐收细，在指间关节处略宽，随后收向指腹。皮片边和针脚重新贴合表面。用下方上胸重建命令，给 `workshop.py` 同时传入 `--chest --hands` 及单独的输出文件名即可重建新版。

`REDLINE-V2-B-Thumb-Review.html` 提供三个拇指特写和五个整手机位。特写和手背整图可按 L 切换侧光。拍摄时用 `HIDE_FAR=1` 隐藏远侧手臂和下身，不改变站姿文件。使用以下命令从两版成图重新打包。

```powershell
$r = 'blender/renders/driver-v2-b-fitted'
node blender/figure/review/pack.mjs --hands --renders "$r/plates" --rake "$r/raking" --previousHands "$r/previous" --previousRake "$r/previous-raking" --output "$r/REDLINE-V2-B-Thumb-Review.html"
```

## 上胸微调

上胸调整已并入定版。两版的肩宽、立领、腰线与机位一致。调整稿在锁骨下方和胸廓前方补足体积，朝袖窿及肋骨下缘过渡。左右夹克前片向前的最大位移约 13.6 毫米，拉链头整体向前 6.3 毫米。这里的数值量自衣物控制网格。内搭与门襟同步调整，外套织纹在缝合前重新展开。

`REDLINE-V2-B-Chest-Review.html` 中的「上一版」是原始站姿 B。前胸组可切换棚光与侧光，同时拖动分界线比较。上身和全身组沿用原始正交机位。

按下文安装重建依赖后，在 `redline` 下运行以下命令可重建到临时目录。省略 `--chest` 会按原 B 版制作。

```powershell
$blender = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
$env:REDLINE_STUDY = '1'
$study = 'blender/scratch/figure/rebuilt-chest.blend'
& $blender -b --factory-startup --disable-autoexec blender/driver-head-v2-athlete.blend --python-exit-code 1 -P blender/figure/workshop.py -- --chest $study
& $blender -b --factory-startup --disable-autoexec $study --python-exit-code 1 -P blender/figure/proof.py -- check
```

本轮渲染目录为 `blender/renders/driver-v2-b-chest`。两版的 `plates` 与 `previous` 各有 `jacket0/32/90/180`、`facing0/32/90/180`、`line0/32/90/180` 和 `torso34` 机位。`raking` 与 `previous-raking` 各有四个 `jacket` 机位。保留这些原图后可重新打包。

```powershell
$r = 'blender/renders/driver-v2-b-chest'
node blender/figure/review/pack.mjs --chest --renders "$r/plates" --previous "$r/previous" --rake "$r/raking" --previousRake "$r/previous-raking" --output "$r/REDLINE-V2-B-Chest-Review.html"
```

## 布料和手部

| 部位 | 造型与检查 |
| --- | --- |
| 肩袖和后腰 | [jacket.py](jacket.py) 由袖窿轮廓生成袖山。[folds.py](folds.py) 在腋下、肘内、袋口套结和收口处预留松量。[sew.py](sew.py) 沿共用边缝合前片、后片和袖片，分别保留织纹方向 |
| 膝部与裤脚 | [trousers.py](trousers.py) 连续构造前裆、门襟和两条裤腿。膝盖前侧支撑布料，后侧吸收多余的长度。鞋背托起裤脚，裤管两侧和后缘自然落下 |
| 受力 | [drape.py](drape.py) 使用有经、纬、斜向伸长和弯曲项的静态弹簧网格。夹克、膝部和裤脚分区松弛。裤脚和鞋的接触使用 [driving.py](driving.py) 的鞋楦、鞍带及袜面采样，最终再以已细分的模型检查。前裆、门襟等部位为手工设定的轮廓。求解结果写进网格，不依赖模拟缓存 |
| 织纹 | [grain.py](grain.py) 在最终形状上分片展开纹理坐标。袖片沿内侧和背面白条下方开缝。夹克有双面针织、翻折罗纹和白色织带。长裤是二上一下斜纹，经纬间距约为 0.334 和 0.409 毫米。[nap.py](nap.py) 另加少量短纤维 |
| 手套 | [gloves.py](gloves.py) 采用连续的手掌、指根和指节表面，拇指根部有独立转向。皮面起伏、掌心补片、指侧缝线和束带扣件随手腕调整 |
| 碰撞 | [clearance.py](clearance.py) 检查手套和裤腿各自的自交、手腕与袖口、手与裤侧、领口与颈部、上衣外层与内搭、裤管与鞋袜。实际缝合处的搭接和缝线不作自由悬空件检测 |
| 测量 | [audit.py](audit.py) 在重新打开的文件中按三角形面积统计实际织纹与表面尺度的偏差，区分控制网格和细分外表面。裤脚间距为顶点到三角形的采样值。它与交叉检测、实际试渲一起使用 |

Blender 世界坐标以米计。人物正面朝 −Y，脚底 Z 约为 −1.784 米。裁片脚本使用毫米，x 正方向为角色左侧，d 向前，h 向下。量肩宽时只量肩峰附近的袖子外缘，不能把肘部宽度当肩宽。

## 重现

在 redline 目录中运行。已在 Windows、Blender 5.3.1 和 Node 的本地环境中使用。程序默认找 Blender 5.3，也可以设置环境变量 `BLENDER` 或传 `--blender`。Blender 使用自带的 NumPy，出图会优先选择可用的 Cycles GPU 设备。

只校验已打包的高模时执行以下命令。报告写到 `blender/renders/driver-v2-b/measurements.json`。

```powershell
python blender/figure/build_review.py --check-only
```

只想看某一处可以直接调用 [proof.py](proof.py)。下面以 1200 像素宽度、48 个采样为上限，渲染肩头、膝侧和裤脚。设置 `RAKE_LIGHT=1` 会使用第二组灯。单独渲染 `glove` 和 `cuff` 机位时可以设置 `HIDE_FAR=1`。这两项只在本次渲染中生效。

```powershell
$blender = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
& $blender -b --factory-startup --disable-autoexec blender/driver-v2-standing-b.blend --python-exit-code 1 -P blender/figure/proof.py -- blender/renders/test 1200 48 caplight knee54 hem22
```

重新生成所有静帧、侧光、拼图和 60 帧环视时运行以下两行。原有预览文件夹可用 `--resume` 续渲。`--pack-only` 仅重新打包已生成的图。未指定上一版图像时，审阅页保留原稿对照并隐藏上一版按钮。对照图用 `--previous` 和 `--previous-hands` 指定同名机位的 PNG 目录。

```powershell
npm --prefix tools ci --include=dev
python blender/figure/build_review.py --resume
```

只有从已确认的头部重新制作整套衣服时才需要 SciPy。下方命令把它装入项目内的临时目录。`--rebuild` 会在通过检查后更新 `driver-v2-standing-b.blend`，重新生成前请把手动改过的版本另存一份。

```powershell
$py = "C:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"
& $py -m pip install --only-binary=:all: --no-deps --target blender/scratch/figure/pydeps scipy==1.16.3
python blender/figure/build_review.py --rebuild --check-only
```

### 保留工作文件

完成全部渲染后，可用下面的命令生成独立工作包。包内包含两份 Blender 工程、参考图、原始贴图、三视图、相机原图、侧光、环视、测量记录和自包含审阅页。文件以 `SHA256SUMS.txt` 为清单，压缩后检查 CRC。审阅页重新打包时可以只安装 Node 的依赖，无需在目标电脑重新运行 Blender。

```powershell
python blender/figure/bundle.py REDLINE-V2-B-Studio.zip
```

如果要保留两版对照，在生成审阅页和工作包时传入相同的 `--previous` 和 `--previous-hands`。在已经附带对照图的工作包根目录运行以下命令可以重新生成同一页。

```powershell
npm --prefix tools ci --include=dev
python blender/figure/build_review.py --pack-only --previous blender/renders/driver-v2-b/previous --previous-hands blender/renders/driver-v2-b/previous-hands
```

## 素材

基础头部和手部拓扑取自 Blender Studio Human Base Meshes 1.4.1（CC0）。[基础头部](../portrait/foundation.npz)与[基础手部](hand.npz)均为提取后的数值数据。提取代码见 [foundation.py](../portrait/foundation.py) 和 [extract_hand.py](extract_hand.py)。拍摄贴图使用 Poly Haven 的 [Knitted Fleece](https://polyhaven.com/a/knitted_fleece) 和 [Brown Leather](https://polyhaven.com/a/brown_leather)（CC0）。斜纹纱线、罗纹和细绒分别见 [swatches.py](swatches.py)、[weave.py](weave.py) 和 [nap.py](nap.py)。
