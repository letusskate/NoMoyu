"""
MediaPipe 资源加载补丁
在导入 mediapipe 之前应用此补丁
"""

import os
import sys
from pathlib import Path

# 保存原始的资源查找函数
_original_get_data = None
_resources_path = None


def setup_resources_path():
    """
    设置 resources 路径
    """
    global _resources_path
    
    if getattr(sys, 'frozen', False):
        # 打包后的环境
        if hasattr(sys, '_MEIPASS'):
            _resources_path = os.path.join(sys._MEIPASS, 'resources')
        else:
            _resources_path = os.path.join(os.path.dirname(sys.executable), 'resources')
    else:
        # 开发环境
        _resources_path = os.path.join(os.path.dirname(__file__), '..', 'resources')
    
    # 转换为绝对路径
    _resources_path = os.path.abspath(_resources_path)
    
    print(f"[MediaPipe Patch] Resources path: {_resources_path}")
    
    # 检查路径是否存在
    if os.path.exists(_resources_path):
        print(f"[MediaPipe Patch] Resources directory exists: {_resources_path}")
        
        # 检查 mediapipe 子目录
        mediapipe_dir = os.path.join(_resources_path, 'mediapipe')
        if os.path.exists(mediapipe_dir):
            print(f"[MediaPipe Patch] Mediapipe directory exists: {mediapipe_dir}")
            
            # 列出模型文件
            model_count = 0
            for root, dirs, files in os.walk(mediapipe_dir):
                for file in files:
                    if file.endswith('.tflite'):
                        model_count += 1
            print(f"[MediaPipe Patch] Found {model_count} model files")
        else:
            print(f"[MediaPipe Patch] WARNING: Mediapipe directory NOT found: {mediapipe_dir}")
    else:
        print(f"[MediaPipe Patch] WARNING: Resources directory NOT found: {_resources_path}")
    
    return _resources_path


def patched_get_data(package, resource):
    """
    补丁 pkgutil.get_data 函数
    如果请求的是 mediapipe 的模型文件，从 resources 目录加载
    """
    global _original_get_data, _resources_path
    
    # 如果是 mediapipe 包且 resources_path 已设置
    if _resources_path and package and package.startswith('mediapipe'):
        # 检查是否是模型文件
        if resource.endswith(('.tflite', '.task', '.pb', '.bin')):
            # 构建 resources 目录中的路径
            # 例如：modules/face_landmark/face_landmark.tflite
            resource_path = os.path.join(_resources_path, 'mediapipe', resource.replace('/', os.sep).replace('\\', os.sep))
            
            if os.path.exists(resource_path):
                print(f"[MediaPipe Patch] Loading model from resources: {resource}")
                print(f"[MediaPipe Patch]   -> {resource_path}")
                with open(resource_path, 'rb') as f:
                    return f.read()
            else:
                print(f"[MediaPipe Patch] Model NOT found in resources: {resource}")
                print(f"[MediaPipe Patch]   Checked: {resource_path}")
                # 回退到原始方法
    
    # 使用原始方法
    if _original_get_data:
        return _original_get_data(package, resource)
    else:
        # 如果原始函数不存在，使用 pkgutil.get_data
        import pkgutil
        return pkgutil.get_data(package, resource)


def apply_patch():
    """
    应用补丁
    必须在导入 mediapipe 之前调用！
    """
    global _original_get_data
    
    # 检查是否已经导入 mediapipe
    if 'mediapipe' in sys.modules:
        print("Warning: mediapipe already imported, patch may not work")
        return False
    
    # 设置 resources 路径
    setup_resources_path()
    
    # 保存原始的 get_data 函数
    import pkgutil
    _original_get_data = pkgutil.get_data
    
    # 应用补丁
    pkgutil.get_data = patched_get_data
    
    print("MediaPipe resource patch applied successfully!")
    return True


def remove_patch():
    """移除补丁"""
    global _original_get_data
    if _original_get_data:
        import pkgutil
        pkgutil.get_data = _original_get_data
