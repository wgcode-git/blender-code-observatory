"""程序化 PBR 材质库（0 外部贴图，全部由 Blender 着色节点数学生成）"""
import bpy


def _new_mat(name):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    return mat, nt, bsdf


def _add_noise_bump(nt, bsdf, scale=8.0, detail=8.0, roughness=0.6, strength=0.14, dist=0.02):
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = roughness
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = dist
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return tex_coord, noise, bump


def build_materials():
    """构建全场景 15 套程序化物理材质 + 2 套过程对比材质（线框/石膏白模）"""
    mats = {}

    # 1. 古典雕刻暖石灰岩（拱廊、石柱、穹顶肋条）
    m, nt, bsdf = _new_mat("Mat_Limestone")
    tc, noise, _ = _add_noise_bump(nt, bsdf, scale=3.2, detail=10.0, roughness=0.65, strength=0.16, dist=0.03)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.34, 0.30, 0.25, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.58, 0.53, 0.45, 1.0)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.85
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.55
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.2
    rough_map.inputs["From Max"].default_value = 0.8
    rough_map.inputs["To Min"].default_value = 0.58
    rough_map.inputs["To Max"].default_value = 0.82
    nt.links.new(noise.outputs["Fac"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    mats["limestone"] = m

    # 2. 穹顶深灰沉陷石块（压暗高空杂光、突出天窗斜射光束）
    m, nt, bsdf = _new_mat("Mat_DomeStone")
    _, noise, _ = _add_noise_bump(nt, bsdf, scale=2.5, detail=8.0, roughness=0.65, strength=0.18, dist=0.03)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.11, 0.11, 0.12, 1.0)
    ramp.color_ramp.elements[1].color = (0.24, 0.22, 0.20, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    mats["dome_stone"] = m

    # 3. 抛光深灰板岩/大理石地板（倒映浑天仪与暖光）
    m, nt, bsdf = _new_mat("Mat_DarkMarble")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.inputs["Scale"].default_value = 1.6
    wave.inputs["Distortion"].default_value = 7.5
    wave.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.045, 0.052, 0.064, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.14, 0.145, 0.155, 1.0)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = 0.14
    rmap.inputs["To Max"].default_value = 0.30
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(wave.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.42
        bsdf.inputs["Coat Roughness"].default_value = 0.12
    mats["dark_marble"] = m

    # 4. 浅暖白镶嵌大理石
    m, nt, bsdf = _new_mat("Mat_LightMarble")
    _, noise, _ = _add_noise_bump(nt, bsdf, scale=4.0, detail=6.0, strength=0.04, dist=0.01)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.58, 0.54, 0.47, 1.0)
    ramp.color_ramp.elements[1].color = (0.74, 0.70, 0.63, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.35
    mats["light_marble"] = m

    # 5. 古董拉丝黄铜（浑天仪与齿轮主材质）
    m, nt, bsdf = _new_mat("Mat_AntiqueBrass")
    _, noise, _ = _add_noise_bump(nt, bsdf, scale=18.0, detail=8.0, roughness=0.55, strength=0.06, dist=0.008)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.64, 0.45, 0.16, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.90, 0.68, 0.27, 1.0)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = 0.16
    rmap.inputs["To Max"].default_value = 0.32
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.96
    mats["brass"] = m

    # 6. 精抛光黄金（刻度、星座章、挂旗金边）
    m, _, bsdf = _new_mat("Mat_PolishedGold")
    bsdf.inputs["Base Color"].default_value = (0.98, 0.78, 0.30, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.98
    bsdf.inputs["Roughness"].default_value = 0.13
    mats["gold"] = m

    # 7. 做旧深青铜（主机械支架、栏杆扶手、吊链）
    m, nt, bsdf = _new_mat("Mat_AgedBronze")
    _, noise, _ = _add_noise_bump(nt, bsdf, scale=12.0, detail=6.0, strength=0.08, dist=0.01)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.16, 0.12, 0.08, 1.0)
    ramp.color_ramp.elements[1].color = (0.34, 0.24, 0.14, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.88
    bsdf.inputs["Roughness"].default_value = 0.36
    mats["bronze"] = m

    # 8. 深翡翠古董星象地球仪（珐琅光泽 + 程序陆地海纹）
    m, nt, bsdf = _new_mat("Mat_CelestialGlobe")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.8
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = (0.025, 0.14, 0.18, 1.0)
    e_mid = ramp.color_ramp.elements.new(0.56)
    e_mid.color = (0.07, 0.32, 0.24, 1.0)
    ramp.color_ramp.elements[2].position = 0.72
    ramp.color_ramp.elements[2].color = (0.48, 0.42, 0.22, 1.0)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.82
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    mats["globe"] = m

    # 9. 深胡桃木（书架、星图长桌）
    m, nt, bsdf = _new_mat("Mat_Walnut")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.5, 8.0, 1.5)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 7.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.09, 0.045, 0.022, 1.0)
    ramp.color_ramp.elements[1].color = (0.22, 0.11, 0.055, 1.0)
    nt.links.new(tc.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.22
    mats["walnut"] = m

    # 10. 深红丝绒挂旗
    m, nt, bsdf = _new_mat("Mat_CrimsonBanner")
    _, noise, _ = _add_noise_bump(nt, bsdf, scale=36.0, detail=6.0, strength=0.08, dist=0.005)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.24, 0.022, 0.032, 1.0)
    ramp.color_ramp.elements[1].color = (0.44, 0.048, 0.058, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.75
        bsdf.inputs["Sheen Roughness"].default_value = 0.45
    mats["crimson"] = m

    # 11. 光学透明玻璃（望远镜透镜、吊灯玻璃罩）
    m, _, bsdf = _new_mat("Mat_CrystalGlass")
    bsdf.inputs["Base Color"].default_value = (0.92, 0.96, 1.0, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.50
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.92
    mats["glass"] = m

    # 12. 暖琥珀灯芯自发光
    m, _, bsdf = _new_mat("Mat_LanternGlow")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.72, 0.34, 1.0)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.68, 0.28, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 18.0
    mats["lantern_glow"] = m

    # 13-15. 古籍羊皮纸与精装书封（红/绿/蓝）
    for key, col in (
        ("book_red", (0.34, 0.07, 0.06, 1.0)),
        ("book_green", (0.06, 0.20, 0.13, 1.0)),
        ("book_navy", (0.07, 0.11, 0.24, 1.0)),
        ("parchment", (0.76, 0.68, 0.52, 1.0)),
    ):
        m, _, bsdf = _new_mat(f"Mat_{key}")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.62
        mats[key] = m

    # ===== 过程对比专用覆盖材质（Pass 1 线框 / Pass 2 纯白石膏灰模）=====
    ov = ensure_override_materials()
    mats.update(ov)
    return mats


def ensure_override_materials():
    """单独确保 2 套覆盖材质存在（带 use_fake_user=True，且不触碰已有网格材质槽）"""
    res = {}
    if "Mat_Override_Clay" in bpy.data.materials:
        res["override_clay"] = bpy.data.materials["Mat_Override_Clay"]
    else:
        m, nt, bsdf = _new_mat("Mat_Override_Clay")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 1.35
        ao.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
        ramp.color_ramp.elements[1].position = 0.88
        ramp.color_ramp.elements[1].color = (0.78, 0.77, 0.75, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.56
        bsdf.inputs["Metallic"].default_value = 0.0
        m.use_fake_user = True
        res["override_clay"] = m

    if "Mat_Override_Wireframe" in bpy.data.materials:
        res["override_wire"] = bpy.data.materials["Mat_Override_Wireframe"]
    else:
        m, nt, _ = _new_mat("Mat_Override_Wireframe")
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        wf = nt.nodes.new("ShaderNodeWireframe")
        wf.use_pixel_size = True
        wf.inputs["Size"].default_value = 1.15
        base_sh = nt.nodes.new("ShaderNodeBsdfDiffuse")
        base_sh.inputs["Color"].default_value = (0.018, 0.042, 0.095, 1.0)
        line_sh = nt.nodes.new("ShaderNodeEmission")
        line_sh.inputs["Color"].default_value = (0.28, 0.84, 1.0, 1.0)
        line_sh.inputs["Strength"].default_value = 2.8
        mix_sh = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(wf.outputs["Fac"], mix_sh.inputs["Fac"])
        nt.links.new(base_sh.outputs["BSDF"], mix_sh.inputs[1])
        nt.links.new(line_sh.outputs["Emission"], mix_sh.inputs[2])
        nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
        m.use_fake_user = True
        res["override_wire"] = m
    return res
