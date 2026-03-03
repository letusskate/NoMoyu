"""
MediaPipe 模型下载脚本
用于下载 FaceMesh 和 Pose 模型到本地 resources 文件夹
"""

import os
import sys
import urllib.request
import hashlib
from pathlib import Path


# MediaPipe 模型文件信息（模型哈希和 URL）
# 这些模型文件会在首次运行时自动下载并缓存
MEDIAPLACE_MODELS = {
    'face_landmark.task': {
        'url': 'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task',
        'description': 'Face Landmark Detection Model'
    },
    'pose_landmarker_lite.task': {
        'url': 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task',
        'description': 'Pose Landmark Detection Model (Lite)'
    },
    'pose_landmarker_full.task': {
        'url': 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task',
        'description': 'Pose Landmark Detection Model (Full)'
    },
    'pose_landmarker_heavy.task': {
        'url': 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task',
        'description': 'Pose Landmark Detection Model (Heavy)'
    }
}


def get_resources_dir():
    """获取 resources 目录路径"""
    if getattr(sys, 'frozen', False):
        # 打包后的环境
        if hasattr(sys, '_MEIPASS'):
            return os.path.join(sys._MEIPASS, 'resources')
        else:
            return os.path.join(os.path.dirname(sys.executable), 'resources')
    else:
        # 开发环境
        return os.path.join(os.path.dirname(__file__), 'resources')


def download_file(url, dest_path, description="File"):
    """
    下载文件并显示进度
    
    Args:
        url: 下载 URL
        dest_path: 目标路径
        description: 文件描述
    """
    print(f"Downloading {description}...")
    print(f"URL: {url}")
    print(f"Destination: {dest_path}")
    
    def report_progress(block_num, block_size, total_size):
        downloaded = block_num * block_size
        percent = min(downloaded * 100 / total_size, 100)
        print(f"\rProgress: {percent:.1f}%", end='')
    
    try:
        urllib.request.urlretrieve(url, dest_path, report_progress)
        print(f"\n✓ {description} downloaded successfully!")
        return True
    except Exception as e:
        print(f"\n✗ Failed to download {description}: {e}")
        return False


def download_mediapipe_models(resources_dir=None):
    """
    下载 MediaPipe 模型文件
    
    Args:
        resources_dir: resources 目录路径，默认使用当前目录的 resources 文件夹
    """
    if resources_dir is None:
        resources_dir = get_resources_dir()
    
    # 创建 resources 目录
    os.makedirs(resources_dir, exist_ok=True)
    print(f"Resources directory: {resources_dir}")
    
    # 需要下载的模型（FaceMesh 和 Pose）
    models_to_download = [
        'face_landmark.task',  # FaceMesh 使用
        'pose_landmarker_full.task'  # Pose 使用
    ]
    
    downloaded_count = 0
    failed_count = 0
    
    for model_name in models_to_download:
        if model_name not in MEDIAPLACE_MODELS:
            print(f"⚠ Unknown model: {model_name}")
            failed_count += 1
            continue
        
        model_info = MEDIAPLACE_MODELS[model_name]
        model_path = os.path.join(resources_dir, model_name)
        
        # 检查是否已存在
        if os.path.exists(model_path):
            print(f"✓ {model_name} already exists, skipping...")
            downloaded_count += 1
            continue
        
        # 下载模型
        if download_file(model_info['url'], model_path, model_info['description']):
            downloaded_count += 1
        else:
            failed_count += 1
    
    print("\n" + "="*50)
    print(f"Download completed!")
    print(f"  Successful: {downloaded_count}")
    print(f"  Failed: {failed_count}")
    print("="*50)
    
    return failed_count == 0


def verify_models(resources_dir=None):
    """
    验证模型文件是否存在
    
    Args:
        resources_dir: resources 目录路径
    
    Returns:
        bool: 所有模型都存在返回 True
    """
    if resources_dir is None:
        resources_dir = get_resources_dir()
    
    required_models = [
        'face_landmark.task',
        'pose_landmarker_full.task'
    ]
    
    all_exist = True
    for model_name in required_models:
        model_path = os.path.join(resources_dir, model_name)
        if os.path.exists(model_path):
            file_size = os.path.getsize(model_path)
            print(f"✓ {model_name} exists ({file_size / 1024 / 1024:.2f} MB)")
        else:
            print(f"✗ {model_name} NOT found")
            all_exist = False
    
    return all_exist


if __name__ == '__main__':
    print("="*50)
    print("MediaPipe Model Downloader")
    print("="*50)
    print()
    
    # 验证现有模型
    print("Checking existing models...")
    if verify_models():
        print("\n✓ All models are present!")
    else:
        print("\n⚠ Some models are missing, downloading...")
        print()
        success = download_mediapipe_models()
        if success:
            print("\n✓ All models downloaded successfully!")
        else:
            print("\n✗ Some models failed to download.")
            sys.exit(1)
