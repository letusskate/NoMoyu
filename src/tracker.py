import logging
logging.basicConfig(filename='app.log', level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
try:
    import cv2
    import mediapipe as mp
    import numpy as np
    from typing import Dict, Tuple, Optional, List
except Exception as e:
    logging.error(f"FocusTracker库导入失败：{str(e)}",exc_info=True)

class FocusTracker:
    """
    FocusTracker 类：负责 MediaPipe 初始化、特征提取和个性化校准
    """
    
    def __init__(self):
        """
        初始化 FocusTracker，加载 MediaPipe 模型
        """
        try:
            # 初始化 MediaPipe 绘图工具
            self.mp_drawing = mp.solutions.drawing_utils
            self.mp_drawing_styles = mp.solutions.drawing_styles
            
            # 初始化 FaceMesh（必须 refine_landmarks=True 才能获取虹膜特征）
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
        except Exception as e:
            logging.error(f"FocusTracker 初始化1失败：{str(e)}",exc_info=True)
        try:    
            # 初始化 Pose 模型用于获取肩部坐标
            self.mp_pose = mp.solutions.pose
            self.pose = self.mp_pose.Pose(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
        except Exception as e:
            logging.error(f"FocusTracker 初始化2失败：{str(e)}",exc_info=True)
        try:    
            # 校准参数存储
            self.baseline_head_y = None          # 基准鼻尖 Y 坐标
            self.baseline_shoulder_slope = None  # 基准肩部倾斜度
            self.gaze_bounding_box = {            # 视线安全边界
                'left_min': None,
                'left_max': None,
                'right_min': None,
                'right_max': None,
                'top_min': None,
                'top_max': None,
                'bottom_min': None,
                'bottom_max': None
            }
            
            # MediaPipe 关键点索引（Face Mesh）
            # 鼻尖
            self.NOSE_TIP = 1
            # 左眼虹膜
            self.LEFT_IRIS_CENTER = 468
            self.LEFT_IRIS_TOP = 470
            self.LEFT_IRIS_BOTTOM = 472
            self.LEFT_IRIS_LEFT = 471
            self.LEFT_IRIS_RIGHT = 469
            # 右眼虹膜
            self.RIGHT_IRIS_CENTER = 473
            self.RIGHT_IRIS_TOP = 475
            self.RIGHT_IRIS_BOTTOM = 477
            self.RIGHT_IRIS_LEFT = 474
            self.RIGHT_IRIS_RIGHT = 476
            # 左眼眶
            self.LEFT_EYE_TOP = 386
            self.LEFT_EYE_BOTTOM = 374
            self.LEFT_EYE_LEFT = 362
            self.LEFT_EYE_RIGHT = 263
            # 右眼眶
            self.RIGHT_EYE_TOP = 159
            self.RIGHT_EYE_BOTTOM = 145
            self.RIGHT_EYE_LEFT = 33
            self.RIGHT_EYE_RIGHT = 133
            
            # MediaPipe Pose 关键点索引
            self.LEFT_SHOULDER = 11
            self.RIGHT_SHOULDER = 12
        except Exception as e:
            logging.error(f"FocusTracker 初始化3失败：{str(e)}",exc_info=True)
    
    def process_frame(self, frame: np.ndarray) -> Optional[Dict]:
        """
        处理单帧图像，提取特征
        
        Args:
            frame: BGR 格式的输入图像
            
        Returns:
            包含提取特征的字典，若未检测到则返回 None
            {
                'nose_tip': (x, y, z),  # 鼻尖坐标
                'shoulders': {
                    'left': (x, y, z),
                    'right': (x, y, z)
                },
                'left_iris': {
                    'center': (x, y),
                    'top': (x, y),
                    'bottom': (x, y),
                    'left': (x, y),
                    'right': (x, y)
                },
                'right_iris': {
                    'center': (x, y),
                    'top': (x, y),
                    'bottom': (x, y),
                    'left': (x, y),
                    'right': (x, y)
                },
                'left_eye': {
                    'top': (x, y),
                    'bottom': (x, y),
                    'left': (x, y),
                    'right': (x, y)
                },
                'right_eye': {
                    'top': (x, y),
                    'bottom': (x, y),
                    'left': (x, y),
                    'right': (x, y)
                },
                'frame_height': int,
                'frame_width': int
            }
        """
        if frame is None:
            return None
        
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = frame.shape[:2]
        
        # 处理 Face Mesh
        face_results = self.face_mesh.process(frame_rgb)
        
        # 处理 Pose
        pose_results = self.pose.process(frame_rgb)
        
        if not face_results.multi_face_landmarks or not pose_results.pose_landmarks:
            return None
        
        face_landmarks = face_results.multi_face_landmarks[0]
        pose_landmarks = pose_results.pose_landmarks
        
        # 提取特征
        features = {
            'nose_tip': self._get_landmark_3d(face_landmarks, self.NOSE_TIP, w, h),
            'shoulders': {
                'left': self._get_landmark_3d(pose_landmarks, self.LEFT_SHOULDER, w, h),
                'right': self._get_landmark_3d(pose_landmarks, self.RIGHT_SHOULDER, w, h)
            },
            'left_iris': {
                'center': self._get_landmark_2d(face_landmarks, self.LEFT_IRIS_CENTER, w, h),
                'top': self._get_landmark_2d(face_landmarks, self.LEFT_IRIS_TOP, w, h),
                'bottom': self._get_landmark_2d(face_landmarks, self.LEFT_IRIS_BOTTOM, w, h),
                'left': self._get_landmark_2d(face_landmarks, self.LEFT_IRIS_LEFT, w, h),
                'right': self._get_landmark_2d(face_landmarks, self.LEFT_IRIS_RIGHT, w, h)
            },
            'right_iris': {
                'center': self._get_landmark_2d(face_landmarks, self.RIGHT_IRIS_CENTER, w, h),
                'top': self._get_landmark_2d(face_landmarks, self.RIGHT_IRIS_TOP, w, h),
                'bottom': self._get_landmark_2d(face_landmarks, self.RIGHT_IRIS_BOTTOM, w, h),
                'left': self._get_landmark_2d(face_landmarks, self.RIGHT_IRIS_LEFT, w, h),
                'right': self._get_landmark_2d(face_landmarks, self.RIGHT_IRIS_RIGHT, w, h)
            },
            'left_eye': {
                'top': self._get_landmark_2d(face_landmarks, self.LEFT_EYE_TOP, w, h),
                'bottom': self._get_landmark_2d(face_landmarks, self.LEFT_EYE_BOTTOM, w, h),
                'left': self._get_landmark_2d(face_landmarks, self.LEFT_EYE_LEFT, w, h),
                'right': self._get_landmark_2d(face_landmarks, self.LEFT_EYE_RIGHT, w, h)
            },
            'right_eye': {
                'top': self._get_landmark_2d(face_landmarks, self.RIGHT_EYE_TOP, w, h),
                'bottom': self._get_landmark_2d(face_landmarks, self.RIGHT_EYE_BOTTOM, w, h),
                'left': self._get_landmark_2d(face_landmarks, self.RIGHT_EYE_LEFT, w, h),
                'right': self._get_landmark_2d(face_landmarks, self.RIGHT_EYE_RIGHT, w, h)
            },
            'frame_height': h,
            'frame_width': w
        }
        
        return features
    
    def _get_landmark_2d(self, landmarks, idx: int, width: int, height: int) -> Tuple[float, float]:
        """
        获取 2D 坐标（像素）
        
        Args:
            landmarks: MediaPipe landmarks 对象
            idx: 关键点索引
            width: 图像宽度
            height: 图像高度
            
        Returns:
            (x, y) 像素坐标
        """
        lm = landmarks.landmark[idx]
        return (lm.x * width, lm.y * height)
    
    def _get_landmark_3d(self, landmarks, idx: int, width: int, height: int) -> Tuple[float, float, float]:
        """
        获取 3D 坐标
        
        Args:
            landmarks: MediaPipe landmarks 对象
            idx: 关键点索引
            width: 图像宽度
            height: 图像高度
            
        Returns:
            (x, y, z) 坐标
        """
        lm = landmarks.landmark[idx]
        return (lm.x * width, lm.y * height, lm.z)
    
    def calibrate_posture(self, frames_data: List[Dict]):
        """
        校准坐姿基准
        
        Args:
            frames_data: 多帧特征数据列表
        """
        if not frames_data:
            return
        
        nose_ys = []
        shoulder_slopes = []
        
        for data in frames_data:
            # 提取鼻尖 Y 坐标
            nose_y = data['nose_tip'][1]
            nose_ys.append(nose_y)
            
            # 计算肩部倾斜度
            left_shoulder = data['shoulders']['left']
            right_shoulder = data['shoulders']['right']
            slope = abs(left_shoulder[1] - right_shoulder[1])
            shoulder_slopes.append(slope)
        
        # 存储基准值
        self.baseline_head_y = np.mean(nose_ys)
        self.baseline_shoulder_slope = np.mean(shoulder_slopes)
        
        print(f"[Calibration] 坐姿校准完成：")
        print(f"  基准鼻尖 Y: {self.baseline_head_y:.2f}")
        print(f"  基准肩部倾斜度: {self.baseline_shoulder_slope:.2f}")
    
    def calibrate_gaze(self, gaze_data: List[Dict], position: str):
        """
        校准视线边界
        
        Args:
            gaze_data: 多帧虹膜数据列表
            position: 校准位置 ('top_left', 'top_right', 'bottom_left', 'bottom_right', 'center')
        """
        if not gaze_data:
            return
        
        left_iris_offsets = []
        right_iris_offsets = []
        
        for data in gaze_data:
            # 计算左眼虹膜在眼眶中的相对位置
            left_eye = data['left_eye']
            left_iris_center = data['left_iris']['center']
            
            eye_width_left = left_eye['right'][0] - left_eye['left'][0]
            eye_height_left = left_eye['bottom'][1] - left_eye['top'][1]
            
            if eye_width_left > 0 and eye_height_left > 0:
                offset_x_left = (left_iris_center[0] - left_eye['left'][0]) / eye_width_left
                offset_y_left = (left_iris_center[1] - left_eye['top'][1]) / eye_height_left
                left_iris_offsets.append((offset_x_left, offset_y_left))
            
            # 计算右眼虹膜在眼眶中的相对位置
            right_eye = data['right_eye']
            right_iris_center = data['right_iris']['center']
            
            eye_width_right = right_eye['right'][0] - right_eye['left'][0]
            eye_height_right = right_eye['bottom'][1] - right_eye['top'][1]
            
            if eye_width_right > 0 and eye_height_right > 0:
                offset_x_right = (right_iris_center[0] - right_eye['left'][0]) / eye_width_right
                offset_y_right = (right_iris_center[1] - right_eye['top'][1]) / eye_height_right
                right_iris_offsets.append((offset_x_right, offset_y_right))
        
        # 计算平均偏移
        if left_iris_offsets:
            avg_left_x = np.mean([o[0] for o in left_iris_offsets])
            avg_left_y = np.mean([o[1] for o in left_iris_offsets])
        else:
            avg_left_x, avg_left_y = 0.5, 0.5
        
        if right_iris_offsets:
            avg_right_x = np.mean([o[0] for o in right_iris_offsets])
            avg_right_y = np.mean([o[1] for o in right_iris_offsets])
        else:
            avg_right_x, avg_right_y = 0.5, 0.5
        
        # 更新边界框
        self._update_gaze_bounding_box(avg_left_x, avg_left_y, avg_right_x, avg_right_y, position)
        
        print(f"[Calibration] 视线校准完成 - 位置: {position}")
        print(f"  左眼偏移: ({avg_left_x:.3f}, {avg_left_y:.3f})")
        print(f"  右眼偏移: ({avg_right_x:.3f}, {avg_right_y:.3f})")
    
    def _update_gaze_bounding_box(self, left_x: float, left_y: float, 
                                  right_x: float, right_y: float, position: str):
        """
        更新视线边界框
        
        Args:
            left_x: 左眼 X 偏移
            left_y: 左眼 Y 偏移
            right_x: 右眼 X 偏移
            right_y: 右眼 Y 偏移
            position: 校准位置
        """
        # 取两只眼睛的平均值
        avg_x = (left_x + right_x) / 2
        avg_y = (left_y + right_y) / 2
        
        # 根据位置更新边界
        if position == 'top_left':
            self.gaze_bounding_box['left_min'] = avg_x
            self.gaze_bounding_box['top_min'] = avg_y
        elif position == 'top_right':
            self.gaze_bounding_box['right_max'] = avg_x
            self.gaze_bounding_box['top_max'] = avg_y
        elif position == 'bottom_left':
            self.gaze_bounding_box['left_max'] = avg_x
            self.gaze_bounding_box['bottom_min'] = avg_y
        elif position == 'bottom_right':
            self.gaze_bounding_box['right_min'] = avg_x
            self.gaze_bounding_box['bottom_max'] = avg_y
        elif position == 'center':
            # 中心点用于初始化边界
            if self.gaze_bounding_box['left_min'] is None:
                self.gaze_bounding_box['left_min'] = avg_x - 0.1
                self.gaze_bounding_box['left_max'] = avg_x + 0.1
                self.gaze_bounding_box['right_min'] = avg_x - 0.1
                self.gaze_bounding_box['right_max'] = avg_x + 0.1
                self.gaze_bounding_box['top_min'] = avg_y - 0.1
                self.gaze_bounding_box['top_max'] = avg_y + 0.1
                self.gaze_bounding_box['bottom_min'] = avg_y - 0.1
                self.gaze_bounding_box['bottom_max'] = avg_y + 0.1
    
    def get_calibration_status(self) -> Dict:
        """
        获取当前校准状态
        
        Returns:
            校准状态字典
        """
        return {
            'posture_calibrated': self.baseline_head_y is not None,
            'gaze_calibrated': all(v is not None for v in self.gaze_bounding_box.values())
        }
    
    def close(self):
        """
        释放资源
        """
        self.face_mesh.close()
        self.pose.close()
