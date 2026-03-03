import sys
sys.path.append('src')

print("测试模块导入...")

try:
    from tracker import FocusTracker
    print("✓ tracker.py 导入成功")
    
    tracker = FocusTracker()
    print("✓ FocusTracker 初始化成功")
    
    tracker.close()
    print("✓ FocusTracker 资源释放成功")
except Exception as e:
    print(f"✗ tracker 模块错误: {e}")
    import traceback
    traceback.print_exc()

print()

try:
    from logic import StateDetector
    print("✓ logic.py 导入成功")
    
    detector = StateDetector()
    print("✓ StateDetector 初始化成功")
    print("✓ 所有模块测试通过！")
except Exception as e:
    print(f"✗ logic 模块错误: {e}")
    import traceback
    traceback.print_exc()
