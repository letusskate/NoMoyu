import numpy as np
from typing import Dict, Optional, Tuple
from collections import deque
import time


class StateDetector:
    """
    StateDetector 类：状态判定逻辑引擎
    检测坐姿不良、视线走神、发呆摸鱼和颈椎前探
    """
    
    def __init__(self, 
                 posture_threshold: float = 0.20,      # 头部下降阈值（20%）
                 shoulder_threshold: float = 40,        # 肩部倾斜阈值（像素）
                 gaze_outlier_frames: int = 20,         # 视线偏移帧数（增加，减少误报）
                 blank_stare_time: float = 20.0,        # 发呆时间（15秒，大幅放宽到 30 秒）
                 gaze_stability_threshold: float = 0.12, # 眼球稳定阈值（0.08大幅放宽）
                 neck_protrusion_threshold: float = 0.3): # 颈椎前探阈值
        """
        初始化状态检测器
        
        Args:
            posture_threshold: 头部高度下降比例阈值
            shoulder_threshold: 肩部倾斜像素阈值
            gaze_outlier_frames: 视线偏离边界的持续帧数
            blank_stare_time: 发呆时间阈值（秒）
            gaze_stability_threshold: 眼球位置稳定性阈值
            neck_protrusion_threshold: 颈椎前探阈值
        """
        # 配置参数
        self.posture_threshold = posture_threshold
        self.shoulder_threshold = shoulder_threshold
        self.gaze_outlier_frames = gaze_outlier_frames
        self.blank_stare_time = blank_stare_time
        self.gaze_stability_threshold = gaze_stability_threshold
        self.neck_protrusion_threshold = neck_protrusion_threshold
        
        # 历史数据缓存
        self.gaze_outlier_count = 0                 # 视线偏离帧数计数
        self.iris_position_history = deque(maxlen=40)  # 虹膜位置历史（约1.3秒 @30fps）
        self.iris_stare_start_time = None           # 发呆开始时间
        
        # 头部姿态历史 - 用于更稳定的视线判断
        self.head_pose_history = deque(maxlen=15)    # 头部位置历史
        
        # 状态标志
        self.current_state = 'focused'             # 当前状态
        self.state_start_time = time.time()         # 当前状态开始时间
        
        # 状态定义
        self.STATE_FOCUSED = 'focused'
        self.STATE_POOR_POSTURE = 'poor_posture'
        self.STATE_GAZE_DISTRACTED = 'gaze_distracted'
        self.STATE_BLANK_STARING = 'blank_staring'
        self.STATE_NECK_PROTRUSION = 'neck_protrusion'
        
        # 状态持续时间阈值（秒）- 超过此时间才触发警报（大幅增加，防止频繁警报）
        self.ALERT_THRESHOLD = 10.0
    
    def detect(self, features: Dict, tracker) -> Tuple[str, Dict]:
        """
        主检测函数，综合判断当前状态
        
        Args:
            features: tracker.process_frame() 返回的特征字典
            tracker: FocusTracker 实例（用于获取校准参数）
            
        Returns:
            (current_state, details)
            details: 包含详细检测信息的字典
        """
        details = {}
        
        # 检查是否已校准
        calibration_status = tracker.get_calibration_status()
        if not calibration_status['posture_calibrated'] or not calibration_status['gaze_calibrated']:
            details['reason'] = '未完成校准'
            return self.STATE_FOCUSED, details
        
        # 1. 检测颈椎前探（优先级最高，健康问题）
        neck_ok, neck_details = self._check_neck_protrusion(features, tracker)
        details.update(neck_details)
        
        # 2. 检测坐姿不良
        posture_ok, posture_details = self._check_posture(features, tracker)
        details.update(posture_details)
        
        # 3. 检测视线走神（改进版，结合头部姿态）
        gaze_ok, gaze_details = self._check_gaze_improved(features, tracker)
        details.update(gaze_details)
        
        # 4. 检测发呆摸鱼
        blank_ok, blank_details = self._check_blank_stare(features)
        details.update(blank_details)
        
        # 优先级：颈椎前探 > 坐姿不良 > 视线走神 > 发呆摸鱼 > 专注
        new_state = self.STATE_FOCUSED
        
        if not neck_ok:
            new_state = self.STATE_NECK_PROTRUSION
        elif not posture_ok:
            new_state = self.STATE_POOR_POSTURE
        elif not gaze_ok:
            new_state = self.STATE_GAZE_DISTRACTED
        elif not blank_ok:
            new_state = self.STATE_BLANK_STARING
        
        # 更新状态
        if new_state != self.current_state:
            self.current_state = new_state
            self.state_start_time = time.time()
        
        details['current_state'] = self.current_state
        details['state_duration'] = time.time() - self.state_start_time
        details['needs_alert'] = details['state_duration'] >= self.ALERT_THRESHOLD and self.current_state != self.STATE_FOCUSED
        
        return self.current_state, details
    
    def _check_neck_protrusion(self, features: Dict, tracker) -> Tuple[bool, Dict]:
        """
        检测颈椎前探（探头）
        
        原理：计算鼻尖与肩膀连线的垂直距离
        探头时，鼻尖会明显向前（Z轴）超出正常范围
        
        Returns:
            (is_ok, details)
        """
        details = {}
        
        # 获取鼻尖和肩膀坐标
        nose_tip = features['nose_tip']  # (x, y, z)
        left_shoulder = features['shoulders']['left']
        right_shoulder = features['shoulders']['right']
        
        # 计算肩膀中心点
        shoulder_center_x = (left_shoulder[0] + right_shoulder[0]) / 2
        shoulder_center_y = (left_shoulder[1] + right_shoulder[1]) / 2
        shoulder_center_z = (left_shoulder[2] + right_shoulder[2]) / 2
        
        # 计算鼻尖相对于肩膀中心的 Z 轴距离（MediaPipe 的 Z 轴，负数表示更靠近相机）
        # 探头时，鼻尖会比肩膀更靠近相机（Z 值更小/更负）
        nose_relative_z = nose_tip[2] - shoulder_center_z
        
        details['nose_relative_z'] = nose_relative_z
        
        # 记录到历史数据
        self.head_pose_history.append({
            'nose_relative_z': nose_relative_z,
            'nose_y': nose_tip[1]
        })
        
        # 如果历史数据不足，返回 OK
        if len(self.head_pose_history) < 10:
            return True, details
        
        # 计算最近的平均相对 Z 值
        recent_z_values = [h['nose_relative_z'] for h in self.head_pose_history]
        avg_nose_z = np.mean(recent_z_values)
        
        # 使用校准时的基准值比较
        # 如果校准时没有记录 Z 值，我们动态设置一个阈值
        # 探头时，鼻尖 Z 值会比肩膀小很多（更靠近相机）
        is_protruding = avg_nose_z < -self.neck_protrusion_threshold
        
        details['avg_nose_z'] = avg_nose_z
        details['is_protruding'] = is_protruding
        
        return not is_protruding, details
    
    def _check_posture(self, features: Dict, tracker) -> Tuple[bool, Dict]:
        """
        检测坐姿是否良好
        
        Returns:
            (is_ok, details)
        """
        details = {}
        
        # 获取当前鼻尖 Y 坐标
        current_head_y = features['nose_tip'][1]
        baseline_head_y = tracker.baseline_head_y
        
        # 计算头部高度下降比例
        head_drop_ratio = (current_head_y - baseline_head_y) / baseline_head_y
        details['head_drop_ratio'] = head_drop_ratio
        
        # 检测头部是否过低（阈值提高到 20%）
        head_too_low = head_drop_ratio > self.posture_threshold
        
        # 检测肩部倾斜
        left_shoulder = features['shoulders']['left']
        right_shoulder = features['shoulders']['right']
        shoulder_slope = abs(left_shoulder[1] - right_shoulder[1])
        baseline_slope = tracker.baseline_shoulder_slope
        shoulder_too_tilted = abs(shoulder_slope - baseline_slope) > self.shoulder_threshold
        
        details['shoulder_slope'] = shoulder_slope
        
        is_ok = not (head_too_low and not shoulder_too_tilted)
        
        return is_ok, details
    
    def _check_gaze_improved(self, features: Dict, tracker) -> Tuple[bool, Dict]:
        """
        改进的视线检测：结合头部姿态和眼球位置
        
        核心思想：
        1. 如果头部在转动，即使眼球位置变了也不算走神
        2. 只有当头部稳定但眼球位置超出边界时才算走神
        
        Returns:
            (is_ok, details)
        """
        details = {}
        
        # 1. 先检查头部是否在移动
        head_is_moving = False
        if len(self.head_pose_history) >= 5:
            recent_y_values = [h['nose_y'] for h in list(self.head_pose_history)[-5:]]
            y_std = np.std(recent_y_values)
            head_is_moving = y_std > 10  # 头部 Y 坐标变动超过 10 像素算在移动
        
        details['head_is_moving'] = head_is_moving
        
        # 如果头部在移动，暂时不算走神（给个缓冲）
        if head_is_moving:
            # 保持之前的计数，但不增加
            details['gaze_outlier_count'] = self.gaze_outlier_count
            return True, details
        
        # 2. 计算眼球相对位置（原有逻辑）
        # 计算左眼虹膜相对位置
        left_eye = features['left_eye']
        left_iris_center = features['left_iris']['center']
        
        eye_width_left = left_eye['right'][0] - left_eye['left'][0]
        eye_height_left = left_eye['bottom'][1] - left_eye['top'][1]
        
        if eye_width_left <= 0 or eye_height_left <= 0:
            return True, details
        
        offset_x_left = (left_iris_center[0] - left_eye['left'][0]) / eye_width_left
        offset_y_left = (left_iris_center[1] - left_eye['top'][1]) / eye_height_left
        
        # 计算右眼虹膜相对位置
        right_eye = features['right_eye']
        right_iris_center = features['right_iris']['center']
        
        eye_width_right = right_eye['right'][0] - right_eye['left'][0]
        eye_height_right = right_eye['bottom'][1] - right_eye['top'][1]
        
        if eye_width_right <= 0 or eye_height_right <= 0:
            return True, details
        
        offset_x_right = (right_iris_center[0] - right_eye['left'][0]) / eye_width_right
        offset_y_right = (right_iris_center[1] - right_eye['top'][1]) / eye_height_right
        
        # 取平均值
        avg_x = (offset_x_left + offset_x_right) / 2
        avg_y = (offset_y_left + offset_y_right) / 2
        
        details['gaze_offset_x'] = avg_x
        details['gaze_offset_y'] = avg_y
        
        # 3. 检查是否在安全边界内（边界放宽）
        bbox = tracker.gaze_bounding_box
        
        # 计算边界的最小/最大值，并放宽 20%
        margin = 0.2
        left_min = min(bbox['left_min'], bbox['left_max']) - margin
        left_max = max(bbox['left_min'], bbox['left_max']) + margin
        right_min = min(bbox['right_min'], bbox['right_max']) - margin
        right_max = max(bbox['right_min'], bbox['right_max']) + margin
        top_min = min(bbox['top_min'], bbox['top_max']) - margin
        top_max = max(bbox['top_min'], bbox['top_max']) + margin
        bottom_min = min(bbox['bottom_min'], bbox['bottom_max']) - margin
        bottom_max = max(bbox['bottom_min'], bbox['bottom_max']) + margin
        
        # 综合边界
        overall_left = min(left_min, right_min)
        overall_right = max(left_max, right_max)
        overall_top = min(top_min, bottom_min)
        overall_bottom = max(top_max, bottom_max)
        
        # 检查是否超出边界
        out_of_bounds = (avg_x < overall_left or avg_x > overall_right or \
                       avg_y < overall_top or avg_y > overall_bottom)
        
        if out_of_bounds:
            self.gaze_outlier_count += 1
        else:
            self.gaze_outlier_count = max(0, self.gaze_outlier_count - 2)  # 快速恢复
        
        details['gaze_outlier_count'] = self.gaze_outlier_count
        
        is_ok = self.gaze_outlier_count < self.gaze_outlier_frames
        
        return is_ok, details
    
    def _check_blank_stare(self, features: Dict) -> Tuple[bool, Dict]:
        """
        检测是否发呆（眼球位置长时间不变）
        放宽标准：只有非常稳定的盯着一个地方才算发呆
        阅读、思考时眼球会有微小移动，不应该算作发呆
        
        Returns:
            (is_ok, details)
        """
        details = {}
        
        # 获取当前虹膜中心位置
        left_iris_center = features['left_iris']['center']
        right_iris_center = features['right_iris']['center']
        
        # 计算平均位置
        avg_x = (left_iris_center[0] + right_iris_center[0]) / 2
        avg_y = (left_iris_center[1] + right_iris_center[1]) / 2
        
        # 添加到历史记录
        self.iris_position_history.append((avg_x, avg_y))
        
        # 需要更长的历史数据才判断（至少 2 秒）
        if len(self.iris_position_history) < 60:
            return True, details
        
        # 计算最近位置的标准差
        positions = np.array(self.iris_position_history)
        std_x = np.std(positions[:, 0])
        std_y = np.std(positions[:, 1])
        
        details['iris_std_x'] = std_x
        details['iris_std_y'] = std_y
        
        # 检查是否稳定（阈值大幅放宽）
        # 只有当眼球几乎完全不动时才算发呆
        # 阅读时眼球会有微扫视（microsaccades），不应该算发呆
        is_stable = std_x < self.gaze_stability_threshold * 50 and std_y < self.gaze_stability_threshold * 50
        
        if is_stable:
            if self.iris_stare_start_time is None:
                self.iris_stare_start_time = time.time()
            stare_duration = time.time() - self.iris_stare_start_time
            details['stare_duration'] = stare_duration
            
            # 需要持续 30 秒以上才算发呆
            is_ok = stare_duration < self.blank_stare_time
        else:
            # 一旦有移动，立即重置计时
            self.iris_stare_start_time = None
            details['stare_duration'] = 0
            is_ok = True
        
        return is_ok, details
    
    def reset(self):
        """
        重置状态检测器
        """
        self.gaze_outlier_count = 0
        self.iris_position_history.clear()
        self.head_pose_history.clear()
        self.iris_stare_start_time = None
        self.current_state = self.STATE_FOCUSED
        self.state_start_time = time.time()
    
    def get_state_text(self, state: str) -> str:
        """
        获取状态对应的文本描述
        
        Args:
            state: 状态字符串
            
        Returns:
            状态文本
        """
        state_texts = {
            self.STATE_FOCUSED: '🟢 专注中',
            self.STATE_POOR_POSTURE: '🔴 坐姿过低',
            self.STATE_GAZE_DISTRACTED: '🟡 视线走神',
            self.STATE_BLANK_STARING: '🟠 发呆摸鱼',
            self.STATE_NECK_PROTRUSION: '🔴 颈椎前探'
        }
        return state_texts.get(state, '未知状态')
