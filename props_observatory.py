"""陈设细节模块：丝绒深红金纹挂旗、弧形古籍书架（220+ 精装书）、黄铜赤道仪望远镜、六角吊灯、前景星图桌"""
import math
import random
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


def _build_crimson_banners(mats, col):
    """在拱廊高柱间垂挂 6 面带自然织物褶皱与燕尾金边的深红长旗"""
    bm_cloth = bmesh.new()
    bm_trim = bmesh.new()
    # 挂在相机正前与两侧拱门可见角度（避开正背后）
    banner_angles = (30, 60, 90, 120, 150, 330)
    r_hang = 6.72
    z_top = 5.45
    width = 1.02
    length = 3.25
    nx, nz = 12, 22

    for deg in banner_angles:
        ang = math.radians(deg)
        # 旗面朝向大堂中心
        rot_z = Matrix.Rotation(ang + math.pi * 0.5, 4, "Z")
        center = Vector((math.cos(ang) * r_hang, math.sin(ang) * r_hang, z_top))
        xform = Matrix.Translation(center) @ rot_z

        # 顶部黄铜挂杆与两端圆球饰头
        bmesh.ops.create_cone(
            bm_trim, cap_ends=True, cap_tris=False, segments=16,
            radius1=0.032, radius2=0.032, depth=width + 0.34,
            matrix=xform @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
        )
        for sx in (-1.0, 1.0):
            bmesh.ops.create_uvsphere(
                bm_trim, u_segments=12, v_segments=8, radius=0.058,
                matrix=xform @ Matrix.Translation((sx * (width * 0.5 + 0.18), 0, 0)),
            )

        # 带垂坠波纹与底部燕尾缺口的丝绒旗面
        grid = []
        for iz in range(nz + 1):
            v = iz / nz
            row = []
            for ix in range(nx + 1):
                u = (ix / nx) - 0.5
                # 底部中心燕尾微切
                swallow = (1.0 - abs(u) * 2.0) * 0.42 if v > 0.78 else 0.0
                z_local = -(v * length - swallow * max(0.0, (v - 0.78) / 0.22))
                # 柔美竖向布料褶皱
                ripple = math.sin(u * math.tau * 2.0 + deg) * 0.045 * (0.25 + 0.75 * v) + math.sin(v * math.pi) * 0.03
                pos = xform @ Vector((u * width, ripple, z_local))
                row.append(bm_cloth.verts.new(pos))
            grid.append(row)
        for iz in range(nz):
            for ix in range(nx):
                bm_cloth.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))

        # 旗面中央金色菱形星徽 + 两侧金镶边条
        for sx in (-0.44, 0.44):
            bmesh.ops.create_cube(
                bm_trim, size=1.0,
                matrix=xform @ Matrix.Translation((sx * width, 0.03, -length * 0.44)) @ Matrix.Diagonal((0.038, 0.025, length * 0.78, 1.0)),
            )
        bmesh.ops.create_cone(
            bm_trim, cap_ends=True, cap_tris=False, segments=4,
            radius1=0.22, radius2=0.22, depth=0.03,
            matrix=xform @ Matrix.Translation((0, 0.04, -1.15)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"),
        )

    _link_bm("Props_CrimsonBanners", bm_cloth, mats["crimson"], col, smooth=True)
    _link_bm("Props_BannerGoldTrim", bm_trim, mats["gold"], col, smooth=True)


def _build_curved_bookshelves(mats, col):
    """在拱廊外圈壁龛内构建 5 组高大胡桃木书架 + 240+ 本随机高矮厚薄古籍"""
    rng = random.Random(20261212)
    bm_wood = bmesh.new()
    bm_books = {k: bmesh.new() for k in ("book_red", "book_green", "book_navy", "parchment")}
    book_keys = ("book_red", "book_green", "book_navy", "book_red", "book_green", "parchment")

    # 放在镜头正后及左右后方底层拱洞之间（避开正前机位与窗口下部）
    shelf_angles = (52, 82, 112, 142, 355)
    r_shelf = 8.28
    shelf_w = 2.05
    shelf_d = 0.46
    shelf_h = 3.45
    n_tiers = 6

    for deg in shelf_angles:
        ang = math.radians(deg)
        rot_z = Matrix.Rotation(ang + math.pi * 0.5, 4, "Z")
        base = Vector((math.cos(ang) * r_shelf, math.sin(ang) * r_shelf, 0.0))
        xf = Matrix.Translation(base) @ rot_z

        # 左右侧板与背板、顶檐
        for sx in (-shelf_w * 0.5, shelf_w * 0.5):
            bmesh.ops.create_cube(bm_wood, size=1.0, matrix=xf @ Matrix.Translation((sx, 0, shelf_h * 0.5)) @ Matrix.Diagonal((0.08, shelf_d, shelf_h, 1.0)))
        bmesh.ops.create_cube(bm_wood, size=1.0, matrix=xf @ Matrix.Translation((0, -shelf_d * 0.46, shelf_h * 0.5)) @ Matrix.Diagonal((shelf_w, 0.05, shelf_h, 1.0)))
        bmesh.ops.create_cube(bm_wood, size=1.0, matrix=xf @ Matrix.Translation((0, 0.04, shelf_h + 0.08)) @ Matrix.Diagonal((shelf_w + 0.22, shelf_d + 0.14, 0.16, 1.0)))

        # 层板与密集精装古籍
        tier_gap = (shelf_h - 0.35) / n_tiers
        for ti in range(n_tiers):
            z_board = 0.22 + ti * tier_gap
            bmesh.ops.create_cube(bm_wood, size=1.0, matrix=xf @ Matrix.Translation((0, 0, z_board)) @ Matrix.Diagonal((shelf_w, shelf_d, 0.045, 1.0)))
            # 在每层摆满高矮不一的精装书
            cursor_x = -shelf_w * 0.45
            while cursor_x < shelf_w * 0.42:
                bw = rng.uniform(0.055, 0.115)
                bh = rng.uniform(tier_gap * 0.58, tier_gap * 0.84)
                bd = rng.uniform(0.24, 0.36)
                tilt = rng.uniform(-0.08, 0.08) if rng.random() < 0.18 else 0.0
                k = rng.choice(book_keys)
                m_bk = (
                    xf
                    @ Matrix.Translation((cursor_x + bw * 0.5, 0.03, z_board + 0.025 + bh * 0.5))
                    @ Matrix.Rotation(tilt, 4, "Y")
                    @ Matrix.Diagonal((bw * 0.92, bd, bh, 1.0))
                )
                bmesh.ops.create_cube(bm_books[k], size=1.0, matrix=m_bk)
                cursor_x += bw + rng.uniform(0.004, 0.014)

    _link_bm("Props_Bookshelves_Walnut", bm_wood, mats["walnut"], col, smooth=False)
    for k, bm_b in bm_books.items():
        _link_bm(f"Props_Books_{k}", bm_b, mats[k], col, smooth=False)


def _build_brass_telescope(mats, col):
    """右侧前排古典大型黄铜赤道仪折射天文望远镜（增强前景轮廓与故事感）"""
    root = bpy.data.objects.new("Props_Telescope_Root", None)
    col.objects.link(root)
    root.location = (3.45, -2.55, 0.0)
    root.rotation_euler = (0.0, 0.0, math.radians(-128.0))

    bm_br = bmesh.new()
    bm_bz = bmesh.new()
    bm_gl = bmesh.new()

    # 三脚青铜支架与中心立柱
    for i in range(3):
        ang = (i / 3.0) * math.tau
        p_top = Vector((0, 0, 1.38))
        p_bot = Vector((math.cos(ang) * 0.72, math.sin(ang) * 0.72, 0.0))
        dv = p_top - p_bot
        q = dv.normalized().to_track_quat("Z", "X")
        bmesh.ops.create_cone(
            bm_bz, cap_ends=True, cap_tris=False, segments=12,
            radius1=0.042, radius2=0.032, depth=dv.length,
            matrix=Matrix.Translation((p_top + p_bot) * 0.5) @ q.to_matrix().to_4x4(),
        )
    bmesh.ops.create_cone(bm_bz, cap_ends=True, cap_tris=False, segments=20, radius1=0.14, radius2=0.12, depth=0.35, matrix=Matrix.Translation((0, 0, 1.48)))
    # 赤道仪斜轴与配重锤
    mount_m = Matrix.Translation((0, 0, 1.82)) @ Matrix.Rotation(math.radians(38), 4, "Y")
    bmesh.ops.create_cone(bm_bz, cap_ends=True, cap_tris=False, segments=20, radius1=0.08, radius2=0.08, depth=0.58, matrix=mount_m)
    bmesh.ops.create_cone(bm_bz, cap_ends=True, cap_tris=False, segments=24, radius1=0.16, radius2=0.16, depth=0.14, matrix=mount_m @ Matrix.Translation((0, 0, -0.34)))

    # 主黄铜望远镜筒（指向穹顶天窗，38° 仰角）
    tube_m = Matrix.Translation((0, 0, 2.02)) @ Matrix.Rotation(math.radians(-52), 4, "Y")
    bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=32, radius1=0.11, radius2=0.155, depth=2.15, matrix=tube_m)
    # 遮光罩与加固铜箍
    bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=32, radius1=0.165, radius2=0.17, depth=0.32, matrix=tube_m @ Matrix.Translation((0, 0, 1.12)))
    for z_ring in (-0.65, 0.0, 0.65):
        bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=32, radius1=0.152, radius2=0.152, depth=0.07, matrix=tube_m @ Matrix.Translation((0, 0, z_ring)))
    # 寻星小镜与目镜
    bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=20, radius1=0.032, radius2=0.042, depth=0.68, matrix=tube_m @ Matrix.Translation((0, 0.21, 0.20)))
    bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=20, radius1=0.045, radius2=0.032, depth=0.38, matrix=tube_m @ Matrix.Translation((0, 0, -1.22)))
    # 物镜玻璃
    bmesh.ops.create_cone(bm_gl, cap_ends=True, cap_tris=False, segments=28, radius1=0.15, radius2=0.15, depth=0.03, matrix=tube_m @ Matrix.Translation((0, 0, 1.18)))

    for nm, bm, mt in (("Telescope_BrassTube", bm_br, mats["brass"]), ("Telescope_BronzeTripod", bm_bz, mats["bronze"]), ("Telescope_GlassLens", bm_gl, mats["glass"])):
        o = _link_bm(nm, bm, mt, col, smooth=True)
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)


