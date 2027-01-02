# REDLINE 车辆与座舱

[网页入口](../index.html)使用 Three.js 在启动时构建车辆。基准尺寸来自 `models/redline-blockout.glb`，成车前后防撞块外缘相距 4.665 米。驾驶员沿用原有 V1 绑定和手脚姿势。新车采用深黑车漆、朱红腰线、酒红软包和镀镍饰件，配色与轮廓见[正面参考](../art/01-redline.png)、[驾驶舱参考](../art/02-close-up.png)和[车尾参考](../art/03-departure.png)。

## 看材质和造型

直接打开[双光源材质页](car-materials.html)，切换座舱皮革、内饰材质、车身与车轮。材质取自实时车辆，第一排用中性棚灯，第二排使用红色环境。色号对应基础染色，最终像素还包含纹理、朝向和反光。实车的高光走向、阴影与边缘接触要回到网页中拖动视角检查。

| 位置 | 实现 | 重点查看 |
| --- | --- | --- |
| 前围与尾厢 | [roadster.js](../src/roadster.js)、[coachwork.js](../src/coachwork.js) | 机盖闭合缝、灯下立面、尾板横向转折、前后杠的窄倒角与支撑 |
| 灯具和格栅 | [coachwork.js](../src/coachwork.js) | 凹入的灯座、玻璃纹路、反射杯、支架与进气叶片的前后关系 |
| 车门与轮拱 | [coachwork.js](../src/coachwork.js)、[set.js](../src/set.js) | 漆面上的细红线、把手指窝、轮拱翻边、胎肩与轮胎接地 |
| 座椅与门板 | [upholstery.js](../src/upholstery.js) | 七道压褶、滚边、织物椅背、门内拉手和摇窗柄 |
| 仪表与地台 | [cockpit.js](../src/cockpit.js)、[dials.js](../src/dials.js) | 有纵深的仪表与表镜、拨杆铭牌、风口、手套箱、手刹和左右脚舱 |
| 表面与光照 | [atelier.js](../src/atelier.js)、[studio.js](../src/studio.js) | 黑漆长条反光、哑光胎壁、金属粗糙度、木纹方向、缝线和皮纹尺度 |

仪表台沿车宽、门板与中控沿车长、方向盘木圈沿周向展开。木饰采用 [Poly Haven Dark Wood](https://polyhaven.com/a/dark_wood) 的漫反射、OpenGL 法线与 ARM 贴图。皮革的局部纹理取自 Brown Leather，底色由座椅、门板等部件单独指定。三组原始素材与 [CC0 许可见贴图目录](../textures/README.md)。头灯的三脚支撑参考 [Lucas PL700 的历史灯具资料](https://mgaguru.com/mgtech/accessories/pdf/PL700.pdf)，网页使用本项目的原创尺寸和几何。

## 在 redline 目录下验证

需要 Node.js 18 或更高版本，以及 Python 3.10 或更高版本。首次安装工具依赖后执行以下命令。PowerShell 禁用 npm 脚本时可使用 `npm.cmd`。

```sh
npm --prefix tools ci
node tools/check-car.mjs
npm --prefix tools run check
```

专用检查用射线采样把手与钣金、风口与门框、腰线与车身、V1 鞋底与踏板。结果是当前静态姿势下的局部距离。车身和内饰共 75 个绘制批次，含实例化缝线约 59.75 万个三角形。相同侧的前后轮共享网格，转动独立。独立几何及实例缓冲共约 14 MiB，未计角色、材质贴图、渲染目标和玻璃碎片。浏览器实际帧率受显卡、像素数与镜头内容影响。

## 离线包与 Blender 参考

更新原始 JPG 后重新生成内嵌的九张贴图。打包程序会检查它们和每个单文件的资源数量。

```sh
python tools/maps.py
python tools/pack-web.py dist/REDLINE-Car-Preview.html
python tools/pack-web.py --wallpaper dist/REDLINE-Car-Wallpaper.html
```

网页支持整车、内饰、环视缩放与破镜。壁纸 HTML 可在本地浏览器用鼠标查看视差效果，按 V 选景，按 1 切整车，按 3 进入驾驶舱，按 0 看脚舱。安装到 Windows 桌面需要项目的壁纸宿主。当前保留 V1 角色和原来的选景缩略图，注重实车造型检查。

Windows x64 便携版沿用 [wallpaper/build.py](../wallpaper/build.py) 编译的宿主与 [pack-collection.py](pack-collection.py) 的九文件清单。完整解压后先打开 `Preview.exe`。要放到桌面图标后，再使用托盘菜单或启动 `REDLINE.exe`。单独取出 EXE 会缺少同目录的网页和运行库。

若需更新 Blender 对位参考，以下命令会重建 `blender/scratch/` 中的 `shell.glb`、`trim.glb`、`registration.png` 和 `instruments.png`。

```sh
node tools/build-shell.mjs
node tools/build-cabin.mjs
```

导出文件保留尺寸、材质分组和基础表面，网页的玻璃反光、轮胎细纹、接触阴影、后视镜和动态高光仍由 WebGL 实时计算。车门、手刹、锁扣等为静态实物细节。本轮未增加驾驶控制或改变车手动作。
