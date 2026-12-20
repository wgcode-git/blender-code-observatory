"""
古典黄铜星盘天文台总装与 4 阶段渲染引擎（EP.10 实测工程入口）
支持：
  --mode gate   总装建模 -> 保存 .blend & metrics.json -> 渲染 4 态同机位静帧 + 特写 + 16:9 宽图
  --mode pass   加载已保存 .blend -> 渲染指定阶段（wireframe / clay / material / cycles）60fps 同轨视频
"""
import argparse
import json
import os
import sys
import time
import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

import mat_library
import arch_rotunda
import hero_armillary
import mech_gears_stairs
import props_observatory
import lighting_camera


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=("gate", "pass", "stills"), default="gate")
    p.add_argument("--pass-name", choices=("wireframe", "clay", "material", "cycles"), default="cycles")
    p.add_argument("--out", required=True)
    p.add_argument("--blend", default=os.path.join(THIS_DIR, "observatory_ep10.blend"))
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=600)
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--samples", type=int, default=28)
    p.add_argument("--gate-frame", type=int, default=260)
    return p.parse_args(argv)


def configure_cycles(scene, width, height, fps, samples, use_denoise=True, exposure=0.0):
    scene.render.engine = "CYCLES"
    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.018
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.use_denoising = use_denoise
    if use_denoise:
        try:
            scene.cycles.denoiser = "OPTIX"
        except Exception:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"

    prefs = bpy.context.preferences.addons["cycles"].preferences
    activated = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            ok = False
            for d in prefs.devices:
                if d.type == backend:
                    d.use = True
                    ok = True
                else:
                    d.use = False
            if ok:
                scene.cycles.device = "GPU"
                activated = backend
                break
        except Exception:
            pass
    if activated == "CPU":
        scene.cycles.device = "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure
    scene.view_settings.gamma = 1.0
    return activated


def apply_pass_state(scene, pass_name, samples_cycles=28):
    """在完全同一个 .blend 与同一台相机下，切换 4 种渲染阶段"""
    mat_library.ensure_override_materials()
    vl = scene.view_layers[0]
    vol_obj = bpy.data.objects.get("Atmosphere_VolumeBox")
    oculus_light = bpy.data.objects.get("Key_OculusGodRay")
    win_light = bpy.data.objects.get("Key_WindowSunShaft")
    world_bg = scene.world.node_tree.nodes.get("Background")

    # 先恢复全部默认开启状态
    vl.material_override = None
    if vol_obj:
        vol_obj.hide_render = False
    if oculus_light:
        oculus_light.hide_render = False
    if win_light:
        win_light.hide_render = False

    if pass_name == "wireframe":
        vl.material_override = bpy.data.materials["Mat_Override_Wireframe"]
        if vol_obj:
            vol_obj.hide_render = True
        if world_bg:
            world_bg.inputs["Color"].default_value = (0.012, 0.028, 0.062, 1.0)
            world_bg.inputs["Strength"].default_value = 0.65
        lighting_camera.setup_compositor(scene, enabled=False)
        scene.cycles.samples = 8
        scene.cycles.max_bounces = 2
        scene.cycles.use_denoising = True
        scene.view_settings.exposure = 0.15

    elif pass_name == "clay":
        vl.material_override = bpy.data.materials["Mat_Override_Clay"]
        if vol_obj:
            vol_obj.hide_render = True
        if oculus_light:
            oculus_light.hide_render = True
        if win_light:
            win_light.hide_render = True
        if world_bg:
            world_bg.inputs["Color"].default_value = (0.48, 0.52, 0.58, 1.0)
            world_bg.inputs["Strength"].default_value = 1.15
        lighting_camera.setup_compositor(scene, enabled=False)
        scene.cycles.samples = 14
        scene.cycles.max_bounces = 4
        scene.cycles.use_denoising = True
        scene.view_settings.exposure = -0.35

    elif pass_name == "material":
        vl.material_override = None
        if vol_obj:
            vol_obj.hide_render = True
        if oculus_light:
            oculus_light.hide_render = True
        if win_light:
            win_light.hide_render = True
        for obj in bpy.data.objects:
            if obj.type == "LIGHT" and obj.name.startswith("Lantern_WarmPt_"):
                obj.hide_render = True
        if world_bg:
            world_bg.inputs["Color"].default_value = (0.55, 0.58, 0.62, 1.0)
            world_bg.inputs["Strength"].default_value = 1.65
        lighting_camera.setup_compositor(scene, enabled=False)
        scene.cycles.samples = 16
        scene.cycles.max_bounces = 4
        scene.cycles.use_denoising = True
        scene.view_settings.exposure = -0.20

    else:  # cycles 终极电影光追成片
        vl.material_override = None
        if vol_obj:
            vol_obj.hide_render = False
        for obj in bpy.data.objects:
            if obj.type == "LIGHT":
                obj.hide_render = False
        if world_bg:
            world_bg.inputs["Color"].default_value = (0.018, 0.036, 0.082, 1.0)
            world_bg.inputs["Strength"].default_value = 0.24
        lighting_camera.setup_compositor(scene, enabled=True)
        try:
            scene.view_settings.look = "AgX - Punchy"
        except Exception:
            pass
        scene.cycles.samples = samples_cycles
        scene.cycles.max_bounces = 8
        scene.cycles.use_denoising = True
        scene.view_settings.exposure = -0.05


