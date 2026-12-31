# REDLINE · 破镜

## 下载成品

| 直接下载 | 下载后怎么用 |
| --- | --- |
| **[Windows 动态壁纸](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v1.0.0/REDLINE-Wallpaper.zip)** · ZIP · 27.6 MB | 完整解压，打开 `Preview.exe`，按 V 选机位。右键预览画面，选择「放到桌面图标下方」 |
| **[离线互动网页](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v1.0.0/REDLINE.html)** · HTML · 47.4 MB | 双击 `REDLINE.html`。拖动环视，滚轮缩放，按空格播放破镜 |

两个成品都可单独下载，无需克隆仓库。壁纸适用于 Windows x64，需要 WebView2 Runtime，程序未签名。网页和壁纸均需支持 WebGL 2。

[版本说明](https://github.com/HeGuanhao/web-ideas/releases/tag/redline-v1.0.0)　·　[壁纸操作指南](wallpaper/guide.txt)　·　[短片与高清原图](media/README.md)　·　[Blender 彩色试渲](blender/review/index.html#live)　·　[制作交接](HANDOFF.md)

![白发车手单手扶着木质方向盘，左手搭在车门上，身后是红色皮座椅](blender/review/live/poster-12.webp)

一辆黑色复古敞篷车穿过玻璃。按空格看镜头从车头推到车手身边，随时停下、靠近、转到背面，也可以留下自己的取景。打开时先看车手，破镜由观众触发。

## 本地打开

- 只有成品时，双击 `REDLINE.html`。单文件包含场景、车手、材质、设计手记和动画，可离线使用。
- 在源码目录里双击 [index.html](index.html)。保留同级目录，使用支持 WebGL 2 和 DecompressionStream 的浏览器并启用硬件加速。若浏览器限制本地文件，从本目录运行 `python tools/preview.py 8774`，再访问 `http://127.0.0.1:8774/`。
- 预览壁纸可打开 `Wallpaper.html`，或在上述地址后加 `?wallpaper`。真正放到图标下方需要 Windows 壁纸包中的 `REDLINE.exe`。

## 看车、看人、看破镜

| 操作 | 效果 |
| --- | --- |
| 拖动、方向键 | 围绕当前主体旋转。滚轮、双指缩放或加减键调整距离，双击靠近局部 |
| 平移 | 按住 Shift 拖动、右键拖动、双指平移，或按 P 切换平移工具。R 重置当前取景 |
| 1 整车 | 左上角切换海报、车头、车尾、俯视 |
| 2 车手 | 观察左手搭门的姿势。轻移鼠标看视线、头部和相机的不同响应 |
| 3 内饰 | 从后方看全景，再切到仪表、脚舱、座椅 |
| 4 破镜 | 直接看碎片散开的定格。空格继续，滑杆可前后拖动。Home 和 End 跳至两端 |
| 5 特写 | 肖像、眼神、手套、后颈。可以靠近镜框和袖口查看细节 |
| 空格 | 播放或暂停。到达终点后再按一次从头播放 |
| H · Esc | H 隐藏或恢复界面。Esc 退出预览、恢复界面或返回车手 |
| S · O | S 拍摄无界面的 PNG，O 打开保存的取景。常用操作也能通过画面下方的按钮完成 |

右上角「设计手记」收录已认可的 [人物](art/00-driver.png)、[全车](art/01-redline.png)、[近景](art/02-close-up.png) 和 [车尾](art/03-departure.png) 四张设定。原始[创作记录](art/角色与镜头提示词.md)保留在 art 下。

## 把当前角度变成动态壁纸

打开 `Wallpaper.html` 或 `Preview.exe`，单击画面或按 V 打开取景册。按数字键也可直接选取。1 整车、2 车手、3 座舱、4 破镜、5 眼神、6 车尾、7 俯视、8 手套、9 后颈、0 脚舱。设为桌面后，用托盘菜单选取。图标下方的画面只跟随鼠标移动，点击仍交给桌面。

要使用自己的取景，可以按下面的步骤操作。

1. 找到喜欢的角度，按 S 或点相机。点「动态预览」试鼠标跟随，点画面或按 Esc 返回。用「保存 PNG」保留原图。
2. 浏览器中将原图拖入 `Wallpaper.html`，或按 O 打开。完整版网页也能载入照片。取景会随屏幕比例调整，发丝、呼吸和注视随时间变化。
3. Windows x64 上将整个壁纸包解压。先开 `Preview.exe`，右键点预览画面或任务栏通知区域的红色斜线图标，选「载入取景照片…」，再选「放到桌面图标下方」。也可以直接启动 `REDLINE.exe`。
4. 用「构图」给桌面图标留白。想保留设置时，在「下次启动」选择「保存当前取景与设置」。选「退出并恢复原桌面」结束。程序不添加开机启动项。

照片按视口比例输出，最高 3840 × 2160 或等像素竖幅，较低配置自动缩小。文件含短文本相机记录，仍可作为普通图片打开。可直接用 [十张 4K 取景原图](media/views/) 试导入。请保留原始 PNG，截图、重新编码的图片和 Blender 静帧无法还原机位。照片只记录镜头与破镜时刻，实时表情和微风会继续变化。

## 制作与复核

- [彩色工作文件](blender/driver-live.blend) 含单手搭门的车手、整车、座舱、贴图、灯光、三组形态键动画和布料场景。[Blender 说明](blender/README.md) 列出试渲、重建和导出步骤。
- [审看页](blender/review/index.html) 提供 72 个水平角度、同尺度三视图和 18 张彩色试渲。按 5 看新版，按 R 对照原稿。[双手握盘灰模](blender/driver.blend) 和 [早期程序人物校对页](review.html) 保留用于比较。
- 实时车手来自 [driver-web.glb](models/driver-web.glb)。网页直接解压它的内嵌副本，另载入独立微风轨迹。[贴图来源与色彩空间](textures/README.md) 和 [Three.js 许可](vendor/three-LICENSE.txt) 随源码保存。
- 作品采用为这一坐姿制作的手部接触和颈部变形。布料与头发通过离线物理解算生成，网页插值播放。镜头、柔影、后视镜、眼神、玻璃和灯光由本地显卡实时计算。

以下命令均在 `redline` 目录运行。浏览作品无需安装 Node、Python 或 Blender。源码检查使用 Node 18 以上，打包脚本使用 Python 3。

```powershell
npm.cmd --prefix tools ci --ignore-scripts
npm.cmd --prefix tools run check
python tools/pack-web.py
python tools/pack-web.py --wallpaper
python wallpaper/build.py dist/REDLINE-Wallpaper --test
```

前两个打包命令分别写入 `dist/REDLINE.html`、`dist/Wallpaper.html`。最后一条需要 Windows x64、系统 C# 编译器与 WebView2 Runtime，首次构建从 NuGet 获取固定版本的 WebView2 SDK。测试使用独立的本地测试窗口。分发时保留生成目录里的 EXE、DLL、HTML、说明和第三方许可。

若要在 Windows 上直接生成完整作品包，运行 `python tools/pack-collection.py`。这条命令会重建单文件网页与桌面程序，连同 [短片、取景原图和海报](media/README.md) 一起打包到 `dist/REDLINE-Collection.zip`，另存一份 `dist/REDLINE-Wallpaper.zip`。已有的 Blender 工程和影片无需重算。

## 归档

- [转场小实验](archive/research/disc-transition.html) 和 [通用创作笔记](archive/research/互动网页创作提示词与制作流程.md) 保存早期的交互研究。
- [v1](archive/v1/设计思路与提示词.md) 保留最早的三个构图和提示词。
- [v2](archive/v2/index.html) 保存钥匙交互及无眼镜时期的人物和画面。
- [v3](archive/v3/index.html) 是点火、近景和追车实验。驾驶玩法和连续撞击已放弃。此目录复用两层上方的 art、vendor 文件，请勿只复制归档子目录。