def _build_hanging_lanterns(mats, col):
    """在拱廊一圈悬挂 6 盏古典六角黄铜暖光吊灯（同步返回灯芯世界坐标供布光挂真实暖点光源）"""
    bm_frame = bmesh.new()
    bm_glow = bmesh.new()
    lantern_positions = []
    r_lan = 5.95
    z_lan = 3.72
    z_ceil = 6.20

    for i in range(6):
        ang = math.radians(15 + i * 60)
        x, y = math.cos(ang) * r_lan, math.sin(ang) * r_lan
        lantern_positions.append((x, y, z_lan))
        base = Matrix.Translation((x, y, z_lan))

        # 悬吊细铜杆
        bmesh.ops.create_cone(
            bm_frame, cap_ends=True, cap_tris=False, segments=10,
            radius1=0.018, radius2=0.018, depth=(z_ceil - z_lan - 0.35),
            matrix=Matrix.Translation((x, y, (z_ceil + z_lan + 0.35) * 0.5)),
        )
        # 吊灯六角顶帽与底座
        bmesh.ops.create_cone(bm_frame, cap_ends=True, cap_tris=False, segments=6, radius1=0.28, radius2=0.06, depth=0.26, matrix=base @ Matrix.Translation((0, 0, 0.32)))
        bmesh.ops.create_cone(bm_frame, cap_ends=True, cap_tris=False, segments=6, radius1=0.12, radius2=0.22, depth=0.16, matrix=base @ Matrix.Translation((0, 0, -0.28)))
        # 6 根灯笼竖肋
        for si in range(6):
            sa = (si / 6.0) * math.tau
            lx, ly = math.cos(sa) * 0.21, math.sin(sa) * 0.21
            bmesh.ops.create_cube(bm_frame, size=1.0, matrix=base @ Matrix.Translation((lx, ly, 0.0)) @ Matrix.Diagonal((0.022, 0.022, 0.44, 1.0)))
        # 暖琥珀自发光灯芯
        bmesh.ops.create_cone(bm_glow, cap_ends=True, cap_tris=False, segments=12, radius1=0.13, radius2=0.15, depth=0.34, matrix=base)

    _link_bm("Props_LanternFrames", bm_frame, mats["bronze"], col, smooth=False)
    _link_bm("Props_LanternCores", bm_glow, mats["lantern_glow"], col, smooth=True)
    return lantern_positions


