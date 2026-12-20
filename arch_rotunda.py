"""古典圆形石拱廊与穹顶天窗建筑模块（全 bmesh 程序化生成，含凹槽石柱、真拱券、二层栏杆、沉陷藻井穹顶）"""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def _link_mesh(name, bm, mat, collection):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def _set_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


def _build_fluted_column(name, x, y, z0, height, radius, mat, col, flutes=16):
    """生成带真实 16 道竖直凹槽与柱础柱头的古典石柱"""
    bm = bmesh.new()
    # 1. 方形石柱础
    b_h = 0.28
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Translation((0, 0, b_h * 0.5)) @ Matrix.Diagonal((radius * 2.75, radius * 2.75, b_h, 1.0)),
    )
    # 2. 双层圆形线脚底座
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32,
        radius1=radius * 1.32, radius2=radius * 1.18, depth=0.18,
        matrix=Matrix.Translation((0, 0, b_h + 0.09)),
    )
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32,
        radius1=radius * 1.14, radius2=radius * 1.04, depth=0.14,
        matrix=Matrix.Translation((0, 0, b_h + 0.25)),
    )
    # 3. 真实凹槽柱身（48 棱星波截面沿 Z 挤出并微收分）
    shaft_z0 = b_h + 0.32
    shaft_h = height - 0.88
    segs = flutes * 3
    rings = 6
    ring_verts = []
    for ri in range(rings + 1):
        t = ri / rings
        z = shaft_z0 + t * shaft_h
        taper = 1.0 - 0.09 * (t ** 1.2)
        verts = []
        for si in range(segs):
            ang = (si / segs) * math.tau
            flute_phase = (si % 3)
            r_mod = 0.91 if flute_phase == 1 else 1.0
            r = radius * taper * r_mod
            verts.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, z)))
        ring_verts.append(verts)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            bm.faces.new((
                ring_verts[ri][si],
                ring_verts[ri][sn],
                ring_verts[ri + 1][sn],
                ring_verts[ri + 1][si],
            ))
    # 4. 古典叠层柱头（圆环 + 倒锥 + 方形顶板 Abacus）
    cap_z = shaft_z0 + shaft_h
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=32,
        radius1=radius * 0.94, radius2=radius * 1.28, depth=0.26,
        matrix=Matrix.Translation((0, 0, cap_z + 0.13)),
    )
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Translation((0, 0, cap_z + 0.34)) @ Matrix.Diagonal((radius * 2.85, radius * 2.85, 0.22, 1.0)),
    )
    obj = _link_mesh(name, bm, mat, col)
    obj.location = (x, y, z0)
    return obj


