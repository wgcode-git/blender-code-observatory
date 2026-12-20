"""机械传动模块：精确渐开线齿牙黄铜齿轮组（严格按齿数比咬合旋转）+ 古典弧形旋转石阶"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def _link_bm(name, bm, mat, col, smooth=False):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def create_precision_gear(name, teeth=24, module=0.055, thickness=0.10, spokes=6, mat=None, col=None, location=(0, 0, 0), rotation=(0, 0, 0)):
    """用 bmesh 生成真实梯形/渐开线齿牙 + 镂空辐条 + 中心轴套的精密机械齿轮"""
    bm = bmesh.new()
    pitch_r = (teeth * module) * 0.5
    root_r = pitch_r - 1.15 * module
    tip_r = pitch_r + 0.95 * module
    rim_in = max(root_r * 0.72, 0.14)
    hub_r = max(root_r * 0.28, 0.08)
    ht = thickness * 0.5

    # 1. 外轮圈 + 真实齿牙（每齿 4 个轮廓点，环绕一周后上下封口并挤出厚度）
    outer_pts = []
    inner_pts = []
    step = math.tau / teeth
    for i in range(teeth):
        base = i * step
        angles = (
            (base + step * 0.00, root_r),
            (base + step * 0.18, root_r),
            (base + step * 0.28, tip_r),
            (base + step * 0.54, tip_r),
            (base + step * 0.64, root_r),
        )
        for ang, rad in angles:
            outer_pts.append((math.cos(ang) * rad, math.sin(ang) * rad))
            inner_pts.append((math.cos(ang) * rim_in, math.sin(ang) * rim_in))

    n = len(outer_pts)
    top_out = [bm.verts.new((x, y, ht)) for (x, y) in outer_pts]
    bot_out = [bm.verts.new((x, y, -ht)) for (x, y) in outer_pts]
    top_in = [bm.verts.new((x, y, ht)) for (x, y) in inner_pts]
    bot_in = [bm.verts.new((x, y, -ht)) for (x, y) in inner_pts]

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((top_in[i], top_out[i], top_out[j], top_in[j]))
        bm.faces.new((bot_in[j], bot_out[j], bot_out[i], bot_in[i]))
        bm.faces.new((top_out[i], bot_out[i], bot_out[j], top_out[j]))
        bm.faces.new((top_in[j], bot_in[j], bot_in[i], top_in[i]))

    # 2. 中心加厚轴毂
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=24,
        radius1=hub_r, radius2=hub_r, depth=thickness * 1.45,
    )
    # 3. 镂空装饰辐条
    spoke_len = rim_in - hub_r + 0.04
    spoke_w = max(thickness * 0.72, 0.055)
    for si in range(spokes):
        ang = (si / spokes) * math.tau
        mid_r = (hub_r + rim_in) * 0.5
        m = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((mid_r, 0, 0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((spoke_len, spoke_w, thickness * 0.65, 1.0)))

    obj = _link_bm(name, bm, mat, col, smooth=False)
    obj.location = location
    obj.rotation_euler = rotation
    return obj, pitch_r


def _animate_spin(obj, axis_idx, deg_start, deg_end, total_frames):
    r0 = list(obj.rotation_euler)
    r0[axis_idx] = math.radians(deg_start)
    obj.rotation_euler = tuple(r0)
    obj.keyframe_insert(data_path="rotation_euler", frame=1)
    r1 = list(obj.rotation_euler)
    r1[axis_idx] = math.radians(deg_end)
    obj.rotation_euler = tuple(r1)
    obj.keyframe_insert(data_path="rotation_euler", frame=total_frames)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def _build_spiral_staircase(mats, col):
    """左侧拱廊内侧盘旋上升的古典弧形石阶 + 青铜栏杆扶手（Z = 0 -> 6.45m）"""
    bm_st = bmesh.new()
    bm_rail = bmesh.new()
    n_steps = 30
    r_in = 5.45
    r_out = 6.95
    a_start = math.radians(218.0)
    a_end = math.radians(156.0)
    z_total = 6.45

    handrail_pts = []
    for i in range(n_steps):
        t = i / n_steps
        a0 = a_start + (a_end - a_start) * (i / n_steps)
        a1 = a_start + (a_end - a_start) * ((i + 1) / n_steps)
        z_top = (i + 1) * (z_total / n_steps)
        z_bot = max(0.0, z_top - 0.34)
        pts = [
            bm_st.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z_bot)),
            bm_st.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z_bot)),
            bm_st.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z_bot)),
            bm_st.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z_bot)),
            bm_st.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z_top)),
            bm_st.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z_top)),
            bm_st.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z_top)),
            bm_st.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z_top)),
        ]
        bm_st.faces.new((pts[0], pts[1], pts[2], pts[3]))
        bm_st.faces.new((pts[4], pts[7], pts[6], pts[5]))
        bm_st.faces.new((pts[0], pts[4], pts[5], pts[1]))
        bm_st.faces.new((pts[2], pts[6], pts[7], pts[3]))
        bm_st.faces.new((pts[0], pts[3], pts[7], pts[4]))
        bm_st.faces.new((pts[1], pts[5], pts[6], pts[2]))

        # 内侧立柱与扶手点
        am = (a0 + a1) * 0.5
        rx, ry = math.cos(am) * (r_in + 0.08), math.sin(am) * (r_in + 0.08)
        bmesh.ops.create_cone(
            bm_rail, cap_ends=True, cap_tris=False, segments=10,
            radius1=0.028, radius2=0.022, depth=0.98,
            matrix=Matrix.Translation((rx, ry, z_top + 0.49)),
        )
        handrail_pts.append(Vector((rx, ry, z_top + 0.98)))

    # 连续弯曲青铜扶手
    for i in range(len(handrail_pts) - 1):
        p0, p1 = handrail_pts[i], handrail_pts[i + 1]
        mid = (p0 + p1) * 0.5
        dv = p1 - p0
        q = dv.normalized().to_track_quat("Z", "X")
        bmesh.ops.create_cube(
            bm_rail, size=1.0,
            matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((0.085, 0.065, dv.length * 1.15, 1.0)),
        )

    _link_bm("Staircase_StoneSteps", bm_st, mats["limestone"], col, smooth=False)
    _link_bm("Staircase_BronzeRail", bm_rail, mats["bronze"], col, smooth=True)


def build_gears_and_stairs(mats, total_frames=600):
    """构建中央台面咬合齿轮组、后方立式机械传动齿轮塔与左侧旋转石阶"""
    col = bpy.data.collections.new("03_Mechanics_GearsAndStairs")
    bpy.context.scene.collection.children.link(col)

    # 1. 中央圆台水平啮合齿轮组（环绕中央基座，仰拍/中景清晰可见）
    mod = 0.055
    # 主大齿轮（绕基座，36 齿，Z = 0.52m）
    g_main, r_main = create_precision_gear(
        "Gear_CenterBase_36T", teeth=36, module=mod, thickness=0.11, spokes=8,
        mat=mats["brass"], col=col, location=(0.0, 0.0, 0.52),
    )
    _animate_spin(g_main, 2, 0.0, 120.0, total_frames)

    # 3 枚外围啮合行星齿轮（18 齿，严格按节圆半径和定位，2 倍速反转！）
    t_sat = 18
    r_sat = (t_sat * mod) * 0.5
    dist = r_main + r_sat
    for idx, deg in enumerate((-42, 78, 198)):
        ang = math.radians(deg)
        gx, gy = math.cos(ang) * dist, math.sin(ang) * dist
        gs, _ = create_precision_gear(
            f"Gear_Planet_{idx}_18T", teeth=t_sat, module=mod, thickness=0.10, spokes=5,
            mat=mats["gold"] if idx == 0 else mats["brass"], col=col, location=(gx, gy, 0.52),
        )
        # 严格按齿数比 36/18 = 2 倍速反转，并对齐半齿相位防碰齿
        phase = 10.0
        _animate_spin(gs, 2, phase, phase - 240.0, total_frames)

    # 2. 右后方宏伟立式黄铜天文时钟齿轮墙（紧邻前景视线右侧，大幅提升画面机械奇观感）
    tower_root = bpy.data.objects.new("GearTower_Right", None)
    col.objects.link(tower_root)
    tower_root.location = (3.45, 2.35, 0.0)
    tower_root.rotation_euler = (0.0, 0.0, math.radians(-38.0))

    # 立式支架青铜龙门架
    bm_fr = bmesh.new()
    for sx in (-1.35, 1.35):
        bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((sx, 0, 2.45)) @ Matrix.Diagonal((0.18, 0.24, 4.9, 1.0)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((0, 0, 4.85)) @ Matrix.Diagonal((3.0, 0.30, 0.22, 1.0)))
    bmesh.ops.create_cube(bm_fr, size=1.0, matrix=Matrix.Translation((0, 0, 0.14)) @ Matrix.Diagonal((3.2, 0.65, 0.28, 1.0)))
    fr = _link_bm("GearTower_Frame", bm_fr, mats["bronze"], col, smooth=False)
    fr.parent = tower_root
    fr.matrix_parent_inverse = Matrix.Identity(4)

    # 4 枚竖立在 XZ 平面的咬合大齿轮（绕局部 Y 轴旋转）
    v_mod = 0.068
    g1_t, g2_t, g3_t, g4_t = 32, 20, 16, 24
    r1 = g1_t * v_mod * 0.5
    r2 = g2_t * v_mod * 0.5
    r3 = g3_t * v_mod * 0.5
    r4 = g4_t * v_mod * 0.5

    # 齿轮 1（下左主轮）
    p1 = Vector((-0.38, -0.02, 1.85))
    # 齿轮 2（右上咬合）
    ang12 = math.radians(48)
    p2 = p1 + Vector((math.cos(ang12) * (r1 + r2), 0.0, math.sin(ang12) * (r1 + r2)))
    # 齿轮 3（上左咬合齿轮 2）
    ang23 = math.radians(152)
    p3 = p2 + Vector((math.cos(ang23) * (r2 + r3), 0.0, math.sin(ang23) * (r2 + r3)))
    # 齿轮 4（前层偏置同轴大轮）
    p4 = p1 + Vector((0.0, -0.18, 0.0))

    specs = [
        ("TowerGear_01_32T", g1_t, p1, mats["brass"], 0.0, 90.0, 6),
        ("TowerGear_02_20T", g2_t, p2, mats["gold"], 9.0, 9.0 - 90.0 * (g1_t / g2_t), 5),
        ("TowerGear_03_16T", g3_t, p3, mats["brass"], 11.25, 11.25 + 90.0 * (g1_t / g3_t), 4),
        ("TowerGear_04_24T", g4_t, p4, mats["bronze"], 0.0, 90.0, 6),
    ]
    for gname, teeth, pos, mat, d0, d1, spk in specs:
        g_obj, _ = create_precision_gear(
            gname, teeth=teeth, module=v_mod, thickness=0.11, spokes=spk,
            mat=mat, col=col, location=pos, rotation=(math.pi * 0.5, 0.0, 0.0),
        )
        g_obj.parent = tower_root
        g_obj.matrix_parent_inverse = Matrix.Identity(4)
        # 绕局部 Y 轴旋转需转到自身 Z（因为已绕 X 旋转 90°）：用空父物体承载旋转最干净不万向锁
        pivot = bpy.data.objects.new(f"{gname}_Pivot", None)
        col.objects.link(pivot)
        pivot.parent = tower_root
        pivot.matrix_parent_inverse = Matrix.Identity(4)
        pivot.location = pos
        pivot.rotation_euler = (math.pi * 0.5, 0.0, 0.0)
        g_obj.parent = pivot
        g_obj.matrix_parent_inverse = Matrix.Identity(4)
        g_obj.location = (0, 0, 0)
        g_obj.rotation_euler = (0, 0, 0)
        _animate_spin(g_obj, 2, d0, d1, total_frames)

    # 3. 左侧优雅旋转石阶
    _build_spiral_staircase(mats, col)
    return col