def collect_metrics():
    """统计场景真实工程拓扑与代码行数指标（杜绝拍脑袋编数）"""
    deps = bpy.context.evaluated_depsgraph_get()
    total_objs = 0
    mesh_objs = 0
    verts = 0
    faces = 0
    tris = 0
    for obj in bpy.data.objects:
        total_objs += 1
        if obj.type == "MESH" and obj.name != "Atmosphere_VolumeBox":
            mesh_objs += 1
            ev = obj.evaluated_get(deps)
            me = ev.to_mesh()
            verts += len(me.vertices)
            faces += len(me.polygons)
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            ev.to_mesh_clear()

    py_files = sorted(f for f in os.listdir(THIS_DIR) if f.endswith(".py"))
    code_lines = 0
    for f in py_files:
        with open(os.path.join(THIS_DIR, f), "r", encoding="utf-8") as fh:
            code_lines += sum(1 for _ in fh)

    return {
        "blender_version": bpy.app.version_string,
        "python_modules": py_files,
        "python_module_count": len(py_files),
        "total_code_lines": code_lines,
        "total_objects": total_objs,
        "mesh_objects": mesh_objs,
        "vertices": verts,
        "faces": faces,
        "triangles": tris,
        "materials": len(bpy.data.materials),
        "external_assets": 0,
    }


def build_fresh_scene(total_frames=600):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = total_frames
    mats = mat_library.build_materials()
    arch_rotunda.build_rotunda(mats)
    hero_armillary.build_armillary(mats, total_frames=total_frames)
    mech_gears_stairs.build_gears_and_stairs(mats, total_frames=total_frames)
    _, lantern_pos = props_observatory.build_props(mats)
    lighting_camera.setup_world_and_lighting(scene, lantern_pos)
    lighting_camera.setup_cameras(scene, total_frames=total_frames)
    return scene