def _build_arch_span(name, p1, p2, z_spring, arch_r, thickness, mat, col):
    """在两根石柱顶部之间架设真实分块古典石拱券与突出拱顶石（Keystone）"""
    bm = bmesh.new()
    v1 = Vector((p1[0], p1[1], 0.0))
    v2 = Vector((p2[0], p2[1], 0.0))
    mid = (v1 + v2) * 0.5
    chord = v2 - v1
    span = chord.length
    tangent = chord.normalized()
    normal = Vector((-tangent.y, tangent.x, 0.0)).normalized()

    steps = 16
    r_in = min(arch_r, span * 0.44)
    r_out = r_in + 0.42
    half_t = thickness * 0.5

    for i in range(steps):
        a0 = math.pi * (i / steps)
        a1 = math.pi * ((i + 1) / steps)
        is_key = (i == steps // 2 - 1 or i == steps // 2)
        ro = r_out + (0.12 if is_key else 0.0)
        ht = half_t + (0.06 if is_key else 0.0)
        pts = []
        for sgn in (-1.0, 1.0):
            n_off = normal * (sgn * ht)
            for ang, rad in ((a0, r_in), (a0, ro), (a1, ro), (a1, r_in)):
                pos = mid + tangent * (math.cos(ang) * rad) + n_off + Vector((0, 0, z_spring + math.sin(ang) * rad))
                pts.append(bm.verts.new(pos))
        # 前、后、内、外四面封口
        bm.faces.new((pts[0], pts[1], pts[2], pts[3]))
        bm.faces.new((pts[7], pts[6], pts[5], pts[4]))
        bm.faces.new((pts[0], pts[3], pts[7], pts[4]))
        bm.faces.new((pts[1], pts[5], pts[6], pts[2]))
        bm.faces.new((pts[0], pts[4], pts[5], pts[1]))
        bm.faces.new((pts[3], pts[2], pts[6], pts[7]))

    # 拱肩填充墙（Spandrel，衔接拱券至水平二层檐口）
    z_top = z_spring + r_out + 0.16
    for i in range(steps):
        a0 = math.pi * (i / steps)
        a1 = math.pi * ((i + 1) / steps)
        x0, z0 = math.cos(a0) * r_out, z_spring + math.sin(a0) * r_out
        x1, z1 = math.cos(a1) * r_out, z_spring + math.sin(a1) * r_out
        ht = half_t * 0.82
        pts = []
        for sgn in (-1.0, 1.0):
            n_off = normal * (sgn * ht)
            for xx, zz in ((x0, z0), (x0, z_top), (x1, z_top), (x1, z1)):
                pts.append(bm.verts.new(mid + tangent * xx + n_off + Vector((0, 0, zz))))
        bm.faces.new((pts[0], pts[1], pts[2], pts[3]))
        bm.faces.new((pts[7], pts[6], pts[5], pts[4]))
        bm.faces.new((pts[1], pts[5], pts[6], pts[2]))

    return _link_mesh(name, bm, mat, col)


def _build_floor_and_astrolabe(mats, col):
    """铺设抛光深灰板岩地板 + 嵌浅白大理石同心环 + 地面精密黄铜星盘罗盘"""
    # 地板主体圆盘
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=96,
        radius1=11.5, radius2=11.5, depth=0.30,
        matrix=Matrix.Translation((0, 0, -0.15)),
    )
    floor = _link_mesh("Floor_MainSlab", bm, mats["dark_marble"], col)
    _set_smooth(floor)

    # 浅大理石同心镶嵌环
    bm_m = bmesh.new()
    for r_in, r_out in ((3.25, 3.65), (5.05, 5.45), (6.75, 7.15)):
        segs = 96
        z = 0.004
        for i in range(segs):
            a0 = (i / segs) * math.tau
            a1 = ((i + 1) / segs) * math.tau
            v0 = bm_m.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z))
            v1 = bm_m.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z))
            v2 = bm_m.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z))
            v3 = bm_m.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z))
            bm_m.faces.new((v0, v1, v2, v3))
    _link_mesh("Floor_MarbleInlays", bm_m, mats["light_marble"], col)

    # 地面精密黄铜星盘环与 12 宫放射铜条、72 刻度齿
    bm_b = bmesh.new()
    for r in (3.22, 3.68, 5.02, 5.48, 6.72):
        segs = 96
        w = 0.032
        for i in range(segs):
            a0 = (i / segs) * math.tau
            a1 = ((i + 1) / segs) * math.tau
            v0 = bm_b.verts.new((math.cos(a0) * (r - w), math.sin(a0) * (r - w), 0.010))
            v1 = bm_b.verts.new((math.cos(a0) * (r + w), math.sin(a0) * (r + w), 0.010))
            v2 = bm_b.verts.new((math.cos(a1) * (r + w), math.sin(a1) * (r + w), 0.010))
            v3 = bm_b.verts.new((math.cos(a1) * (r - w), math.sin(a1) * (r - w), 0.010))
            bm_b.faces.new((v0, v1, v2, v3))
    for i in range(12):
        ang = (i / 12.0) * math.tau
        mat_rot = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((5.0, 0, 0.009))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=mat_rot @ Matrix.Diagonal((3.5, 0.045, 0.014, 1.0)))
    for i in range(72):
        ang = (i / 72.0) * math.tau
        is_maj = (i % 6 == 0)
        r_c = 5.25
        length = 0.34 if is_maj else 0.16
        mat_rot = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((r_c, 0, 0.011))
        bmesh.ops.create_cube(bm_b, size=1.0, matrix=mat_rot @ Matrix.Diagonal((length, 0.022 if is_maj else 0.012, 0.012, 1.0)))
    _link_mesh("Floor_BrassCompass", bm_b, mats["brass"], col)

    # 中央双层圆形石阶高台（Z = 0 -> 0.44m）
    bm_d = bmesh.new()
    bmesh.ops.create_cone(
        bm_d, cap_ends=True, cap_tris=False, segments=64,
        radius1=3.15, radius2=3.12, depth=0.22,
        matrix=Matrix.Translation((0, 0, 0.11)),
    )
    bmesh.ops.create_cone(
        bm_d, cap_ends=True, cap_tris=False, segments=64,
        radius1=2.68, radius2=2.65, depth=0.22,
        matrix=Matrix.Translation((0, 0, 0.33)),
    )
    dais = _link_mesh("Floor_CentralDais", bm_d, mats["limestone"], col)
    _set_smooth(dais)

    # 高台黄铜镶边圆环
    bm_r = bmesh.new()
    for rad, z in ((3.14, 0.21), (2.67, 0.43)):
        segs = 64
        for i in range(segs):
            a0 = (i / segs) * math.tau
            a1 = ((i + 1) / segs) * math.tau
            p0 = Vector((math.cos(a0) * rad, math.sin(a0) * rad, z))
            p1 = Vector((math.cos(a1) * rad, math.sin(a1) * rad, z))
            mid = (p0 + p1) * 0.5
            ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
            bmesh.ops.create_cube(
                bm_r, size=1.0,
                matrix=Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal(((p1 - p0).length * 1.03, 0.06, 0.045, 1.0)),
            )
    _link_mesh("Floor_DaisBrassTrim", bm_r, mats["brass"], col)


