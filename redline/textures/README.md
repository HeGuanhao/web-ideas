# 皮革、针织与车内木饰

使用 Poly Haven 的 [Brown Leather](https://polyhaven.com/a/brown_leather) 和 [Knitted Fleece](https://polyhaven.com/a/knitted_fleece)，资产按 [CC0](https://polyhaven.com/license) 提供。每组包含 1K 漫反射、OpenGL 法线与 ARM 合并图。文件名里的 arm 三通道依次表示遮蔽、粗糙度和金属度。

## 使用

- 夹克按裁片的米制 UV 展开。针织每米重复约 3 次，条纹和主体沿用同一纹理方向。
- 皮手套按静止姿态投影，手指侧面与手背交界处混合三个方向。手套每米约 5.25 次，驾驶座用更大的皮纹。
- 漫反射照片提供局部明暗。染色、粗糙度的响应范围和红色边光由材质控制。WebGL 中的粗糙度与法线按非颜色数据读取。
- 网页通过 `maps.js` 内嵌九张原图，双击本地 HTML 时无需额外服务器。更新图像后从 redline 运行 `python tools/maps.py` 再打包。V1 Blender 彩色工程中已打包原有的六张皮革和针织贴图。

## 车内木饰

[Dark Wood](https://polyhaven.com/a/dark_wood) 由 Dimitrios Savva 拍摄、Rico Cilliers 制作无缝纹理、Dario Barresi 烘焙，按 Poly Haven 的 [CC0 许可](https://polyhaven.com/license) 提供。这里保留原始 1K JPG [漫反射](dark_wood_Diffuse.jpg)、[OpenGL 法线](dark_wood_nor_gl.jpg) 和 [ARM](dark_wood_arm.jpg)。这组贴图在原站覆盖宽度为 2 米，车内按小面积饰件缩小纹理尺度。仪表台沿车宽、门板及中控沿车长展开，方向盘沿圆周展开。木饰面的清漆反光、染色及细微起伏由网页材质独立控制。

原始概念图见 [art](../art/)。车身、发束、眉毛、仪表和饰件均由本项目的几何、着色器或绘图代码构建。