def main():
    args = parse_args()
    os.makedirs(args.out, exist_ok=True)
    t_all = time.time()

    if args.mode == "gate":
        t_build0 = time.time()
        scene = build_fresh_scene(total_frames=args.end)
        build_sec = round(time.time() - t_build0, 2)
        backend = configure_cycles(scene, 1080, 1920, args.fps, args.samples)

        # 保存完整可二次编辑的 .blend 工程文件
        bpy.ops.wm.save_as_mainfile(filepath=args.blend)
        metrics = collect_metrics()
        metrics["gpu_backend"] = backend
        metrics["build_seconds"] = build_sec
        metrics["blend_file"] = args.blend
        metrics["blend_size_mb"] = round(os.path.getsize(args.blend) / (1024 * 1024), 2)

        scene.render.image_settings.file_format = "PNG"
        scene.frame_set(args.gate_frame)
        scene.camera = bpy.data.objects["Cam_VerticalHero"]

        pass_times = {}
        for idx, pname in enumerate(("wireframe", "clay", "material", "cycles"), start=1):
            apply_pass_state(scene, pname, samples_cycles=args.samples)
            out_png = os.path.join(args.out, f"gate_0{idx}_{pname}.png")
            scene.render.filepath = out_png
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            dt = round(time.time() - t0, 2)
            pass_times[pname] = dt
            print(f"[GATE] {pname} -> {out_png} ({dt}s)", flush=True)

        # 额外输出特写静帧与 16:9 横幅大片（用于公众号长文与头图）
        apply_pass_state(scene, "cycles", samples_cycles=max(args.samples, 36))
        scene.camera = bpy.data.objects["Cam_CloseupHero"]
        scene.render.resolution_x = 1080
        scene.render.resolution_y = 1440
        out_close = os.path.join(args.out, "gate_05_closeup_3x4.png")
        scene.render.filepath = out_close
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        pass_times["closeup_3x4"] = round(time.time() - t0, 2)

        scene.camera = bpy.data.objects["Cam_Wide16x9"]
        scene.render.resolution_x = 1920
        scene.render.resolution_y = 1080
        out_wide = os.path.join(args.out, "gate_06_wide_16x9.png")
        scene.render.filepath = out_wide
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        pass_times["wide_16x9"] = round(time.time() - t0, 2)

        metrics["single_frame_seconds"] = pass_times
        metrics["gate_total_seconds"] = round(time.time() - t_all, 2)
        m_path = os.path.join(args.out, "metrics.json")
        with open(m_path, "w", encoding="utf-8") as fh:
            json.dump(metrics, fh, ensure_ascii=False, indent=2)
        print("[METRICS] " + json.dumps(metrics, ensure_ascii=False), flush=True)

    elif args.mode == "stills":
        # 导出 4 态同机位 16:9 宽屏高清图（供公众号长文 4 连图与小绿书高视觉图）
        bpy.ops.wm.open_mainfile(filepath=args.blend)
        scene = bpy.context.scene
        configure_cycles(scene, 1920, 1080, args.fps, args.samples)
        scene.camera = bpy.data.objects["Cam_Wide16x9"]
        scene.frame_set(args.gate_frame)
        scene.render.image_settings.file_format = "PNG"
        for idx, pname in enumerate(("wireframe", "clay", "material", "cycles"), start=1):
            apply_pass_state(scene, pname, samples_cycles=max(args.samples, 40))
            out_png = os.path.join(args.out, f"wide_0{idx}_{pname}.png")
            scene.render.filepath = out_png
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"[STILL_WIDE] {pname} -> {out_png} ({round(time.time()-t0, 2)}s)", flush=True)

    elif args.mode == "pass":
        bpy.ops.wm.open_mainfile(filepath=args.blend)
        scene = bpy.context.scene
        configure_cycles(scene, 1080, 1920, args.fps, args.samples)
        scene.camera = bpy.data.objects["Cam_VerticalHero"]
        apply_pass_state(scene, args.pass_name, samples_cycles=args.samples)

        scene.frame_start = args.start
        scene.frame_end = args.end
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.ffmpeg.ffmpeg_preset = "GOOD"
        out_mp4 = os.path.join(args.out, f"pass_{args.pass_name}_{args.start:04d}_{args.end:04d}.mp4")
        scene.render.filepath = out_mp4

        t0 = time.time()
        bpy.ops.render.render(animation=True)
        dt = round(time.time() - t0, 2)
        n_f = args.end - args.start + 1
        print(f"[PASS_DONE] {args.pass_name} ({n_f} frames) -> {out_mp4} in {dt}s ({round(dt/max(n_f,1), 2)}s/f)", flush=True)


if __name__ == "__main__":
    main()
