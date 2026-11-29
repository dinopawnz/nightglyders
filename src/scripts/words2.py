import sys; sys.path.insert(0,'/home/claude/ng/scripts')
from veg import *
reset()
M_GOLD = mat("ng_word", color=(0.8, 0.6, 0.3), emis_color=(1.0, 0.78, 0.42), emis_strength=0.75, rough=0.35, metal=0.6)
M_WORD_SIDE = mat("ng_word_side", color=(0.08, 0.05, 0.12), rough=0.6, emis_color=(0.12, 0.05, 0.25), emis_strength=1.0)
def word(text, name, font="fonts/CinzelDecorative-Bold.ttf", size=1.0, depth=0.12, mat_front=M_GOLD):
    clear_scene()
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.font = bpy.data.fonts.load("/home/claude/ng/" + font, check_existing=True)
    cu.size = size; cu.extrude = depth; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.resolution_u = 2; cu.bevel_depth = 0.01; cu.bevel_resolution = 0
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob)
    # stand it up: text lies in Blender XY -> rotate so it faces MML +z (Blender -Y)
    ob.rotation_euler = (math.radians(90), 0, 0)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    ob.data.materials.clear(); ob.data.materials.append(mat_front); ob.data.materials.append(M_WORD_SIDE)
    # side faces get the dark material
    for p in ob.data.polygons:
        n = p.normal
        p.material_index = 0 if n.z > 0.7 else 1
    export([ob], name)



for k, txt in {"wd_hearth": "Hearth Ring", "wd_village": "Glyder Village", "wd_lodge": "Glyder Lodge"}.items():
    word(txt, k)
