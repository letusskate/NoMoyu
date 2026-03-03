import sys
import cv2
import time
import os
import numpy as np
from PyQt5.QtWidgets import (QApplication, QMainWindow, QLabel, QPushButton, 
                             QVBoxLayout, QWidget, QHBoxLayout, QMessageBox, QShortcut, QSizePolicy, 
                             QGraphicsOpacityEffect, QMenu, QAction, QMenuBar, QDialog, QCheckBox, 
                             QFormLayout, QDialogButtonBox, QSpinBox, QDoubleSpinBox, QComboBox)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QPropertyAnimation, QEasingCurve, QPoint
from PyQt5.QtGui import QImage, QPixmap, QFont, QKeySequence, QResizeEvent, QColor, QPainter, QPen, QBrush

# # 应用 MediaPipe 资源加载补丁（必须在导入 mediapipe 之前）
# from mediapipe_patch import apply_patch
# apply_patch()

from src.tracker import FocusTracker
from src.logic import StateDetector


class CameraThread(QThread):
    """
    摄像头线程：负责获取视频流
    """
    frame_ready = pyqtSignal(object)
    error_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.running = False
        self.cap = None
    
    def run(self):
        """启动摄像头"""
        self.running = True
        try:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                self.error_signal.emit("无法打开摄像头！")
                return
            
            # 降低摄像头分辨率以提高性能
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            while self.running:
                ret, frame = self.cap.read()
                if ret:
                    self.frame_ready.emit(frame)
                else:
                    break
        except Exception as e:
            self.error_signal.emit(f"摄像头错误：{str(e)}")
        finally:
            self.cleanup()
    
    def cleanup(self):
        """清理资源"""
        if self.cap is not None and self.cap.isOpened():
            self.cap.release()
            self.cap = None
    
    def stop(self):
        """停止摄像头"""
        self.running = False
        self.wait(1000)