def _build_balustrade_and_cornice(mats, col, radius=7.18, z_base=6.32):
    """构建二层环形檐口线脚与 72 根古典瓶形石栏杆"""
    # 挑出多层檐口（3 级阶梯石线脚）
    bm_c = bmesh.new()
    tiers = ((7.05, 8.95, 0.22, z_base - 0.12), (6.92, 9.10, 0.24, z_base + 0.10), (7.12, 9.20, 0.18, z_base + 0.30))
    segs = 72
    for r_in, r_out, h, zc in tiers:
        for i in range(segs):
            a0 = (i / segs) * math.tau
            a1 = ((i + 1) / segs) * math.tau
            z0, z1 = zc - h * 0.5, zc + h * 0.5
            pts = [
                bm_c.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z0)),
                bm_c.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z0)),
                bm_c.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z0)),
                bm_c.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z0)),
                bm_c.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z1)),
                bm_c.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z1)),
                bm_c.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z1)),
                bm_c.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z1)),
            ]
            bm_c.faces.new((pts[0], pts[3], pts[2], pts[1]))
            bm_c.faces.new((pts[4], pts[5], pts[6], pts[7]))
            bm_c.faces.new((pts[0], pts[4], pts[7], pts[3]))
            bm_c.faces.new((pts[1], pts[2], pts[6], pts[5]))
    _link_mesh("Gallery_Cornice", bm_c, mats["limestone"], col)

    # 二层石栏杆（底条 + 顶扶手 + 72 根古典瓶形立柱，开口留给旋转楼梯抵达处）
    bm_b = bmesh.new()
    z_rail0 = z_base + 0.42
    z_rail1 = z_base + 1.32
    for i in range(72):
        ang = (i / 72.0) * math.tau
        # 避开左侧旋转楼梯出口（约 155°~175°）
        deg = math.degrees(ang) % 360.0
        if 152.0 <= deg <= 178.0:
            continue
        x = math.cos(ang) * radius
        y = math.sin(ang) * radius
        # 瓶形立柱（两段对扣圆锥）
        bmesh.ops.create_cone(
            bm_b, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.055, radius2=0.095, depth=0.38,
            matrix=Matrix.Translation((x, y, z_rail0 + 0.22)),
        )
        bmesh.ops.create_cone(
            bm_b, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.095, radius2=0.048, depth=0.44,
            matrix=Matrix.Translation((x, y, z_rail0 + 0.62)),
        )
        # 顶栏压条段
        a_next = ((i + 1) / 72.0) * math.tau
        p0 = Vector((x, y, z_rail1))
        p1 = Vector((math.cos(a_next) * radius, math.sin(a_next) * radius, z_rail1))
        mid = (p0 + p1) * 0.5
        seg_ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        bmesh.ops.create_cube(
            bm_b, size=1.0,
            matrix=Matrix.Translation(mid) @ Matrix.Rotation(seg_ang, 4, "Z") @ Matrix.Diagonal(((p1 - p0).length * 1.06, 0.24, 0.12, 1.0)),
        )
    _link_mesh("Gallery_Balustrade", bm_b, mats["limestone"], col)


