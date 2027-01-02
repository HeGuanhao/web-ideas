# REDLINE 2.0 · Blender 定版工程

在 Blender 5.3.1 制作。点击名称直接下载对应的独立工程，无需安装 Git LFS。原件放在 GitHub Release，仓库保留预览、配准数据与 SHA-256 记录。

| 项目 | 检查画面 |
| --- | --- |
| [头部灰模](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-head-v2-athlete.blend) | [头部三视图](previews/head-three.png) |
| [全身灰模 B](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-standing-b-hands.blend) | [全身](previews/body-three.png) · [皮手套](previews/hands.png) |
| [整车](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/roadster-v2.blend) | [六视图](previews/car-six.png) · [仪表](previews/controls.png) · [挡杆](previews/cabinet.png) |
| [坐姿绑定](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-cruise-b2.blend) | 第 1 帧为站姿，第 49 帧为坐姿 |
| [驾驶动作和踏板台架](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-cruise-b2-motion.blend) | [第 61 至 252 帧的动作说明](../blender/acting/README.md) |
| [人车合模](https://github.com/HeGuanhao/web-ideas/releases/download/redline-v2.0.0/driver-v2-b2-roadster.blend) | [第 131 帧整车](previews/orbit-six.png) · [车手近景](previews/driver-six.png) |

[下载清单](release.json) · [头部记录](head-v2.lock.json) · [全身记录](body-v2.lock.json) · [车辆记录](car-v2.proof.json) · [合模记录](ensemble-v2.lock.json)

本地双击 `index.html` 查看定版图。若要批量恢复源工程，从 `redline` 运行 `python masters/restore.py`，也可在命令后加单个文件名。脚本按清单核对校验值，不覆盖已改动的文件。仅打包网页或壁纸无需下载这些工程。
