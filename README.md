# blender-code-observatory

0.54 秒建出 10.8 万个三角面。不买一个外部模型，也不贴一张外部贴图。

这是微信公众号「老王AI观察室」实测长文《0 外部模型，用 Gemini 4 Neon + Blender 纯代码建一座 3D 天文台》的配套开源工程。整座古典黄铜星盘天文台共 136 个对象、19 套材质，全部由 7 个 Python 脚本调用 Blender 原生 `bpy` 与 `bmesh` 现场算出来。

不想跑命令行的话，仓库里已经带了总装好的 `observatory_ep10.blend`（4.86 MB）。用 Blender 4.2 LTS 双击就能直接打开看网格和材质节点。

## 7 个模块分工

- `observatory_ep10.blend`：总装生成的成品工程文件
- `mat_library.py`：19 套程序化材质，外加线框与石膏白模两套检视材质（已设 `use_fake_user = True` 防存盘被清）
- `arch_rotunda.py`：大堂主体，含 12 根凹槽罗马柱、24 道拱券、72 根瓶形栏杆与采光穹顶
- `hero_armillary.py`：中央 5 层嵌套黄铜浑天仪、翡翠地球仪与 4 条放样青铜托臂
- `mech_gears_stairs.py`：按齿数比反向啮合的梯形齿镂空齿轮组，外加 30 级旋转石阶
- `props_observatory.py`：6 面波纹挂旗、240 多本随机尺寸古籍、望远镜与六角吊灯
- `lighting_camera.py`：天窗丁达尔体积光（AgX 色彩管理）及竖屏、特写、16:9 三台相机
- `build_observatory.py`：无头命令行总装与四态渲染入口

## 本地复现命令

需安装 **Blender 4.2 LTS** 或更高版本。脚本会自动开启 NVIDIA OptiX / CUDA 显卡加速，没独显会回退 CPU。

### 1. 从零总装 `.blend` 并跑 4 态视觉门禁静帧（先跑这条）

```bash
blender -b -P build_observatory.py -- --mode gate --out ./output
```

跑完只要十来秒。`./output` 下会吐出同机位的 `gate_01_wireframe.png`（线框）、`gate_02_clay.png`（白模查穿模）、`gate_03_material.png`（素光）、`gate_04_cycles.png`（体积光追）以及统计账单 `metrics.json`。

### 2. 导出 16:9 宽屏四态对照静帧

```bash
blender -b -P build_observatory.py -- --mode stills --out ./output
```

### 3. 分阶段渲染 60fps 同轨视频（MP4）

肉眼查完白模没穿模、光追没过曝，再开跑正式序列：

```bash
blender -b -P build_observatory.py -- --mode pass --pass-name wireframe --start 1 --end 240 --out ./output
blender -b -P build_observatory.py -- --mode pass --pass-name clay --start 1 --end 360 --out ./output
blender -b -P build_observatory.py -- --mode pass --pass-name material --start 1 --end 180 --out ./output
blender -b -P build_observatory.py -- --mode pass --pass-name cycles --start 1 --end 480 --samples 36 --out ./output
```