def _build_outer_wall_and_dome(mats, col):
    """围合外墙（开 3 扇高挑拱窗透光）+ 12 肋古典穹顶与中央采光天窗 Oculus"""
    # 外围弧形石墙（R = 9.0m，Z = 0 -> 10.2m，右侧东北向留 3 个高窗洞让斜射阳光进入）
    bm_w = bmesh.new()
    segs = 36
    r_in, r_out = 8.95, 9.55
    for i in range(segs):
        a0 = (i / segs) * math.tau
        a1 = ((i + 1) / segs) * math.tau
        deg = math.degrees((a0 + a1) * 0.5) % 360.0
        # 右后及右上方向开高窗（20°~45°, 60°~85°, 110°~135°），窗口上方仍封闭
        is_window = (18 <= deg <= 46) or (62 <= deg <= 88) or (112 <= deg <= 138)
        z_bands = [(0.0, 2.2), (8.6, 10.2)] if is_window else [(0.0, 10.2)]
        for z0, z1 in z_bands:
            pts = [
                bm_w.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z0)),
                bm_w.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z0)),
                bm_w.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z0)),
                bm_w.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z0)),
                bm_w.verts.new((math.cos(a0) * r_in, math.sin(a0) * r_in, z1)),
                bm_w.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, z1)),
                bm_w.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, z1)),
                bm_w.verts.new((math.cos(a1) * r_in, math.sin(a1) * r_in, z1)),
            ]
            bm_w.faces.new((pts[0], pts[3], pts[2], pts[1]))
            bm_w.faces.new((pts[4], pts[5], pts[6], pts[7]))
            bm_w.faces.new((pts[0], pts[4], pts[7], pts[3]))
            bm_w.faces.new((pts[1], pts[2], pts[6], pts[5]))
            bm_w.faces.new((pts[0], pts[1], pts[5], pts[4]))
            bm_w.faces.new((pts[3], pts[7], pts[6], pts[2]))
    _link_mesh("OuterWall_Rotunda", bm_w, mats["limestone"], col)

    # 给 3 扇高拱窗补古典深青铜窗棂格栅（消除背后空洞感，并切出细腻窗格光影）
    bm_mull = bmesh.new()
    for deg_start, deg_end in ((18, 46), (62, 88), (112, 138)):
        r_m = 9.18
        # 5 根竖直窗棂
        for k in range(5):
            ang = math.radians(deg_start + (deg_end - deg_start) * (k / 4.0))
            bmesh.ops.create_cube(
                bm_mull, size=1.0,
                matrix=Matrix.Translation((math.cos(ang) * r_m, math.sin(ang) * r_m, 5.4))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Diagonal((0.12, 0.08, 6.45, 1.0)),
            )
        # 5 道水平弧形窗横档
        for z_bar in (2.3, 3.8, 5.4, 7.0, 8.5):
            segs_b = 8
            for s in range(segs_b):
                a0 = math.radians(deg_start + (deg_end - deg_start) * (s / segs_b))
                a1 = math.radians(deg_start + (deg_end - deg_start) * ((s + 1) / segs_b))
                p0 = Vector((math.cos(a0) * r_m, math.sin(a0) * r_m, z_bar))
                p1 = Vector((math.cos(a1) * r_m, math.sin(a1) * r_m, z_bar))
                mid = (p0 + p1) * 0.5
                ang_s = math.atan2(p1.y - p0.y, p1.x - p0.x)
                bmesh.ops.create_cube(
                    bm_mull, size=1.0,
                    matrix=Matrix.Translation(mid) @ Matrix.Rotation(ang_s, 4, "Z") @ Matrix.Diagonal(((p1 - p0).length * 1.04, 0.08, 0.09, 1.0)),
                )
    _link_mesh("OuterWall_WindowMullions", bm_mull, mats["bronze"], col)

    # 穹顶暗色外壳（球冠，Z = 10.0m -> 14.3m，顶口留半径 2.15m 采光天窗 Oculus）
    bm_d = bmesh.new()
    rings = 14
    segs = 48
    r_base = 8.95
    r_oculus = 2.15
    z_start = 10.0
    dome_h = 4.35
    verts_grid = []
    for ri in range(rings + 1):
        t = ri / rings
        # 平滑球弧曲线
        phi = t * (math.pi * 0.42)
        rad = r_oculus + (r_base - r_oculus) * math.cos(phi)
        z = z_start + dome_h * math.sin(phi) / math.sin(math.pi * 0.42)
        row = []
        for si in range(segs):
            ang = (si / segs) * math.tau
            row.append(bm_d.verts.new((math.cos(ang) * rad, math.sin(ang) * rad, z)))
        verts_grid.append(row)
    for ri in range(rings):
        for si in range(segs):
            sn = (si + 1) % segs
            # 法线朝内
            bm_d.faces.new((
                verts_grid[ri][si],
                verts_grid[ri + 1][si],
                verts_grid[ri + 1][sn],
                verts_grid[ri][sn],
            ))
    dome_shell = _link_mesh("Dome_Shell", bm_d, mats["dome_stone"], col)
    _set_smooth(dome_shell)

    # 12 条穹顶石灰岩弧形主肋 + 3 道水平藻井环肋 + 天窗黄铜框
    bm_rib = bmesh.new()
    for i in range(12):
        ang = (i / 12.0) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        ta, tb = -sa, ca
        for ri in range(rings):
            t0, t1 = ri / rings, (ri + 1) / rings
            p0_phi = t0 * (math.pi * 0.42)
            p1_phi = t1 * (math.pi * 0.42)
            r0 = r_oculus + (r_base - r_oculus) * math.cos(p0_phi) - 0.14
            r1 = r_oculus + (r_base - r_oculus) * math.cos(p1_phi) - 0.14
            z0 = z_start + dome_h * math.sin(p0_phi) / math.sin(math.pi * 0.42) - 0.08
            z1 = z_start + dome_h * math.sin(p1_phi) / math.sin(math.pi * 0.42) - 0.08
            c0 = Vector((ca * r0, sa * r0, z0))
            c1 = Vector((ca * r1, sa * r1, z1))
            mid = (c0 + c1) * 0.5
            seg_v = c1 - c0
            q = seg_v.normalized().to_track_quat("Z", "X")
            bmesh.ops.create_cube(
                bm_rib, size=1.0,
                matrix=Matrix.Translation(mid) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((0.36, 0.30, seg_v.length * 1.06, 1.0)),
            )
    _link_mesh("Dome_Ribs", bm_rib, mats["limestone"], col)

    # 天窗顶部黄铜圆框与交叉悬挂梁
    bm_oc = bmesh.new()
    z_oc = z_start + dome_h
    for i in range(48):
        a0 = (i / 48.0) * math.tau
        a1 = ((i + 1) / 48.0) * math.tau
        p0 = Vector((math.cos(a0) * r_oculus, math.sin(a0) * r_oculus, z_oc))
        p1 = Vector((math.cos(a1) * r_oculus, math.sin(a1) * r_oculus, z_oc))
        mid = (p0 + p1) * 0.5
        ang = math.atan2(p1.y - p0.y, p1.x - p0.x)
        bmesh.ops.create_cube(
            bm_oc, size=1.0,
            matrix=Matrix.Translation(mid) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal(((p1 - p0).length * 1.08, 0.28, 0.32, 1.0)),
        )
    # 十字青铜悬吊承重梁
    bmesh.ops.create_cube(bm_oc, size=1.0, matrix=Matrix.Translation((0, 0, z_oc - 0.05)) @ Matrix.Diagonal((r_oculus * 2.05, 0.16, 0.22, 1.0)))
    bmesh.ops.create_cube(bm_oc, size=1.0, matrix=Matrix.Translation((0, 0, z_oc - 0.05)) @ Matrix.Diagonal((0.16, r_oculus * 2.05, 0.22, 1.0)))
    _link_mesh("Dome_OculusBrassFrame", bm_oc, mats["bronze"], col)


