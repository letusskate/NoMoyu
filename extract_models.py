"""
No Touch Fish (不摸鱼) - MediaPipe 模型提取脚本
从 MediaPipe 包中提取模型文件到 resources 目录
"""

import os
import sys
import shutil
import pkgutil
from pathlib import Path


def get_mediapipe_cache_dir():
    """获取 MediaPipe 缓存目录"""
    if sys.platform == 'win32':
        # Windows
        cache_dir = os.path.join(os.environ.get('APPDATA', ''), 'mediapipe')
    elif sys.platform == 'darwin':
        # macOS
        cache_dir = os.path.join(os.path.expanduser('~'), 'Library', 'Caches', 'mediapipe')
    else:
        # Linux
        cache_dir = os.path.join(os.path.expanduser('~'), '.cache', 'mediapipe')
    
    return cache_dir


def find_model_files():
    """
    查找 MediaPipe 包中的模型文件
    返回模型文件路径列表
    """
    model_files = []
    
    # 方法 1: 从缓存目录查找
    cache_dir = get_mediapipe_cache_dir()
    print(f"Checking cache directory: {cache_dir}")
    
    if os.path.exists(cache_dir):
        for root, dirs, files in os.walk(cache_dir):
            for file in files:
                if file.endswith(('.tflite', '.task')):
                    full_path = os.path.join(root, file)
                    model_files.append(('cache', full_path, file))
                    print(f"  Found in cache: {file} ({os.path.getsize(full_path) / 1024 / 1024:.2f} MB)")
    
    # 方法 2: 从 mediapipe 包中查找
    try:
        import mediapipe as mp
        mp_path = os.path.dirname(mp.__file__)
        print(f"\nChecking mediapipe package directory: {mp_path}")
        
        # 查找 modules 目录
        modules_dir = os.path.join(mp_path, 'modules')
        if os.path.exists(modules_dir):
            for root, dirs, files in os.walk(modules_dir):
                for file in files:
                    if file.endswith(('.tflite', '.task')):
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, mp_path)
                        model_files.append(('package', full_path, rel_path))
                        print(f"  Found in package: {rel_path} ({os.path.getsize(full_path) / 1024 / 1024:.2f} MB)")
        
        # 查找 python/_runtime 目录 (新版本)
        runtime_dir = os.path.join(mp_path, 'python', '_runtime')
        if os.path.exists(runtime_dir):
            for root, dirs, files in os.walk(runtime_dir):
                for file in files:
                    if file.endswith(('.tflite', '.task')):
                        full_path = os.path.join(root, file)
                        rel_path = os.path.relpath(full_path, mp_path)
                        model_files.append(('package', full_path, rel_path))
                        print(f"  Found in runtime: {rel_path} ({os.path.getsize(full_path) / 1024 / 1024:.2f} MB)")
                        
    except Exception as e:
        print(f"Error checking mediapipe package: {e}")
    
    return model_files


def extract_to_resources(target_dir=None):
    """
    提取模型文件到 resources 目录
    
    Args:
        target_dir: 目标目录，默认为项目根目录的 resources 文件夹
    """
    if target_dir is None:
        target_dir = os.path.join(os.path.dirname(__file__), 'resources')
    
    # 创建目标目录
    os.makedirs(target_dir, exist_ok=True)
    print(f"Target directory: {target_dir}\n")
    
    # 查找模型文件
    model_files = find_model_files()
    
    if not model_files:
        print("\n❌ No model files found!")
        print("Please run this script after initializing MediaPipe models:")
        print("  python -c \"import mediapipe as mp; mp.solutions.face_mesh.FaceMesh(); mp.solutions.pose.Pose()\"")
        return False
    
    # 复制模型文件
    print(f"\nCopying {len(model_files)} model files to resources directory...")
    copied_count = 0
    
    for source_type, source_path, file_name in model_files:
        try:
            # 对于缓存目录的文件，直接复制
            if source_type == 'cache':
                dest_path = os.path.join(target_dir, file_name)
                shutil.copy2(source_path, dest_path)
                print(f"  ✓ Copied: {file_name}")
                copied_count += 1
            # 对于包中的文件，保持目录结构
            elif source_type == 'package':
                # 创建子目录
                dest_path = os.path.join(target_dir, 'mediapipe', file_name)
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                shutil.copy2(source_path, dest_path)
                print(f"  ✓ Copied: mediapipe/{file_name}")
                copied_count += 1
        except Exception as e:
            print(f"  ✗ Failed to copy {file_name}: {e}")
    
    print(f"\n{'='*50}")
    print(f"Extraction completed!")
    print(f"  Total found: {len(model_files)}")
    print(f"  Copied: {copied_count}")
    print(f"  Target: {target_dir}")
    print(f"{'='*50}")
    
    # 生成使用说明
    readme_path = os.path.join(target_dir, 'MODELS_README.txt')
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write("MediaPipe Models Directory\n")
        f.write("="*50 + "\n\n")
        f.write("This directory contains MediaPipe model files extracted from the mediapipe package.\n")
        f.write("These models are used by FocusGuard for face mesh and pose detection.\n\n")
        f.write("Files:\n")
        for _, source_path, file_name in model_files:
            size = os.path.getsize(source_path) if os.path.exists(source_path) else 0
            f.write(f"  - {file_name} ({size / 1024 / 1024:.2f} MB)\n")
    
    print(f"\n📝 Created usage guide: {readme_path}")
    
    return copied_count > 0


if __name__ == '__main__':
    print("="*50)
    print("MediaPipe Model Extractor")
    print("="*50)
    print()
    
    # 首先确保模型已下载
    print("Step 1: Ensuring MediaPipe models are downloaded...")
    try:
        import mediapipe as mp
        print("  Initializing FaceMesh...")
        mp.solutions.face_mesh.FaceMesh(max_num_faces=1, refine_landmarks=True)
        print("  Initializing Pose...")
        mp.solutions.pose.Pose()
        print("  ✓ Models downloaded to cache\n")
    except Exception as e:
        print(f"  ✗ Failed to initialize models: {e}")
        print("  Please install mediapipe first: pip install mediapipe\n")
        sys.exit(1)
    
    # 提取模型
    print("Step 2: Extracting models to resources directory...")
    success = extract_to_resources()
    
    if success:
        print("\n✅ Success! Models are ready for packaging.")
        print("\nNext steps:")
        print("  1. Run quickpack.bat to package the application")
        print("  2. The models will be included in the exe file")
    else:
        print("\n❌ Failed to extract models.")
        sys.exit(1)
