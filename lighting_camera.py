"""电影级光影、局部体积散射丁达尔光束与双画幅运镜相机模块"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def _add_area(name, loc, target, energy, sx, sy, color, spread_deg, col):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.color = color
    ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def _add_spot(name, loc, target, energy, spot_deg, blend, radius, color, col):
    ld = bpy.data.lights.new(name=name, type="SPOT")
    ld.energy = energy
    ld.spot_size = math.radians(spot_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def _add_point(name, loc, energy, radius, color, col):
    ld = bpy.data.lights.new(name=name, type="POINT")
    ld.energy = energy
    ld.shadow_soft_size = radius
    ld.color = color
    obj = bpy.data.objects.new(name, ld)
    col.objects.link(obj)
    obj.location = Vector(loc)
    return obj


def setup_world_and_lighting(scene, lantern_positions):
    """搭建博物馆级冷暖光影与天窗斜射丁达尔体积光柱"""
    col = bpy.data.collections.new("05_Lighting_Atmosphere")
    scene.collection.children.link(col)

    # 1. 深邃夜蓝暮光渐变世界环境（窗外深邃皇家夜蓝，室内保留高反差博物馆暗部层次）
    world = bpy.data.worlds.new("ObservatoryWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.018, 0.036, 0.082, 1.0)
    bg.inputs["Strength"].default_value = 0.24
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 2. 核心金色天窗丁达尔主光束（收紧光锥 26° + 克制能量，拉出清晰金色光柱且绝不洗白暗部）
    _add_spot(
        "Key_OculusGodRay",
        loc=(3.2, 2.0, 16.5),
        target=(-0.2, -0.2, 3.6),
        energy=42000.0,
        spot_deg=28.0,
        blend=0.45,
        radius=0.38,
        color=(1.0, 0.84, 0.56),
        col=col,
    )

    # 3. 东北高拱窗斜射暖金逆光（穿过青铜窗棂在石柱与齿轮上切出暖金侧逆高光）
    _add_spot(
        "Key_WindowSunShaft",
        loc=(11.2, 5.8, 9.0),
        target=(-0.5, -0.3, 3.0),
        energy=18000.0,
        spot_deg=34.0,
        blend=0.42,
        radius=0.55,
        color=(1.0, 0.78, 0.46),
        col=col,
    )

    # 4. 前下克制柔光补面（刚好提亮黄铜刻度与翡翠地球仪纹理，不破坏立体投影）
    _add_area(
        "Fill_FrontWarmSoft",
        loc=(-3.0, -6.2, 3.4),
        target=(0.0, 0.0, 4.0),
        energy=320.0,
        sx=3.2,
        sy=2.8,
        color=(1.0, 0.88, 0.72),
        spread_deg=85,
        col=col,
    )

    # 5. 左侧深冷蓝天光轮廓补光（让深红挂旗、石柱凹槽与旋转楼梯立出冷暖层次）
    _add_area(
        "Rim_CoolArchFill",
        loc=(-6.4, 2.4, 5.2),
        target=(0.4, 0.2, 3.6),
        energy=520.0,
        sx=3.0,
        sy=4.6,
        color=(0.35, 0.62, 1.0),
        spread_deg=82,
        col=col,
    )

    # 6. 6 盏吊灯内置真实暖琥珀点光源（在暗部拱廊与书架区打出温暖烛火氛围）
    for i, pos in enumerate(lantern_positions):
        _add_point(
            f"Lantern_WarmPt_{i:02d}",
            loc=(pos[0], pos[1], pos[2] - 0.12),
            energy=420.0,
            radius=0.20,
            color=(1.0, 0.60, 0.24),
            col=col,
        )

    # 7. 浑天仪正下方柔暖反弹光（模拟抛光石盘金色反光）
    _add_point("Fill_PedestalBounce", loc=(0.0, -0.7, 2.15), energy=150.0, radius=0.45, color=(1.0, 0.74, 0.38), col=col)

    # 8. 极轻薄局部大气体积散射尘埃盒（0.0022 轻柔丁达尔光束，清透不发雾！）
    bm_v = bmesh.new()
    bmesh.ops.create_cube(bm_v, size=1.0, matrix=Matrix.Translation((0, 0, 7.0)) @ Matrix.Diagonal((17.0, 17.0, 14.0, 1.0)))
    mesh_v = bpy.data.meshes.new("Atmosphere_VolumeBox")
    bm_v.to_mesh(mesh_v)
    bm_v.free()
    vol_obj = bpy.data.objects.new("Atmosphere_VolumeBox", mesh_v)
    col.objects.link(vol_obj)
    vol_mat = bpy.data.materials.new("Mat_ObservatoryVolume")
    vol_mat.use_nodes = True
    vnt = vol_mat.node_tree
    vnt.nodes.clear()
    v_out = vnt.nodes.new("ShaderNodeOutputMaterial")
    v_sh = vnt.nodes.new("ShaderNodeVolumePrincipled")
    v_sh.inputs["Color"].default_value = (1.0, 0.90, 0.74, 1.0)
    v_sh.inputs["Density"].default_value = 0.0022
    v_sh.inputs["Anisotropy"].default_value = 0.72
    vnt.links.new(v_sh.outputs["Volume"], v_out.inputs["Volume"])
    vol_obj.data.materials.append(vol_mat)
    vol_obj.display_type = "WIRE"

    return col, vol_obj


def setup_compositor(scene, enabled=True):
    """极克制电影光晕合成器（只在最强黄金高光与暖琥珀灯芯微晕，绝不洗白阴影）"""
    scene.use_nodes = enabled
    if not enabled:
        return
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.mix = -0.58
    glare.threshold = 3.2
    glare.size = 7
    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], comp.inputs["Image"])


def setup_cameras(scene, total_frames=600):
    """创建主 9:16 电影级弧线推进运镜相机 + 2 台高清静帧相机（微距齿轮特写 / 16:9 横幅）"""
    col = bpy.data.collections.new("06_Cameras")
    scene.collection.children.link(col)

    def _make_cam(name, loc, tgt_loc, lens, fstop):
        tgt = bpy.data.objects.new(f"{name}_Target", None)
        col.objects.link(tgt)
        tgt.location = Vector(tgt_loc)
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_start = 0.1
        cd.clip_end = 150.0
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = fstop
        co = bpy.data.objects.new(name, cd)
        col.objects.link(co)
        co.location = Vector(loc)
        tr = co.constraints.new(type="TRACK_TO")
        tr.target = tgt
        tr.track_axis = "TRACK_NEGATIVE_Z"
        tr.up_axis = "UP_Y"
        return co, tgt

    # 1. 主竖屏运镜相机（20mm 建筑广角，同时囊括旋转石阶、深红挂旗、右后齿轮墙、浑天仪与穹顶天窗）
    cam_main, tgt_main = _make_cam("Cam_VerticalHero", loc=(-1.45, -6.95, 2.25), tgt_loc=(0.18, 0.35, 4.35), lens=20.0, fstop=5.0)

    n_keys = 11
    for ki in range(n_keys):
        t = ki / (n_keys - 1)
        frame = 1 + int(round(t * (total_frames - 1)))
        ease = t * t * (3.0 - 2.0 * t)
        ang = math.radians(-105.0 + 44.0 * ease)
        rad = 7.05 - 0.65 * math.sin(ease * math.pi)
        z_cam = 2.20 + 1.75 * ease
        cam_main.location = (math.cos(ang) * rad, math.sin(ang) * rad, z_cam)
        cam_main.keyframe_insert(data_path="location", frame=frame)

        tgt_main.location = (0.15 * (1.0 - ease), 0.25, 4.35 - 0.30 * ease)
        tgt_main.keyframe_insert(data_path="location", frame=frame)

    for o in (cam_main, tgt_main):
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"

    # 2. 微距特写相机（对准浑天仪黄道星座环 + 翡翠地球仪 + 咬合齿轮）
    cam_close, _ = _make_cam("Cam_CloseupHero", loc=(2.45, -3.55, 3.85), tgt_loc=(0.15, 0.10, 4.45), lens=42.0, fstop=2.8)

    # 3. 16:9 宏大宽幅相机（供公众号长文配图与 2.35:1 头图裁剪）
    cam_wide, _ = _make_cam("Cam_Wide16x9", loc=(-1.20, -6.70, 2.35), tgt_loc=(0.10, 0.30, 4.45), lens=22.0, fstop=5.0)

    scene.camera = cam_main
    return col, cam_main, cam_close, cam_wide