def build_rotunda(mats):
    """组装整座古典石拱廊天文台主体建筑"""
    col = bpy.data.collections.new("01_Architecture_Rotunda")
    bpy.context.scene.collection.children.link(col)

    _build_floor_and_astrolabe(mats, col)

    # 1. 一层 12 柱古典拱廊（R = 7.35m，柱高 4.45m）
    n_cols = 12
    r_col = 7.35
    col_pts = []
    for i in range(n_cols):
        ang = (i / n_cols) * math.tau + (math.pi / n_cols)
        x, y = math.cos(ang) * r_col, math.sin(ang) * r_col
        col_pts.append((x, y))
        _build_fluted_column(f"L1_Column_{i:02d}", x, y, 0.0, height=4.45, radius=0.34, mat=mats["limestone"], col=col)

    # 12 道一层石拱券
    for i in range(n_cols):
        p1 = col_pts[i]
        p2 = col_pts[(i + 1) % n_cols]
        _build_arch_span(f"L1_Arch_{i:02d}", p1, p2, z_spring=4.42, arch_r=1.52, thickness=0.62, mat=mats["limestone"], col=col)

    # 2. 二层环形檐口与 72 根石栏杆
    _build_balustrade_and_cornice(mats, col, radius=7.18, z_base=6.34)

    # 3. 二层 12 根上层柱廊（R = 7.55m，Z = 6.50 -> 9.85m）与上层小拱券
    r_col2 = 7.55
    col2_pts = []
    for i in range(n_cols):
        ang = (i / n_cols) * math.tau + (math.pi / n_cols)
        x, y = math.cos(ang) * r_col2, math.sin(ang) * r_col2
        col2_pts.append((x, y))
        _build_fluted_column(f"L2_Column_{i:02d}", x, y, 6.45, height=3.15, radius=0.25, mat=mats["limestone"], col=col, flutes=12)
    for i in range(n_cols):
        p1 = col2_pts[i]
        p2 = col2_pts[(i + 1) % n_cols]
        _build_arch_span(f"L2_Arch_{i:02d}", p1, p2, z_spring=9.55, arch_r=1.35, thickness=0.48, mat=mats["limestone"], col=col)

    # 4. 围合外墙、采光窗洞与 12 肋采光穹顶
    _build_outer_wall_and_dome(mats, col)
    return col