class SettingsDialog(QDialog):
    """
    设置对话框
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setModal(True)
        self.setMinimumWidth(450)
        
        # 获取父窗口的设置值
        self.parent_window = parent
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # 基本设置
        basic_group = QLabel("基本设置")
        basic_group.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        layout.addWidget(basic_group)
        
        # 翻转相机
        self.flip_check = QCheckBox("左右翻转相机")
        self.flip_check.setChecked(self.parent_window.flip_camera if self.parent_window else False)
        layout.addWidget(self.flip_check)
        
        # 提示音
        self.sound_check = QCheckBox("启用提示音")
        self.sound_check.setChecked(self.parent_window.enable_sound if self.parent_window else False)
        layout.addWidget(self.sound_check)
        
        # 标注显示
        self.annotation_check = QCheckBox("显示关键点标注")
        self.annotation_check.setChecked(self.parent_window.show_annotations if self.parent_window else True)
        layout.addWidget(self.annotation_check)
        
        # 标注显示时长
        duration_layout = QHBoxLayout()
        duration_layout.addWidget(QLabel("标注显示时长 (秒):"))
        self.annotation_duration_spin = QSpinBox()
        self.annotation_duration_spin.setRange(1, 10)
        self.annotation_duration_spin.setValue(int((self.parent_window.annotation_display_duration / 1000) if self.parent_window else 1))
        duration_layout.addWidget(self.annotation_duration_spin)
        layout.addLayout(duration_layout)
        
        # 标注间隔
        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("标注间隔 (秒):"))
        self.annotation_interval_spin = QSpinBox()
        self.annotation_interval_spin.setRange(1, 60)
        self.annotation_interval_spin.setValue(int((self.parent_window.annotation_interval / 1000) if self.parent_window else 3))
        interval_layout.addWidget(self.annotation_interval_spin)
        layout.addLayout(interval_layout)
        
        layout.addSpacing(10)
        
        # 检测参数
        detect_group = QLabel("检测参数")
        detect_group.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        layout.addWidget(detect_group)
        
        # 检测间隔
        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("检测间隔 (帧数):"))
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 10)
        self.interval_spin.setValue(self.parent_window.detection_interval if self.parent_window else 3)
        interval_layout.addWidget(self.interval_spin)
        layout.addLayout(interval_layout)
        
        # 坐姿阈值
        posture_layout = QHBoxLayout()
        posture_layout.addWidget(QLabel("坐姿阈值 (0.1-0.5):"))
        self.posture_spin = QDoubleSpinBox()
        self.posture_spin.setRange(0.1, 0.5)
        self.posture_spin.setSingleStep(0.05)
        self.posture_spin.setValue(self.parent_window.posture_threshold if self.parent_window else 0.20)
        posture_layout.addWidget(self.posture_spin)
        layout.addLayout(posture_layout)
        
        # 视线阈值
        gaze_layout = QHBoxLayout()
        gaze_layout.addWidget(QLabel("视线阈值 (10-50):"))
        self.gaze_spin = QSpinBox()
        self.gaze_spin.setRange(10, 50)
        self.gaze_spin.setValue(self.parent_window.gaze_threshold if self.parent_window else 20)
        gaze_layout.addWidget(self.gaze_spin)
        layout.addLayout(gaze_layout)
        
        layout.addSpacing(10)
        
        # 禁止弹窗
        suppress_layout = QHBoxLayout()
        suppress_layout.addWidget(QLabel("禁止弹窗:"))
        self.suppress_combo = QComboBox()
        self.suppress_combo.addItem("不禁止", 0)
        self.suppress_combo.addItem("10 分钟", 600)
        self.suppress_combo.addItem("30 分钟", 1800)
        self.suppress_combo.addItem("1 小时", 3600)
        self.suppress_combo.addItem("永久禁止", -1)
        suppress_layout.addWidget(self.suppress_combo)
        layout.addLayout(suppress_layout)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def get_settings(self):
        return {
            'flip_camera': self.flip_check.isChecked(),
            'enable_sound': self.sound_check.isChecked(),
            'show_annotations': self.annotation_check.isChecked(),
            'annotation_duration': self.annotation_duration_spin.value() * 1000,  # 转换为毫秒
            'annotation_interval': self.annotation_interval_spin.value() * 1000,  # 转换为毫秒
            'detection_interval': self.interval_spin.value(),
            'posture_threshold': self.posture_spin.value(),
            'gaze_threshold': self.gaze_spin.value(),
            'suppress_duration': self.suppress_combo.currentData()
        }


class FocusGuardWindow(QMainWindow):
    """
    NoMoyu 主窗口
    """
    
    def __init__(self):
        super().__init__()
        # 延迟加载模型，先显示摄像头
        self.tracker = None
        self.detector = None
        
        # 当前帧缓存
        self.current_frame = None
        self.latest_features = None
        
        # 性能优化：每隔 N 帧处理一次
        self.frame_count = 0
        self.process_every_n_frames = 3
        
        # 校准状态
        self.calibration_step = 0
        self.calibration_frames = []
        self.calibration_positions = [
            ('坐姿校准', 'center'),
            ('注视左上角', 'top_left'),
            ('注视右上角', 'top_right'),
            ('注视左下角', 'bottom_left'),
            ('注视右下角', 'bottom_right')
        ]
        
        # 警报状态
        self.alert_active = False
        self.alert_shown = False
        self.abnormal_state_start_time = 0
        self.current_abnormal_state = None
        self.alert_suppress_until = 0
        self.alert_suppress_permanent = False
        
        # 功能标志
        self.flip_camera = True  # 默认开启翻转（照镜子模式）
        self.enable_sound = False
        self.show_annotations = True  # 启用标注
        
        # 标注显示控制（3 秒一次，每次 1 秒）
        self.annotation_display_duration = 1000  # 标注显示持续时间（毫秒）
        self.annotation_interval = 3000  # 标注间隔（毫秒），3 秒一次
        self.last_annotation_time = 0
        self.annotation_visible = False  # 标注是否可见
        self.last_annotation_data = None  # 保存最后一次标注的关键点数据
        
        # 离开座位检测
        self.person_absent_frames = 0
        self.person_absent_threshold = 30
        self.is_absent = False
        
        # 检测参数
        self.detection_interval = 6  # 检测间隔（帧数）
        self.posture_threshold = 0.20  # 坐姿阈值
        self.gaze_threshold = 20  # 视线阈值
        
        # 应用内通知（右上角，可堆积）
        self.notification_widgets = []
        self.notification_y_position = 80
        self.notification_spacing = 55
        
        # 初始化 UI
        self.init_ui()
        
        # 创建菜单栏
        self.create_menu_bar()
        
        # 添加 Enter 键快捷键用于校准确认
        self.enter_shortcut = QShortcut(QKeySequence(Qt.Key_Return), self)
        self.enter_shortcut.activated.connect(self.on_calibrate_button_click)
        
        # 先启动摄像头（立即显示视频）
        self.camera_thread = CameraThread()
        self.camera_thread.frame_ready.connect(self.on_frame_ready)
        self.camera_thread.error_signal.connect(self.on_camera_error)
        self.camera_thread.start()
        
        # 后台加载模型（不阻塞界面）
        self.loading_label = QLabel("正在加载模型，请稍候...", self.video_label)
        self.loading_label.setAlignment(Qt.AlignCenter)
        self.loading_label.setStyleSheet("font-size: 16px; color: #666; background-color: rgba(255,255,255,200); padding: 20px;")
        self.loading_label.show()
        
        # 使用 QTimer 延迟加载模型，避免阻塞启动
        QTimer.singleShot(100, self.load_models_background)
    
    def load_models_background(self):
        """后台加载模型（不阻塞界面）"""
        # try:
        #     # 初始化 tracker（加载 MediaPipe 模型）
        #     self.tracker = FocusTracker()
        #     self.detector = StateDetector()
            
        #     # 隐藏加载提示
        #     self.loading_label.hide()
            
        #     # 更新状态
        #     self.calibration_label.setText("模型加载完成，请等待相机加载完成后，点击开始校准")
        # except Exception as e:
        #     self.loading_label.setText(f"模型加载失败：{str(e)}")
        #     QMessageBox.critical(self, "错误", f"模型加载失败：{str(e)}")

        ### wybtest
        try:
            # 初始化 tracker（加载 MediaPipe 模型）
            self.tracker = FocusTracker()
        except Exception as e:
            self.loading_label.setText(f"模型1加载失败：{str(e)}")
            QMessageBox.critical(self, "错误", f"模型1加载失败：{str(e)}")

        try:
            self.detector = StateDetector()
        except Exception as e:
            self.loading_label.setText(f"模型2加载失败：{str(e)}")
            QMessageBox.critical(self, "错误", f"模型2加载失败：{str(e)}")

        # 隐藏加载提示
        self.loading_label.hide()
        
        # 更新状态
        self.calibration_label.setText("模型加载完成，请等待相机加载完成后，点击开始校准")
        ### end wybtest
    
    def init_ui(self):
        """初始化用户界面（简洁版本）"""
        self.setWindowTitle("NoMoyu - 专注与坐姿守护")
        self.setGeometry(100, 100, 800, 650)
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # 视频显示标签
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignCenter)
        # self.video_label.setMinimumSize(640, 480)
        self.video_label.setMinimumSize(200, 150)
        self.video_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main_layout.addWidget(self.video_label)
        
        # 状态和校准信息（同一行）
        info_layout = QHBoxLayout()
        self.status_label = QLabel("⏳ 加载相机...")
        self.status_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("padding: 10px; color: #333; background-color: #f0f0f0; border-radius: 5px; margin: 5px;")
        info_layout.addWidget(self.status_label)
        
        self.calibration_label = QLabel("")
        self.calibration_label.setFont(QFont("Microsoft YaHei", 11))
        self.calibration_label.setAlignment(Qt.AlignCenter)
        self.calibration_label.setStyleSheet("color: #666; padding: 10px;")
        info_layout.addWidget(self.calibration_label)
        
        main_layout.addLayout(info_layout)
        
        # 开始校准按钮（初始显示）
        self.start_calibrate_btn = QPushButton("开始校准")
        self.start_calibrate_btn.setMinimumHeight(50)
        self.start_calibrate_btn.setStyleSheet("font-size: 16px; font-weight: bold; background-color: #2196F3; color: white;")
        self.start_calibrate_btn.clicked.connect(self.on_calibrate_button_click)
        main_layout.addWidget(self.start_calibrate_btn)
        
        # 校准确认按钮（校准时显示）
        self.calibration_confirm_btn = QPushButton("确认当前姿势 (Enter)")
        self.calibration_confirm_btn.setVisible(False)
        self.calibration_confirm_btn.setMinimumHeight(50)
        self.calibration_confirm_btn.setStyleSheet("font-size: 16px; font-weight: bold; background-color: #4CAF50; color: white;")
        self.calibration_confirm_btn.clicked.connect(self.confirm_calibration_step)
        main_layout.addWidget(self.calibration_confirm_btn)
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 设置菜单
        settings_menu = menubar.addMenu("设置 (&S)")
        
        # 开始校准
        calibrate_action = QAction("开始校准 (&C)", self)
        calibrate_action.setShortcut("Ctrl+C")
        calibrate_action.triggered.connect(self.on_calibrate_button_click)
        settings_menu.addAction(calibrate_action)
        
        # 重置
        reset_action = QAction("重置 (&R)", self)
        reset_action.setShortcut("Ctrl+R")
        reset_action.triggered.connect(self.reset_all)
        settings_menu.addAction(reset_action)
        
        settings_menu.addSeparator()
        
        # 翻转相机
        self.flip_action = QAction("左右翻转相机", self, checkable=True)
        self.flip_action.setChecked(True)  # 默认开启
        self.flip_action.triggered.connect(self.toggle_flip_camera)
        settings_menu.addAction(self.flip_action)
        
        # 提示音
        self.sound_action = QAction("启用提示音", self, checkable=True)
        self.sound_action.setChecked(False)
        self.sound_action.triggered.connect(self.toggle_sound)
        settings_menu.addAction(self.sound_action)
        
        # 显示标注
        self.annotation_action = QAction("显示关键点标注", self, checkable=True)
        self.annotation_action.setChecked(True)
        self.annotation_action.triggered.connect(self.toggle_annotations)
        settings_menu.addAction(self.annotation_action)
        
        settings_menu.addSeparator()
        
        # 设置对话框
        settings_action = QAction("更多设置...", self)
        settings_action.triggered.connect(self.show_settings_dialog)
        settings_menu.addAction(settings_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助 (&H)")
        about_action = QAction("关于", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
    
    def show_settings_dialog(self):
        """显示设置对话框"""
        dialog = SettingsDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            settings = dialog.get_settings()
            
            # 基本设置
            self.flip_camera = settings['flip_camera']
            self.enable_sound = settings['enable_sound']
            self.show_annotations = settings['show_annotations']
            
            # 标注设置
            self.annotation_display_duration = settings['annotation_duration']
            self.annotation_interval = settings['annotation_interval']
            
            # 检测参数
            self.detection_interval = settings['detection_interval']
            self.posture_threshold = settings['posture_threshold']
            self.gaze_threshold = settings['gaze_threshold']
            
            # 更新检测器阈值
            self.detector.posture_threshold = self.posture_threshold
            self.detector.gaze_outlier_frames = self.gaze_threshold
            
            # 禁止弹窗
            if settings['suppress_duration'] > 0:
                self.suppress_alerts(settings['suppress_duration'])
            elif settings['suppress_duration'] == -1:
                self.alert_suppress_permanent = True
                self.alert_suppress_until = float('inf')
                QMessageBox.information(self, "提示", "已永久禁止弹窗\n状态仍会在界面上显示")
            else:
                self.alert_suppress_permanent = False
            
            # 更新菜单状态
            self.flip_action.setChecked(self.flip_camera)
            self.sound_action.setChecked(self.enable_sound)
            self.annotation_action.setChecked(self.show_annotations)
    
    def show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, "关于 NoMoyu",
            "NoMoyu - 专注与坐姿守护\n\n"
            "版本：1.0\n"
            "功能：实时监测坐姿、视线、专注度\n"
            "\n"
            "使用方法：\n"
            "1. 点击 设置 → 开始校准\n"
            "2. 按照提示完成校准\n"
            "3. 开始自动监测\n"
            "\n"
            "快捷键：\n"
            "Ctrl+C: 开始校准\n"
            "Ctrl+R: 重置")
    
    def on_frame_ready(self, frame):
        """
        处理新的视频帧（标注叠加在视频上，视频持续播放）
        """
        if frame is None:
            return
        
        # 第一帧显示后更新状态文字
        if self.frame_count == 0:
            self.status_label.setText("🟢 等待校准")
            self.calibration_label.setText("请点击 开始校准 执行初始化")
            
        self.current_frame = frame
        self.frame_count += 1
        
        # 处理翻转
        if self.flip_camera:
            frame = cv2.flip(frame, 1)
        
        current_time = time.time() * 1000  # 毫秒
        
        # 每 3 帧检测一次（持续检测）
        if self.frame_count % self.detection_interval == 0:
            if self.tracker is not None:
                features = self.tracker.process_frame(frame)
                
                # 检测是否有人（无论是否有特征都要检测）
                if features is not None:
                    self.person_absent_frames = 0
                    self.is_absent = False
                    
                    # 每 3 秒生成一次标注（如果启用了标注）
                    if self.show_annotations:
                        time_since = current_time - self.last_annotation_time
                        if time_since >= self.annotation_interval:
                            # 保存标注数据（不冻结帧）
                            self.last_annotation_data = features
                            self.last_annotation_time = current_time
                            self.annotation_visible = True
                            self.annotation_show_until = current_time + self.annotation_display_duration
                else:
                    # 没有检测到特征，可能是离开座位
                    self.person_absent_frames += 1
                    if self.person_absent_frames >= self.person_absent_threshold:
                        self.is_absent = True
                
                # 校准模式（只有有特征时才收集）
                if 1 <= self.calibration_step <= 5:
                    if features is not None:
                        self.calibration_frames.append(features)
                
                # 检测模式
                elif self.calibration_step == 6:
                    # 离开座位时直接设置状态
                    if self.is_absent:
                        state = 'absent'
                        details = {'current_state': state, 'needs_alert': True}
                        self.update_detection_ui(state, details)
                    else:
                        # 有特征时正常检测
                        if features is not None:
                            self.latest_features = features
                        if self.latest_features is not None:
                            state, details = self.detector.detect(self.latest_features, self.tracker)
                            self.update_detection_ui(state, details)
                            self.latest_features = None
        
        # 检查是否应该显示标注
        should_show = (self.annotation_visible and 
                      current_time < self.annotation_show_until) if hasattr(self, 'annotation_show_until') else False
        
        # 标注时间到，关闭标注
        if self.annotation_visible and current_time >= getattr(self, 'annotation_show_until', 0):
            self.annotation_visible = False
            self.last_annotation_data = None
        
        # 显示视频（标注时叠加在视频上）
        if should_show and self.last_annotation_data is not None:
            # 在当前视频帧上绘制标注
            display_frame = self.draw_annotations(frame.copy(), self.last_annotation_data)
            self.display_frame(display_frame)
        else:
            # 显示正常视频（无标注）
            self.display_frame(frame)
    
    def draw_annotations(self, frame, features):
        """
        在视频上绘制关键点标注
        """
        h, w = frame.shape[:2]
        
        # 绘制鼻尖
        if 'nose_tip' in features:
            nose = features['nose_tip']
            cv2.circle(frame, (int(nose[0]), int(nose[1])), 8, (0, 255, 0), -1)
            cv2.putText(frame, "Nose", (int(nose[0])+10, int(nose[1])), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # 绘制肩膀
        if 'shoulders' in features:
            left_shoulder = features['shoulders']['left']
            right_shoulder = features['shoulders']['right']
            
            cv2.circle(frame, (int(left_shoulder[0]), int(left_shoulder[1])), 8, (255, 0, 0), -1)
            cv2.circle(frame, (int(right_shoulder[0]), int(right_shoulder[1])), 8, (255, 0, 0), -1)
            cv2.line(frame, 
                    (int(left_shoulder[0]), int(left_shoulder[1])),
                    (int(right_shoulder[0]), int(right_shoulder[1])),
                    (255, 0, 0), 2)
            cv2.putText(frame, "Shoulders", (int(left_shoulder[0]), int(left_shoulder[1])-10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)
        
        # 绘制眼睛和虹膜
        for eye_name in ['left_eye', 'right_eye']:
            if eye_name in features:
                eye = features[eye_name]
                iris_name = 'left_iris' if eye_name == 'left_eye' else 'right_iris'
                
                # 绘制眼眶
                for key, point in eye.items():
                    if point:
                        cv2.circle(frame, (int(point[0]), int(point[1])), 3, (0, 255, 255), -1)
                
                # 绘制虹膜
                if iris_name in features:
                    iris = features[iris_name]
                    if 'center' in iris and iris['center']:
                        cv2.circle(frame, (int(iris['center'][0]), int(iris['center'][1])), 5, (255, 0, 255), -1)
        
        return frame
    
    def on_camera_error(self, error_msg):
        """处理摄像头错误"""
        QMessageBox.critical(self, "摄像头错误", error_msg)
    
    def on_calibrate_button_click(self):
        """处理校准按钮点击"""
        if self.calibration_step == 0:
            # 开始校准
            self.calibration_step = 1
            self.calibration_frames = []
            self.start_calibrate_btn.setVisible(False)  # 隐藏开始按钮
            self.calibration_confirm_btn.setVisible(True)  # 显示确认按钮
            self.update_calibration_ui()
        elif 1 <= self.calibration_step <= 5:
            # 校准确认
            self.confirm_calibration_step()
    
    def confirm_calibration_step(self):
        """确认当前校准步骤"""
        if not self.calibration_frames:
            QMessageBox.warning(self, "提示", "未检测到有效画面，请重试！")
            return
        
        if self.calibration_step == 1:
            self.tracker.calibrate_posture(self.calibration_frames)
        else:
            _, position = self.calibration_positions[self.calibration_step - 1]
            self.tracker.calibrate_gaze(self.calibration_frames, position)
        
        self.calibration_frames = []
        self.calibration_step += 1
        
        if self.calibration_step > 5:
            # 校准完成
            self.calibration_step = 6
            self.calibration_confirm_btn.setVisible(False)  # 隐藏确认按钮
            self.status_label.setText("🟢 专注中")
            self.calibration_label.setText("✅ 校准完成！开始监测")
            # 显示右上角通知（而不是弹窗）
            self.show_notification("✅ 校准完成！开始监测", duration=5000, color="#4CAF50")
        else:
            self.update_calibration_ui()
    
    def update_calibration_ui(self):
        """更新校准期间的 UI"""
        label, _ = self.calibration_positions[self.calibration_step - 1]
        self.calibration_label.setText(f"步骤 {self.calibration_step}/5: 请{label}，然后按 Enter 确认")
    
    def update_detection_ui(self, state, details):
        """更新检测期间的 UI"""
        if state == 'absent':
            state_text = '🔴 离开座位'
        else:
            state_text = self.detector.get_state_text(state)
        self.status_label.setText(state_text)
        
        current_time = time.time()
        
        if current_time < self.alert_suppress_until:
            return
        
        is_abnormal = state != 'focused' and state != 'absent'
        
        if is_abnormal or state == 'absent':
            if self.current_abnormal_state != state:
                self.current_abnormal_state = state
                self.abnormal_state_start_time = current_time
                self.alert_shown = False
            
            duration = current_time - self.abnormal_state_start_time
            if duration >= 3.0:
                if not self.alert_shown or (current_time - self.abnormal_state_start_time) % 3.0 < 0.1:
                    self.show_alert(state)
                    self.alert_shown = True
        else:
            self.alert_shown = False
            self.current_abnormal_state = None
    
    def resizeEvent(self, event: QResizeEvent):
        """窗口大小改变事件"""
        super().resizeEvent(event)
        if self.current_frame is not None:
            self.display_frame(self.current_frame)
        # 重新排列通知
        self.reposition_notifications()
    
    def display_frame(self, frame):
        """将 OpenCV 帧转换为 QImage 并显示"""
        if frame is None:
            return
        
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        
        pixmap = QPixmap.fromImage(qt_image)
        scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.video_label.setPixmap(scaled_pixmap)
    
    def show_alert(self, state):
        """显示可堆积的应用内通知（右上角，10 秒自动关闭）"""
        # 使用新的 show_notification 方法
        self.show_notification(state, duration=10000)
        self.alert_shown = True
    
    def show_notification(self, message, duration=10000, color=None):
        """显示通知（支持自定义颜色和时长）"""
        alert_messages = {
            'poor_posture': '⚠️ 请坐直！',
            'gaze_distracted': '⚠️ 请看向屏幕！',
            'blank_staring': '⟠ 请专注工作！',
            'neck_protrusion': '⚠️ 请收回下巴，不要探头！',
            'absent': '⚠️ 您已离开座位！'
        }
        
        msg = alert_messages.get(message, message)
        
        # 播放提示音（如果是警报）
        if message in alert_messages and self.enable_sound:
            self.play_alert_sound()
        
        self.create_stacked_notification(msg, duration, color)
    
    def create_stacked_notification(self, message, duration=10000, custom_color=None):
        """创建可堆积的通知窗口（可点击关闭）"""
        notification = QWidget(self)
        notification.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        notification.setAttribute(Qt.WA_TranslucentBackground)
        # 允许鼠标交互
        notification.setAttribute(Qt.WA_TransparentForMouseEvents, False)
        
        # 创建布局
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        notification.setLayout(layout)
        
        # 创建容器 widget 用于点击事件
        container = QWidget()
        container.setStyleSheet(f"""
            QWidget {{
                background-color: {custom_color if custom_color else 'qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff4500, stop:1 #ff8c00)'};
                border: 3px solid white;
                border-radius: 10px;
            }}
        """)
        container_layout = QVBoxLayout()
        container_layout.setContentsMargins(10, 10, 10, 10)
        container.setLayout(container_layout)
        
        # 创建标签
        label = QLabel(message)
        label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        label.setWordWrap(True)
        label.setStyleSheet("color: white; padding: 5px;")
        container_layout.addWidget(label)
        
        layout.addWidget(container)
        
        # 计算位置（窗口右上角，确保在窗口内部）
        parent_rect = self.geometry()
        # 缩小弹窗尺寸
        label_width = 220
        label_height = 55
        
        # 确保在窗口内部
        x = max(parent_rect.left() + 10, parent_rect.right() - label_width - 10)
        y = self.notification_y_position + (len(self.notification_widgets) * 55)
        
        # 确保不超过窗口底部
        max_y = parent_rect.bottom() - label_height - 10
        if y > max_y:
            y = max_y
        
        notification.setGeometry(x, y, label_width, label_height)
        notification.show()
        notification.raise_()
        
        # 点击关闭功能
        notification.mousePressEvent = lambda event: self.remove_notification(notification)
        
        self.notification_widgets.append({
            'widget': notification,
            'create_time': time.time(),
            'duration': duration
        })
        
        # 设置定时器自动关闭
        QTimer.singleShot(duration, lambda: self.remove_notification(notification))
    
    def remove_notification(self, notification_widget):
        """移除通知并重新排列剩余通知"""
        for i, notif in enumerate(self.notification_widgets):
            if notif['widget'] == notification_widget:
                try:
                    notif['widget'].close()
                    notif['widget'].deleteLater()
                except:
                    pass
                self.notification_widgets.pop(i)
                break
        
        self.reposition_notifications()
    
    def reposition_notifications(self):
        """重新排列所有通知的位置"""
        parent_rect = self.geometry()
        label_width = 220
        label_height = 55
        
        for i, notif in enumerate(self.notification_widgets):
            x = max(parent_rect.left() + 10, parent_rect.right() - label_width - 10)
            y = self.notification_y_position + (i * 55)
            # 确保不超过窗口底部
            max_y = parent_rect.bottom() - label_height - 10
            if y > max_y:
                y = max_y
            notif['widget'].setGeometry(x, y, label_width, label_height)
    
    def play_alert_sound(self):
        """播放提示音"""
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except ImportError:
            try:
                import subprocess
                subprocess.run(['powershell', '-c', '[console]::beep(800, 500)'], 
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except:
                print("BEEP!")
    
    def toggle_flip_camera(self, checked):
        """切换相机翻转"""
        self.flip_camera = checked
    
    def toggle_sound(self, checked):
        """切换提示音"""
        self.enable_sound = checked
    
    def toggle_annotations(self, checked):
        """切换标注显示"""
        self.show_annotations = checked
    
    def suppress_alerts(self, duration_seconds):
        """禁止弹窗一段时间"""
        self.alert_suppress_until = time.time() + duration_seconds
        minutes = duration_seconds // 60
        QMessageBox.information(self, "提示", f"已禁止弹窗 {minutes} 分钟\n状态仍会在界面上显示")
    
    def reset_all(self):
        """重置所有状态"""
        self.calibration_step = 0
        self.calibration_frames = []
        self.latest_features = None
        self.detector.reset()
        self.is_absent = False
        self.person_absent_frames = 0
        self.alert_suppress_until = 0
        self.status_label.setText("🟢 准备就绪")
        self.calibration_label.setText("请点击菜单 → 开始校准")
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        if hasattr(self, 'camera_thread'):
            self.camera_thread.running = False
        if hasattr(self, 'tracker'):
            try:
                self.tracker.close()
            except:
                pass
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = FocusGuardWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
