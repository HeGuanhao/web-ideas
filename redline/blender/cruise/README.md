# REDLINE 车手 B2 · 驾驶位校形

[全身绑定工程](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-cruise-b2.blend)　·　[人车定版](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-b2-roadster.blend)　·　[原始站姿](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-standing-b-hands.blend)

## 看哪一版

| 文件 | 可以检查的部分 |
| --- | --- |
| `driver-v2-cruise-b2.blend` | 第 1 帧为 B 站姿，第 49 帧为 B2 驾驶坐姿。全身、四肢控制器、方向盘、座垫、靠背、腕托、脚舱和踏板均在这个文件中 |
| `driver-v2-cruise-b2-window.blend` | 同姿态的车窗试光。上半车摄影布景包含门沿、挡风玻璃和仪表罩，只用来审阅镜头内的光照及人车关系 |
| `driver-v2-cruise-b2-support.blend` | 第 61–97 帧的局部承托试验。左腕和双脚先离开支撑面再回稳，右手握盘，肘膝随动 |


车窗试光和承托测试均属中间工程，可按下文重建。旧版评审包生成在工作区的 `outputs/REDLINE-V2-Cruise`。先打开 `refit.html` 看 B2 的 12 组同机位对比。可切换修改前、修改后或拖动分界，放大后移动指针查看细节。侧手一组用相同的低位补光，便于比较手的轮廓。其余部分镜头中 B2 增设了皮革反光灯。初版 B 的定帧、灰模、120 张环绕图和回落短片保留在 `index.html`。压缩包可离线解压查看，Blender 源文件单独保存。

## 绑定和校形

保留站姿原拓扑和原始外观，沿用已认可的手型参考。脚和手使用四条禁止拉伸的双骨 IK。控制器 `Plant` 指定手脚落点，`Pole` 指定肘膝朝向。肩带、脊柱与头颈有独立骨骼。网格在骨架之前应用坐姿校形键，缝线曲线用几何节点做同序校正。第 1 到 49 帧之间仅供检查插值，没有编排入座表演。

B2 保持第 49 帧的骨骼、视线和握盘位置。两侧袖窿收浅，握盘侧上臂降低局部隆起，搭门侧平顺肩峰和织带。手套增加掌背横弓、错开的指根和拇指根部体积。纸样及缝线共用同一变形场。白条、车窗、座椅未随相机变更而重摆。

承托测试按每秒 240 个子步作简化计算，以每秒 24 帧烘焙。它检验重力、阻尼、肘膝角度限制、握盘位置和选定接触面。没有全身肌肉求解、动态布料、眨眼或逐指敲击。车窗试光保留方向盘、腕托和座椅，完整车身的碰撞还要在装车阶段验证。

## 复核

本机使用 Blender 5.3.1。打开交付工程不需要启用脚本。可在文本编辑器内阅读工程说明。下列路径均从 `redline` 开始。生成阶段使用与 Blender Python 对应的 NumPy、SciPy 和 point_cloud_utils，短片编码用 FFmpeg，浏览器检查用 Playwright Core 和 Chrome。

1. `blender/seat/scan.py` 从站姿档读取原始坐标。用同一站姿档执行 `cruise/bind.py` 生成基础绑定。其余脚本均位于本目录。原手势和车内几何存于 `sources`，生成中间文件位于 `blender/scratch/cruise`。
2. 依次执行 `tailoring.py`、`stripes.py`、`trouser.py`、`loom.py`，再从基础绑定执行 `scene.py`。环境变量 `CRUISE_LOOK=color` 生成彩色 B。保留 B 供复核，`cabrio.py` 从 B 制作车窗取景。
3. 分别从 B 全身和车窗工程运行 `second_fit.py` 生成 B2。车窗版先准备 `refit/film/door.json` 作为基准与 `refit/audit` 作为校验目录。用 `glove_profile.py` 从两个车窗档渲染同光线的侧手图。所有输出写到独立目录，避免混用缓存。
4. 在新开的工程中使用 `inspection.py`、`contact.py`、`cabrio_audit.py` 和 `rehearsal.py`。报告在评审包的 `audit/refit`。几何误差在细分前检查，骨架摘要记录骨矩阵和形态键权重。摘要用于核对姿态，无法替代逐网格接触检查。
5. `package.py` 读取 `CRUISE_STUDY` 指定的 `select` 目录并调用 `review_fit.py` 收集相邻的 `refit`。最后用 `check.cjs` 和 `check-refit.cjs` 离线检查两个页面。

以下命令可在保留本机中间文件和 Python 依赖的情况下，对最新全身文件重新检查。输出写入单独的校验目录。

```powershell
$exe = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$main = 'blender/driver-v2-cruise-b2.blend'
$env:PYTHONPATH = "$(Resolve-Path blender/scratch/figure/pydeps);$(Resolve-Path blender/scratch/seat/dependencies)"
$log = 'blender/scratch/cruise/local-verify'
& $exe -b --factory-startup $main --disable-autoexec --python-exit-code 1 -P blender/cruise/inspection.py -- --finished --audit $log
& $exe -b --factory-startup $main --disable-autoexec --python-exit-code 1 -P blender/cruise/contact.py -- --final --audit $log
& $exe -b --factory-startup blender/driver-v2-cruise-b2-support.blend --disable-autoexec --python-exit-code 1 -P blender/cruise/rehearsal.py -- - "$log/reloaded.json"
```

## 确认坐姿之后

先验证轻微转肩、屈肘、眨眼和逐指敲击时的形体，必要时调整权重和校形键。随后按实时预算重拓扑、展开 UV、转移权重与表情，并烘焙高模细节。头发和布料的次级运动可在离线模拟后转为轻量骨骼或形变动画。最后在完整车辆中检查碰撞、眼神、阴影、近景材质、加载体积和帧时间。当前评审包不替换线上模型。
