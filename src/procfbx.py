import bpy
import os
import argparse
import json

def load_config():
    # 尝试从标准位置读取配置
    config_paths = [
        "config.json",
        os.path.join(os.path.dirname(__file__), "config.json")
    ]
    
    for path in config_paths:
        if os.path.exists(path):
            with open(path, 'r') as f:
                return json.load(f)
    return {}

# ===== fbx utilities =====
def extract_mesh():
    """
    删除动画，保留除动画以外的所有信息（网格、材质、Armature绑定等）
    """
    print("\n" + "="*50)
    print("执行 extract_mesh: 删除动画，保留网格和绑定")
    print("="*50)
    
    # 1. 找到场景中的 Armature 对象
    armature_obj = None
    mesh_obj = None
    
    for obj in bpy.data.objects:
        if obj.type == 'ARMATURE':
            armature_obj = obj
            # 查找 Armature 下的子物体（Mesh）
            for child in obj.children:
                if child.type == 'MESH':
                    mesh_obj = child
                    break
            break
    
    if not armature_obj:
        print("错误: 未找到 Armature 对象")
        return None
    
    if not mesh_obj:
        print("警告: 未找到 Mesh 对象，可能已经分离")
    
    print(f"找到 Armature: {armature_obj.name}")
    if mesh_obj:
        print(f"找到 Mesh: {mesh_obj.name}")
    
    # 2. 删除所有动画数据
    # 删除动作（Actions）
    actions_removed = 0
    for action in bpy.data.actions:
        bpy.data.actions.remove(action)
        actions_removed += 1
    
    # 删除 NLA 条带和动画数据
    if armature_obj.animation_data:
        # 清除 NLA 轨道
        if armature_obj.animation_data.nla_tracks:
            armature_obj.animation_data.nla_tracks.clear()
        # 清除动作
        armature_obj.animation_data.action = None
        print("已清除 Armature 的动画数据")
    
    # 删除场景中的动画相关节点（如果有）
    for obj in bpy.data.objects:
        if obj.animation_data:
            obj.animation_data_clear()
    
    # 删除所有动画曲线（F-Curves）
    for curve in bpy.data.curves:
        if curve.animation_data:
            curve.animation_data_clear()
    
    print(f"已删除 {actions_removed} 个动作（Actions）")
    print("完成: 所有动画数据已删除，网格和材质已保留")
    
    return armature_obj, mesh_obj

def extract_motion():
    """
    删除 armature 下面的 mesh 以及它的材质、texture 等。
    只保留动画和 armature
    """
    print("\n" + "="*50)
    print("执行 extract_motion: 删除网格和材质，只保留动画和骨骼")
    print("="*50)
    
    # 1. 找到场景中的 Armature 对象及其下的 Mesh
    armature_obj = None
    mesh_objects_to_delete = []
    
    for obj in bpy.data.objects:
        if obj.type == 'ARMATURE':
            armature_obj = obj
            # 找到所有子物体中的 Mesh
            for child in obj.children:
                if child.type == 'MESH':
                    mesh_objects_to_delete.append(child)
            break
    
    if not armature_obj:
        print("错误: 未找到 Armature 对象")
        return None
    
    if not mesh_objects_to_delete:
        print("警告: 未找到需要删除的 Mesh 对象")
    
    # 2. 记录要删除的材质和纹理
    materials_to_check = set()
    images_to_check = set()
    
    # 收集 Mesh 使用的材质和纹理
    for mesh_obj in mesh_objects_to_delete:
        if mesh_obj.data and hasattr(mesh_obj.data, 'materials'):
            for material in mesh_obj.data.materials:
                if material:
                    materials_to_check.add(material)
                    # 收集材质使用的纹理
                    if material.node_tree:
                        for node in material.node_tree.nodes:
                            if node.type == 'TEX_IMAGE' and node.image:
                                images_to_check.add(node.image)
    
    # 3. 删除 Mesh 对象
    for mesh_obj in mesh_objects_to_delete:
        mesh_name = mesh_obj.name
        mesh_data = mesh_obj.data
        
        # 删除 Mesh 对象
        bpy.data.objects.remove(mesh_obj, do_unlink=True)
        print(f"已删除 Mesh 对象: {mesh_name}")
        
        # 删除 Mesh 数据（如果没有其他对象使用）
        if mesh_data and mesh_data.users == 0:
            mesh_data_name=mesh_data.name
            bpy.data.meshes.remove(mesh_data)
            print(f"已删除 Mesh 数据: {mesh_data_name}")
    
    # 4. 删除材质（如果没有其他对象使用）
    materials_removed = 0
    for material in materials_to_check:
        if material and material.users == 0:
            material_name = material.name
            bpy.data.materials.remove(material)
            materials_removed += 1
            print(f"已删除材质: {material_name}")
    
    # 5. 删除纹理/图像（如果没有其他对象使用）
    images_removed = 0
    for image in images_to_check:
        if image and image.users == 0:
            image_name = image.name
            bpy.data.images.remove(image)
            images_removed += 1
            print(f"已删除纹理: {image_name}")
    
    # 6. 清理未使用的数据块
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    
    print(f"完成: 已删除 {len(mesh_objects_to_delete)} 个网格，{materials_removed} 个材质，{images_removed} 个纹理")
    print(f"保留: Armature '{armature_obj.name}' 及其动画数据")
    
    return armature_obj

