# REDLINE 2.0 · 第六版交互与桌面壁纸

[在线体验](https://heguanhao.github.io/web-ideas/redline/) · [高清单页](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/REDLINE.html) · [轻量单页](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/REDLINE-lite.html) · [Windows 壁纸](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/REDLINE-Wallpaper.zip) · [操作说明](../../../README.md) · [源工程](../../../masters/README.md)

![真实网页渲染](../../../art/scroll/Preview.jpg)

## 交互

- `travel.js` 把滚轮、滑动和方向键换算到共用的 50 个取景位置，连续插值。21 个构图带吸附区，停在硬切处会落到相邻的完整镜头。Page Down / Page Up 按构图前进和后退。没有连播时间轴。
- `idle.js` 把眼睑、呼吸、视线和搭门手的动作从相机进度中分离。人物近景停留时动作仍会继续。关闭页面可见性或启用系统减少动态效果时停止持续待机。
- `drive.js` 用两段逆向运动学控制手、脚和肘膝。左手先接过方向盘，右手抓挡把，左脚踩离合，右脚跟随油门。换挡防尘套、踏板连杆、仪表指针与动作同向变化。按住仪表、挡杆或踏板可单独看行程。松开回到当前取景位置。
- `breakage.mjs`、`glass.js` 和着色器用确定的裂纹分区、带厚度的碎片和撞击时画面生成碎屏。点击改变撞点。倒滚用同一位置还原。调试时可用 `?clay#t=6.04` 单看灰模。
- `wallpaper.js` 用相同模型和灯光独立取景。没有滚动操作。浏览器预览与 Windows 宿主都支持十个预设。详见[操作说明](../../../wallpaper/guide-b2.txt)。

## GitHub Pages

线上入口为 https://heguanhao.github.io/web-ideas/redline/ 。发布分支为 `gh-pages`，来源目录为分支根目录。作品路径 `redline/` 直接返回 2.0 轻量版页面。根入口跳转时保留查询参数和镜头位置。

在 `redline` 目录安装下列依赖后，用 `node blender/realtime/scroll/pages.cjs` 构建到 `dist/pages/`。也可将已下载的 `REDLINE-lite.html` 路径作为最后一个参数传入，脚本会先与定版 SHA-256 核对。发布时仅同步 `dist/pages/` 的内容（含 `.nojekyll`）到发布分支。分享封面和 WebGL 不可用时的实机画面独立存放，正常打开互动页无需另行获取它们。更新主分支源码不会自动发布。

## 从仓库构建

在 `redline` 目录运行。使用 Node.js 20 以上、Python 3.11 以上。Windows 构建需系统自带的 .NET Framework 64 位 C# 编译器。首次构建桌面壳时下载固定版本 WebView2 SDK 并核对摘要。

```powershell
npm install --prefix blender/realtime
node blender/realtime/scroll/build.cjs
node blender/realtime/scroll/build.cjs --lite
python wallpaper/build.py dist/REDLINE-V6/REDLINE-Wallpaper --b2 --test
```

产物在 `dist/REDLINE-V6`。仅需浏览器预览壁纸时运行 `node blender/realtime/scroll/build.cjs --wallpaper`。两个网页的输入为 `models/b2/Tour.html`、`Detail.html`、`manifest.json`、`covers` 和 `geometry`。输入按 SHA-256 校验，构建不读取本机临时网格。

高清版在近景按需启用 B2 定版的局部高模和发丝。通过三角形映射读取原骨架和形变。轻量版保留高精度控制件。触摸或较低并发设备默认选节能模式，高清文件可用 `?full` 强制显示。两版的预览图均不参与运动渲染。

## 验证

```powershell
node blender/realtime/scroll/check.cjs
node blender/realtime/scroll/verify.cjs
node blender/realtime/scroll/fit.cjs
node blender/realtime/scroll/export.cjs
```

后三项需要本机 Chrome。依次检查 GLB、配准与碎屏闭合，浏览器输入与反向复原，手脚与接触面的距离，并输出三张实机图。接触检查使用方向盘、挡把和踏板的几何代理，记录扣除手套厚度之前的外表面间距。每版采样 312 个姿态，离开接触面的过渡只检查是否穿入。手脚采用动画和约束，动态服装沿用 B2 烘焙，不运行全身刚体或逐帧布料求解。Windows 的 `--test` 在独立测试窗口中检查桌面挂载流程，不修改当前桌面。
