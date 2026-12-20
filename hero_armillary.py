"""视觉主角模块：悬吊巨型多环黄铜浑天仪 + 翡翠星象地球仪 + 顶部悬吊链条与中央驱动基座"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def _link_bm(name, bm, mat, col, smooth=True):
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


def _make_engraved_ring(name, radius, width, radial_thick, n_ticks, mat_body, mat_gold, col, parent=None, tilt=(0, 0, 0), segs=96):
    """生成带双侧滚边与立体度数刻度块的精密黄铜天球环"""
    bm = bmesh.new()
    r_in = radius - radial_thick * 0.5
    r_out = radius + radial_thick * 0.5
    hw = width * 0.5

    # 主矩形倒角环体
    ring_loops = []
    # 8 点微倒角截面
    ch = min(radial_thick, width) * 0.16
    profile = [
        (r_in + ch, -hw),
        (r_out - ch, -hw),
        (r_out, -hw + ch),
        (r_out, hw - ch),
        (r_out - ch, hw),
        (r_in + ch, hw),
        (r_in, hw - ch),
        (r_in, -hw + ch),
    ]
    for si in range(segs):
        ang = (si / segs) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        loop = [bm.verts.new((ca * pr, sa * pr, pz)) for (pr, pz) in profile]
        ring_loops.append(loop)
    plen = len(profile)
    for si in range(segs):
        sn = (si + 1) % segs
        for pi in range(plen):
            pn = (pi + 1) % plen
            bm.faces.new((
                ring_loops[si][pi],
                ring_loops[sn][pi],
                ring_loops[sn][pn],
                ring_loops[si][pn],
            ))
    ring_obj = _link_bm(name, bm, mat_body, col, smooth=True)
    ring_obj.rotation_euler = tilt
    if parent:
        ring_obj.parent = parent
        ring_obj.matrix_parent_inverse = Matrix.Identity(4)

    # 环外缘立体黄金刻度块与铆钉
    if n_ticks > 0:
        bm_t = bmesh.new()
        for i in range(n_ticks):
            ang = (i / n_ticks) * math.tau
            is_major = (i % 6 == 0)
            tick_h = width * (0.72 if is_major else 0.40)
            tick_w = 0.036 if is_major else 0.018
            tick_d = 0.028 if is_major else 0.016
            mat_m = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((r_out + tick_d * 0.4, 0, 0))
            bmesh.ops.create_cube(bm_t, size=1.0, matrix=mat_m @ Matrix.Diagonal((tick_d, tick_w, tick_h, 1.0)))
        ticks_obj = _link_bm(f"{name}_Ticks", bm_t, mat_gold, col, smooth=False)
        ticks_obj.parent = ring_obj
        ticks_obj.matrix_parent_inverse = Matrix.Identity(4)

    return ring_obj


def _make_zodiac_band(name, radius, width, mat_brass, mat_gold, col, parent):
    """倾斜 23.5° 的黄道十二宫宽带环 + 12 枚黄金星座浮雕圆章"""
    band = _make_engraved_ring(
        name, radius=radius, width=width, radial_thick=0.055,
        n_ticks=36, mat_body=mat_brass, mat_gold=mat_gold, col=col,
        parent=parent, tilt=(math.radians(23.5), 0.0, 0.0),
    )
    bm_m = bmesh.new()
    for i in range(12):
        ang = (i / 12.0) * math.tau
        mat_m = (
            Matrix.Rotation(ang, 4, "Z")
            @ Matrix.Translation((radius + 0.038, 0, 0))
            @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        )
        bmesh.ops.create_cone(bm_m, cap_ends=True, cap_tris=False, segments=20, radius1=0.095, radius2=0.082, depth=0.024, matrix=mat_m)
    meds = _link_bm(f"{name}_ZodiacMedallions", bm_m, mat_gold, col, smooth=True)
    meds.parent = band
    meds.matrix_parent_inverse = Matrix.Identity(4)
    return band


def _build_celestial_globe(mats, col, parent):
    """中央古董深翡翠星象地球仪 + 黄金经纬线外笼 + 倾斜地轴"""
    globe_root = bpy.data.objects.new("Armillary_GlobeRoot", None)
    col.objects.link(globe_root)
    globe_root.parent = parent
    globe_root.matrix_parent_inverse = Matrix.Identity(4)
    globe_root.rotation_euler = (math.radians(23.5), 0.0, 0.0)

    # 地球仪本体
    bm_g = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g, u_segments=48, v_segments=32, radius=0.66)
    _link_bm("Celestial_GlobeSphere", bm_g, mats["globe"], col, smooth=True).parent = globe_root

    # 黄金经纬线细框（6 条经圈 + 3 条纬圈）
    bm_c = bmesh.new()
    r_cage = 0.678
    for i in range(6):
        ang = (i / 6.0) * math.pi
        segs = 64
        for s in range(segs):
            t0, t1 = (s / segs) * math.tau, ((s + 1) / segs) * math.tau
            p0 = Matrix.Rotation(ang, 4, "Z") @ Vector((math.cos(t0) * r_cage, 0, math.sin(t0) * r_cage))
            p1 = Matrix.Rotation(ang, 4, "Z") @ Vector((math.cos(t1) * r_cage, 0, math.sin(t1) * r_cage))
            mid = (p0 + p1) * 0.5
            seg_v = p1 - p0
            q = seg_v.normalized().to_track_quat("Z", "X")
            bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((0.016, 0.016, seg_v.length * 1.08, 1.0)))
    for lat_deg in (-30, 0, 30):
        lat = math.radians(lat_deg)
        rr = r_cage * math.cos(lat)
        zz = r_cage * math.sin(lat)
        segs = 64
        for s in range(segs):
            a0, a1 = (s / segs) * math.tau, ((s + 1) / segs) * math.tau
            p0 = Vector((math.cos(a0) * rr, math.sin(a0) * rr, zz))
            p1 = Vector((math.cos(a1) * rr, math.sin(a1) * rr, zz))
            mid = (p0 + p1) * 0.5
            ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
            bmesh.ops.create_cube(bm_c, size=1.0, matrix=Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal(((p1 - p0).length * 1.08, 0.018, 0.018, 1.0)))
    # 贯穿南北极黄金主轴与两端饰尖
    bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=20, radius1=0.032, radius2=0.032, depth=3.75)
    for sgn in (-1.0, 1.0):
        bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=20, radius1=0.085, radius2=0.008, depth=0.34, matrix=Matrix.Translation((0, 0, sgn * 1.98)) @ Matrix.Rotation(0 if sgn > 0 else math.pi, 4, "X"))
    cage = _link_bm("Celestial_GlobeCage", bm_c, mats["gold"], col, smooth=True)
    cage.parent = globe_root
    cage.matrix_parent_inverse = Matrix.Identity(4)

    # 3 颗绕轨小行星黄铜圆球（嵌在细支臂上）
    bm_p = bmesh.new()
    for rad, ang_deg, z_off, sz in ((1.02, 35, 0.26, 0.095), (1.18, 170, -0.22, 0.075), (0.94, 285, 0.14, 0.065)):
        ang = math.radians(ang_deg)
        px, py = math.cos(ang) * rad, math.sin(ang) * rad
        bmesh.ops.create_uvsphere(bm_p, u_segments=20, v_segments=14, radius=sz, matrix=Matrix.Translation((px, py, z_off)))
        # 连接支臂
        p_end = Vector((px, py, z_off))
        p_mid = p_end * 0.5
        q = p_end.normalized().to_track_quat("Z", "X")
        bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation(p_mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((0.016, 0.016, p_end.length, 1.0)))
    planets = _link_bm("Celestial_OrbitPlanets", bm_p, mats["gold"], col, smooth=True)
    planets.parent = globe_root
    planets.matrix_parent_inverse = Matrix.Identity(4)

    return globe_root


def _build_suspension_and_pedestal(mats, col, center_z=4.55):
    """悬吊浑天仪的顶部三股锁链与下方的古典青铜/黄铜驱动圆台底座"""
    # 1. 顶部悬吊系统（从 Z = 14.2m 天窗十字梁垂至浑天仪顶部 Z = 7.05m）
    bm_s = bmesh.new()
    # 主中心吊杆 + 顶部差速圆盘
    bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=24, radius1=0.065, radius2=0.065, depth=7.15, matrix=Matrix.Translation((0, 0, 10.65)))
    bmesh.ops.create_cone(bm_s, cap_ends=True, cap_tris=False, segments=32, radius1=0.52, radius2=0.38, depth=0.36, matrix=Matrix.Translation((0, 0, 7.12)))
    # 3 条斜拉装饰铜链环（增加仰拍机械仪式感）
    for ci in range(3):
        ang = (ci / 3.0) * math.tau + math.radians(30)
        p_top = Vector((math.cos(ang) * 1.45, math.sin(ang) * 1.45, 14.15))
        p_bot = Vector((math.cos(ang) * 0.42, math.sin(ang) * 0.42, 7.18))
        vec = p_top - p_bot
        n_links = 28
        for li in range(n_links):
            t = (li + 0.5) / n_links
            pos = p_bot + vec * t
            q = vec.normalized().to_track_quat("Z", "X")
            rot_alt = Matrix.Rotation(math.pi * 0.5 if li % 2 else 0.0, 4, "Z")
            bmesh.ops.create_cube(
                bm_s, size=1.0,
                matrix=Matrix.Translation(pos) @ q.to_matrix().to_4x4() @ rot_alt @ Matrix.Diagonal((0.065, 0.025, 0.24, 1.0)),
            )
    _link_bm("Armillary_SuspensionRig", bm_s, mats["bronze"], col, smooth=True)

    # 2. 中央地面高台上的八角青铜机械基座（Z = 0.44 -> 2.02m，向上托举视觉重心）
    bm_p = bmesh.new()
    # 基座底盘与柱身
    bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=8, radius1=1.42, radius2=1.24, depth=0.34, matrix=Matrix.Translation((0, 0, 0.61)))
    bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=24, radius1=0.86, radius2=0.74, depth=0.72, matrix=Matrix.Translation((0, 0, 1.14)))
    bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=32, radius1=1.08, radius2=0.98, depth=0.22, matrix=Matrix.Translation((0, 0, 1.58)))
    # 4 条平滑连续放样弧形青铜托臂（12 棱圆角截面沿光滑弧线放样 24 段，彻底消除竹节拼接感）
    for ai in range(4):
        ang = (ai / 4.0) * math.tau + math.radians(45)
        ca, sa = math.cos(ang), math.sin(ang)
        n_seg = 24
        prof_n = 12
        rings_v = []
        pts_curve = []
        for s in range(n_seg + 1):
            t = s / n_seg
            r = 0.72 + 1.24 * math.sin(t * math.pi * 0.62)
            z = 1.05 + 1.48 * (t ** 1.12)
            pts_curve.append(Vector((ca * r, sa * r, z)))
        for s in range(n_seg + 1):
            t = s / n_seg
            p = pts_curve[s]
            tan = (pts_curve[min(s + 1, n_seg)] - pts_curve[max(s - 1, 0)]).normalized()
            side = Vector((-sa, ca, 0.0)).normalized()
            binorm = tan.cross(side).normalized()
            rad_tube = 0.082 * (1.0 - 0.25 * t)
            loop = []
            for pi in range(prof_n):
                pa = (pi / prof_n) * math.tau
                vpos = p + side * (math.cos(pa) * rad_tube * 0.85) + binorm * (math.sin(pa) * rad_tube * 1.15)
                loop.append(bm_p.verts.new(vpos))
            rings_v.append(loop)
        for s in range(n_seg):
            for pi in range(prof_n):
                pn = (pi + 1) % prof_n
                bm_p.faces.new((rings_v[s][pi], rings_v[s][pn], rings_v[s + 1][pn], rings_v[s + 1][pi]))
        # 末端平滑封口圆球托爪
        bmesh.ops.create_uvsphere(bm_p, u_segments=16, v_segments=12, radius=0.095, matrix=Matrix.Translation(pts_curve[-1]))
    _link_bm("Armillary_PedestalBase", bm_p, mats["bronze"], col, smooth=True)

    # 基座黄铜饰环与指南针顶盘
    bm_g = bmesh.new()
    bmesh.ops.create_cone(bm_g, cap_ends=True, cap_tris=False, segments=48, radius1=1.04, radius2=1.04, depth=0.08, matrix=Matrix.Translation((0, 0, 1.72)))
    bmesh.ops.create_cone(bm_g, cap_ends=True, cap_tris=False, segments=32, radius1=0.22, radius2=0.06, depth=0.38, matrix=Matrix.Translation((0, 0, 1.94)))
    _link_bm("Armillary_PedestalBrassTop", bm_g, mats["brass"], col, smooth=True)


def build_armillary(mats, total_frames=600):
    """构建悬吊巨型黄铜浑天仪并写入 60fps 丝滑多轴嵌套旋转动画"""
    col = bpy.data.collections.new("02_Hero_ArmillarySphere")
    bpy.context.scene.collection.children.link(col)

    center_z = 4.55
    _build_suspension_and_pedestal(mats, col, center_z=center_z)

    root = bpy.data.objects.new("Armillary_CenterRoot", None)
    col.objects.link(root)
    root.location = (0.0, 0.0, center_z)

    # 1. 最外层固定子午环（竖直，R = 2.42m）
    outer_meridian = _make_engraved_ring(
        "Armillary_OuterMeridian", radius=2.42, width=0.18, radial_thick=0.11,
        n_ticks=72, mat_body=mats["brass"], mat_gold=mats["gold"], col=col,
        parent=root, tilt=(math.pi * 0.5, 0.0, math.radians(15)),
    )
    # 2. 外层水平赤道托环（R = 2.24m）
    horizon_ring = _make_engraved_ring(
        "Armillary_HorizonRing", radius=2.24, width=0.16, radial_thick=0.10,
        n_ticks=72, mat_body=mats["bronze"], mat_gold=mats["gold"], col=col,
        parent=root, tilt=(0.0, 0.0, 0.0),
    )

    # 3. 动态旋转支架（绕 Z 轴优雅旋转）
    rot_outer = bpy.data.objects.new("Armillary_RotOuter", None)
    col.objects.link(rot_outer)
    rot_outer.parent = root
    rot_outer.matrix_parent_inverse = Matrix.Identity(4)

    _make_engraved_ring(
        "Armillary_Ring_A", radius=2.04, width=0.15, radial_thick=0.085,
        n_ticks=60, mat_body=mats["brass"], mat_gold=mats["gold"], col=col,
        parent=rot_outer, tilt=(math.radians(90), 0.0, 0.0),
    )
    _make_engraved_ring(
        "Armillary_Ring_B", radius=2.02, width=0.13, radial_thick=0.08,
        n_ticks=48, mat_body=mats["brass"], mat_gold=mats["gold"], col=col,
        parent=rot_outer, tilt=(math.radians(90), 0.0, math.radians(90)),
    )
    _make_zodiac_band(
        "Armillary_ZodiacBand", radius=1.84, width=0.28,
        mat_brass=mats["brass"], mat_gold=mats["gold"], col=col, parent=rot_outer,
    )

    # 4. 二级反向旋转内环组
    rot_inner = bpy.data.objects.new("Armillary_RotInner", None)
    col.objects.link(rot_inner)
    rot_inner.parent = root
    rot_inner.matrix_parent_inverse = Matrix.Identity(4)
    _make_engraved_ring(
        "Armillary_InnerRing_C", radius=1.52, width=0.12, radial_thick=0.07,
        n_ticks=48, mat_body=mats["gold"], mat_gold=mats["brass"], col=col,
        parent=rot_inner, tilt=(math.radians(66.5), math.radians(18), 0.0),
    )
    _make_engraved_ring(
        "Armillary_InnerRing_D", radius=1.28, width=0.10, radial_thick=0.06,
        n_ticks=36, mat_body=mats["brass"], mat_gold=mats["gold"], col=col,
        parent=rot_inner, tilt=(math.radians(-42), math.radians(32), 0.0),
    )

    # 5. 中央星象地球仪（独立自转）
    globe_root = _build_celestial_globe(mats, col, parent=root)

    # 写入严格匀速线性关键帧（机械天文仪器的精密节奏）
    anim_specs = [
        (rot_outer, (0.0, 0.0, 0.0), (0.0, 0.0, math.radians(95.0))),
        (rot_inner, (0.0, 0.0, math.radians(10.0)), (math.radians(42.0), 0.0, math.radians(-115.0))),
        (globe_root, (math.radians(23.5), 0.0, 0.0), (math.radians(23.5), 0.0, math.radians(150.0))),
    ]
    for obj, r0, r1 in anim_specs:
        obj.rotation_euler = r0
        obj.keyframe_insert(data_path="rotation_euler", frame=1)
        obj.rotation_euler = r1
        obj.keyframe_insert(data_path="rotation_euler", frame=total_frames)
        if obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    return col, root