def _build_astronomer_desk(mats, col):
    """左前排古典星图木桌 + 摊开羊皮星图 + 书堆 + 黄铜仪"""
    root = bpy.data.objects.new("Props_Desk_Root", None)
    col.objects.link(root)
    root.location = (-3.45, -2.15, 0.0)
    root.rotation_euler = (0.0, 0.0, math.radians(32.0))

    bm_w = bmesh.new()
    bm_p = bmesh.new()
    bm_b = bmesh.new()

    # 桌面与 4 条古典方腿
    bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((0, 0, 0.86)) @ Matrix.Diagonal((1.75, 0.92, 0.08, 1.0)))
    for sx in (-0.74, 0.74):
        for sy in (-0.34, 0.34):
            bmesh.ops.create_cube(bm_w, size=1.0, matrix=Matrix.Translation((sx, sy, 0.42)) @ Matrix.Diagonal((0.09, 0.09, 0.84, 1.0)))
    # 摊开羊皮星图卷轴
    bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Translation((0.05, 0.0, 0.908)) @ Matrix.Diagonal((0.88, 0.56, 0.012, 1.0)))
    for sx in (-0.42, 0.52):
        bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=16, radius1=0.032, radius2=0.032, depth=0.58, matrix=Matrix.Translation((sx, 0, 0.93)) @ Matrix.Rotation(math.pi * 0.5, 4, "X"))
    # 桌面小黄铜浑天仪/地球仪与书堆
    bmesh.ops.create_cone(bm_b, cap_ends=True, cap_tris=False, segments=20, radius1=0.12, radius2=0.05, depth=0.22, matrix=Matrix.Translation((-0.55, 0.14, 1.01)))
    bmesh.ops.create_uvsphere(bm_b, u_segments=20, v_segments=14, radius=0.14, matrix=Matrix.Translation((-0.55, 0.14, 1.24)))

    for nm, bm, mt in (("Desk_Walnut", bm_w, mats["walnut"]), ("Desk_StarChart", bm_p, mats["parchment"]), ("Desk_BrassInstrument", bm_b, mats["brass"])):
        o = _link_bm(nm, bm, mt, col, smooth=True)
        o.parent = root
        o.matrix_parent_inverse = Matrix.Identity(4)


def build_props(mats):
    """组装全部天文台陈设道具并返回 6 盏吊灯灯芯位置"""
    col = bpy.data.collections.new("04_Props_Observatory")
    bpy.context.scene.collection.children.link(col)

    _build_crimson_banners(mats, col)
    _build_curved_bookshelves(mats, col)
    _build_brass_telescope(mats, col)
    lantern_pos = _build_hanging_lanterns(mats, col)
    _build_astronomer_desk(mats, col)
    return col, lantern_pos
