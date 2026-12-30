# REDLINE · 凝住一秒

**换机器继续制作，请先看 [HANDOFF.md](HANDOFF.md)。** 当前主线是 v4 实时三维原型。人物造型与整车定稿见 [art](art/)，网页中的角色仍待重做。

![白发车手与敞篷车驾驶位近景定稿](art/02-close-up.png)

## 在本地查看

下载或克隆完整项目，用支持 WebGL 的桌面浏览器打开 [index.html](index.html) 和 [review.html](review.html)。这两个入口无需安装 Node、Blender 或其他依赖。若浏览器限制本地文件访问，可在仓库根目录运行下列命令，在浏览器打开 `http://127.0.0.1:8080/redline/`。

```sh
python -m http.server 8080 --bind 127.0.0.1
```

| 页面 | 操作 |
| --- | --- |
| 主画面 | 点击整车、车手、内饰，或按 1、2、3 切换机位。拖动环视，滚轮或双指缩放。Shift 加拖动可平移，Esc 回整车 |
| 时间线 | 拖动底部滑杆或使用播放按钮。空格可播放、暂停，Home 和 End 跳到两端 |
| 设计手记 | 从主画面右上角打开四张静态设定图 |
| 角色校对 | 三机位同步旋转、滚轮缩放，可隐藏眼镜、头发、肩颈。对照灰模、上色、线框检查造型 |

## 当前文件

| 位置 | 用途 |
| --- | --- |
| [art/00-driver.png](art/00-driver.png) | 白发和粗黑方框眼镜的角色设定 |
| [art/01-redline.png](art/01-redline.png) | 整车全景和人车比例参考 |
| [art/02-close-up.png](art/02-close-up.png) | 驾驶位特写和服饰细节 |
| [art/03-departure.png](art/03-departure.png) | 后侧车身、尾灯和光线参考 |
| [art/角色与镜头提示词.md](art/角色与镜头提示词.md) | 出图提示词及中间稿依赖，早期分镜以交接文档中的现方向为准 |
| [models/](models/) | 两个自包含的二进制 glTF 参考网格，Blender 可以直接导入 |
| [src/](src/) | 当前网页源码，包括原型的几何体、材质、相机和交互 |
| [vendor/](vendor/) | Three.js r160 浏览器构建和 [MIT 许可](vendor/three-LICENSE.txt) |
| [tools/](tools/) | 仅导出与检查 GLB 时使用的 Node 脚本 |

## 归档

- [转场小实验](archive/research/disc-transition.html) 和 [通用创作笔记](archive/research/互动网页创作提示词与制作流程.md) 保存早期的交互研究。
- [v1](archive/v1/设计思路与提示词.md) 保留最早的三个构图和提示词。
- [v2](archive/v2/index.html) 保存钥匙交互及无眼镜时期的人物和画面。
- [v3](archive/v3/index.html) 是点火、近景和追车实验。驾驶玩法和连续撞击已放弃。此目录复用两层上方的 art、vendor 文件，请勿只复制归档子目录。

## 复现模型导出

网页运行时直接调用几何生成代码。GLB 是给建模师带走的静态快照，替换 GLB 文件暂时不会改变网页。使用 Node.js 18 或更新版本，在仓库根目录执行以下命令。若只验证现有文件，可跳过最后的导出命令。

```sh
cd redline/tools
npm ci --ignore-scripts
npm run check
npm run export
```

`export` 会重写两个名称以 `-blockout.glb` 结尾的文件。正式模型请以其他文件名保存。导出后可再次运行 `npm run check`，核对各入口本地链接、脚本语法、模型分组、顶点数据和外形尺寸。