def import_fbx(filepath):
    # 清空当前场景，以免遗留物体干扰
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 导入 FBX 文件
    # 注意：如果路径中包含中文或空格，可能需要特殊处理
    if not os.path.exists(filepath):
        print(f"错误：找不到文件 {filepath}")
    else:
        bpy.ops.import_scene.fbx(filepath=filepath)
        print(f"成功导入: {filepath}")

def export_fbx(filepath, embed_textures=True):
    """
    导出 FBX 文件，可选择是否将纹理嵌入文件中
    
    参数:
        filepath: 导出路径（如 "C:/output/model.fbx"）
        embed_textures: 是否将纹理嵌入 FBX 文件（默认 True）
    """
    print("\n" + "="*50)
    print(f"执行 export_fbx: 导出到 {filepath}")
    print("="*50)
    
    # 确保导出目录存在
    export_dir = os.path.dirname(filepath)
    if export_dir and not os.path.exists(export_dir):
        os.makedirs(export_dir)
        print(f"创建目录: {export_dir}")
    
    # 选择要导出的对象（所有可见对象）
    # 清除之前的选中状态
    bpy.ops.object.select_all(action='DESELECT')
    
    # 选中所有对象（或者只选 Armature 及其子物体）
    for obj in bpy.data.objects:
        if obj.type in ['ARMATURE', 'MESH', 'CAMERA', 'LIGHT']:
            obj.select_set(True)
    
    # 获取当前选中的对象列表
    selected_objects = [obj for obj in bpy.context.selected_objects]
    print(f"将导出 {len(selected_objects)} 个对象")
    
    # 导出 FBX 设置
    export_settings = {
        'filepath': filepath,
        'use_selection': True,           # 只导出选中的对象
        'global_scale': 1.0,              # 全局缩放
        'apply_unit_scale': True,         # 应用单位缩放
        'apply_scale_options': 'FBX_SCALE_NONE',  # 缩放选项
        'axis_up': 'Y',                   # 上轴
        'axis_forward': '-Z',             # 前向轴
        
        # 几何体设置
        'mesh_smooth_type': 'EDGE',       # 平滑类型
        'use_mesh_modifiers': True,       # 应用修改器
        'use_mesh_edges': False,          # 不导出边数据
        
        # 材质和纹理 - 关键设置
        'path_mode': 'COPY',              # 复制纹理到 FBX
        'embed_textures': embed_textures, # 嵌入纹理到 FBX 文件
        'use_custom_props': False,        # 不使用自定义属性
        
        # 动画设置
        'bake_anim': True,                # 烘焙动画
        'bake_anim_use_all_bones': True,  # 烘焙所有骨骼
        'bake_anim_use_nla_strips': True, # 使用 NLA 条带
        'bake_anim_use_all_actions': True, # 使用所有动作
        
        # 骨骼设置
        'armature_nodetype': 'NULL',      # 骨骼节点类型
        
        # 其他
        'batch_mode': 'OFF',              # 非批量模式
    }
    
    try:
        # 执行导出
        bpy.ops.export_scene.fbx(**export_settings)
        
        if embed_textures:
            print(f"✓ 导出成功: {filepath}")
            print(f"  - 纹理已嵌入 FBX 文件")
        else:
            print(f"✓ 导出成功: {filepath}")
            print(f"  - 纹理未嵌入，使用相对路径")
        
        # 获取文件大小
        if os.path.exists(filepath):
            file_size = os.path.getsize(filepath) / (1024 * 1024)  # MB
            print(f"  - 文件大小: {file_size:.2f} MB")
        
        return True
        
    except Exception as e:
        print(f"✗ 导出失败: {e}")
        return False
# ===== processor     =====
def traverse_dir(root_path, process_func):
    """
    遍历给定文件夹里的所有子文件夹（非递归），对每个子文件夹执行指定的函数
    
    参数:
        root_path: 要遍历的根文件夹路径
        process_func: 要对每个子文件夹执行的函数，该函数接收文件夹路径作为参数
    """
    if not os.path.exists(root_path):
        print(f"错误: 路径不存在 - {root_path}")
        return
    
    if not os.path.isdir(root_path):
        print(f"错误: 不是文件夹 - {root_path}")
        return
    
    # 获取直接子文件夹（非递归）
    sub_folders = []
    for item in os.listdir(root_path):
        item_path = os.path.join(root_path, item)
        if os.path.isdir(item_path):
            sub_folders.append(item_path)
    
    print(f"\n遍历文件夹: {root_path}")
    print(f"找到 {len(sub_folders)} 个子文件夹")
    
    # 对每个子文件夹执行处理函数
    for i, folder_path in enumerate(sub_folders, 1):
        print(f"\n[{i}/{len(sub_folders)}] 处理文件夹: {folder_path}")
        try:
            process_func(folder_path)
        except Exception as e:
            print(f"  处理失败: {e}")
    
    print(f"\n完成遍历，共处理 {len(sub_folders)} 个文件夹")

def process_fbx_in_folder(folder_path):
    """
    读取给定文件夹下的所有fbx文件（非递归），并执行处理函数
    注意：这个函数内部直接调用导入和处理逻辑，不通过参数传递函数
    """
    if not os.path.exists(folder_path):
        print(f"错误: 路径不存在 - {folder_path}")
        return
    
    if not os.path.isdir(folder_path):
        print(f"错误: 不是文件夹 - {folder_path}")
        return
    
    # 收集所有.fbx文件（非递归，只查找当前文件夹）
    fbx_files = []
    for file in os.listdir(folder_path):
        if file.lower().endswith('.fbx'):
            fbx_path = os.path.join(folder_path, file)
            fbx_files.append(fbx_path)
    
    if not fbx_files:
        print(f"在 {folder_path} 中未找到 FBX 文件")
        return
    
    print(f"找到 {len(fbx_files)} 个 FBX 文件")
    
    # 对每个FBX文件执行处理
    for i, fbx_path in enumerate(fbx_files, 1):
        print(f"\n  [{i}/{len(fbx_files)}] 处理: {os.path.basename(fbx_path)}")
        try:
            # 这里直接调用处理函数，不通过参数传递
            process_single_fbx(fbx_path, i==1)
        except Exception as e:
            print(f"    处理失败: {e}")
            import traceback
            traceback.print_exc()

def process_single_fbx(fbx_path, extractMesh):
    """
    处理单个FBX文件
    
    参数:
        fbx_path: FBX文件路径
        extractMesh: 是否提取Mesh（True/False）
    """
    print(f"  处理FBX: {os.path.basename(fbx_path)}")
    
    # 获取文件所在目录和文件名
    file_dir = os.path.dirname(fbx_path)
    file_name = os.path.splitext(os.path.basename(fbx_path))[0]
    print(fbx_path)
    
    # 1. 导入FBX
    import_fbx(fbx_path)
    
    # 2. 根据extractMesh决定是否导出Mesh版本
    if extractMesh:
        mesh_output_path = os.path.join(file_dir, f"mesh.fbx")
        extract_mesh()
        export_fbx(mesh_output_path, embed_textures=True)
        print(f"  Mesh版本已导出到: {mesh_output_path}")
        # 注意：导出mesh后，场景状态已改变，需要重新导入原始FBX
        # 重新导入原始文件
        print("  重新导入原始文件以处理Motion...")
        import_fbx(fbx_path)
    
    # 3. 无论extractMesh是否为真，都导出Motion版本（覆盖原文件）
    extract_motion()
    export_fbx(fbx_path, embed_textures=False)  # 覆盖原文件
    print(f"  Motion版本已覆盖原文件: {fbx_path}")

config=load_config()

root_dir=config.get('directory')

traverse_dir(root_dir, process_fbx_in_folder)