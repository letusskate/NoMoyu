# NoMoyu (不摸鱼)

<div align="center">

<img src="pic/nomoyu.png" alt="NoMoyu Logo" width="128" height="128">

[**🇨🇳 中文**](README_zh.md) | [**🇬🇧 English**](README.md)

**桌面摄像头，检测工作专注度、坐姿和视线方向**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-blue)](https://www.microsoft.com/windows)

</div>

---

## 📖 简介

**NoMoyu（不摸鱼）** 是一个桌面摄像头软件，能实时检测您的工作专注度，以及坐姿和视线方向。

基于计算机视觉的智能桌面助手，帮助您保持健康的工作姿势并提高工作效率。

---

## ✨ 核心功能

- 🧘 **坐姿检测**：实时监测低头、弯腰、颈椎前探等不良坐姿
- 👀 **视线追踪**：检测视线是否偏离屏幕，防止走神
- 😶‍🌫️ **发呆检测**：识别长时间静止不动的发呆状态
- 🚶 **离开座位检测**：检测用户是否离开座位
- ⏰ **智能警报**：异常状态持续 3 秒后触发警报

---

## 🚀 快速体验

### 方法一：使用可执行文件，下载即用！

1. 从 [Releases](https://github.com/letusskate/NoMoyu/releases) 下载最新版本
2. 解压后运行 `NoMoyu.exe`
3. 点击"开始校准"完成 5 步校准
4. 开始使用！

### 方法二：从源码运行

```bash
# 1. 克隆仓库
git clone https://github.com/letusskate/NoMoyu.git
cd NoMoyu

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行程序
python main.py
```

---


## ⚙️ 使用说明

### 校准流程

1. **坐姿校准**：保持正常坐姿，点击确认
2. **左上角**：注视屏幕左上角，点击确认
3. **右上角**：注视屏幕右上角，点击确认
4. **左下角**：注视屏幕左下角，点击确认
5. **右下角**：注视屏幕右下角，点击确认
6. **完成**：开始自动监测

### 设置选项

- **左右翻转相机**：切换摄像头镜像模式
- **启用提示音**：开启/关闭警报提示音
- **显示关键点标注**：显示/隐藏面部和身体关键点
- **标注显示时长**：每次标注显示的持续时间（1-10 秒）
- **标注间隔**：两次标注显示之间的间隔（1-60 秒）
- **检测间隔**：检测频率（帧数）
- **坐姿阈值**：坐姿检测灵敏度
- **视线阈值**：视线检测灵敏度
- **禁止弹窗**：临时禁用警报弹窗

### 🎨 用户界面

- 📹 **实时视频反馈**：显示摄像头画面，可选关键点标注
- 🔔 **右上角通知**：优雅的弹窗通知，可点击关闭
- ⚙️ **灵活设置**：可调节检测参数、警报阈值等
- 🎬 **标注显示**：每 3 秒显示 1 秒关键点标注，视频持续流畅播放
- 🪞 **镜像模式**：默认开启相机翻转，符合照镜子习惯
#### 启动时
```
┌─────────────────────────────────┐
│                                 │
│       [黑屏/加载中]             │
│                                 │
├─────────────────────────────────┤
│ [⏳ 加载相机...] [            ] │ ← 状态标签显示加载
└─────────────────────────────────┘
```
#### 显示图像后
```
┌─────────────────────────────────┐
│                                 │
│       [摄像头实时画面]           │
│                                 │
├─────────────────────────────────┤
│ [🟢 等待校准] [请点击 开始校准]│ ← 状态标签更新
└─────────────────────────────────┘
```
#### 校准完成后
视频画面（持续播放）：
```
┌─────────────────────────────────┐
│    👤 移动中                     │ ← 视频在动
│   ● Nose                        │ ← 标注叠加在上面
│  ●───────●                      │    标注保持静止
│  ●●     ●●                      │
│   ⊙      ⊙                    │
└─────────────────────────────────┘
├─────────────────────────────────┤
│ [🟢 专注中]    [校准完成]        |
└─────────────────────────────────┘
```
### 使用效果图
<img src="pic/专注中.jpg" alt="NoMoyu Logo" height="256">
<img src="pic/视线走神.jpg" alt="NoMoyu Logo" height="256">
<img src="pic/坐姿过低.jpg" alt="NoMoyu Logo" height="256">
<img src="pic/离开座位.jpg" alt="NoMoyu Logo" height="256">

---

## 🛠️ 技术栈

- **编程语言**: Python 3.8+
- **GUI 框架**: PyQt5
- **计算机视觉**: OpenCV, MediaPipe
- **深度学习**: TensorFlow Lite
- **打包工具**: PyInstaller

---

## 📝 开发说明

如需开发或修改代码：

```bash
# 1. 克隆仓库
git clone https://github.com/yourusername/NoTouchFish.git
cd NoTouchFish

# 2. 创建虚拟环境（可选）
python -m venv venv
venv\Scripts\activate  # Windows

# 3. 安装开发依赖
pip install -r requirements.txt

# 4. 运行程序
python main.py
```

### 项目结构

```
NoMoyu/
├── resources/              ← 模型文件夹
│   ├── face_landmark.task  ← 已下载
│   ├── pose_landmarker_full.task  ← 已下载
│   ├── README.md
│   └── .gitkeep
├── download_models.py      ← 模型下载脚本
├── main.py                 ← 主程序
├── build.spec              ← PyInstaller 配置
├── quickpack.bat           ← 一键打包脚本
└── .gitignore              ← Git 忽略配置
```
### 📦 打包说明

```bash
# Windows 一键打包
双击运行：quickpack.bat

# 或使用命令行
pyinstaller build.spec
```

打包完成后，可执行文件位于 `dist/NoMoyu.exe`

**打包注意事项：**
- 首次打包会自动下载 MediaPipe 模型文件（需要网络连接）
- 打包过程约需 1-3 分钟
- 生成的 exe 文件约 100-150 MB
- 可以将整个 dist 目录分发给他人使用


---

## 📄 开源协议

本项目采用 **GPL-3.0 许可证** + **专有商用授权** 双重授权模式：

- ✅ **允许个人使用**：您可以免费使用、修改、分发本软件
- ✅ **允许学习研究**：您可以查看源代码，学习实现原理
- ✅ **允许商业使用**：需要获得专有商用授权
- ⚠️ **Copyleft 条款**：基于本项目的衍生作品必须开源
- ⚠️ **商业限制**：未经授权的商用行为被禁止

**详细说明**：
- 个人或非商业用途：遵循 GPL-3.0 协议
- 商业用途：需要单独联系作者获取商用授权
- 衍生作品：必须采用相同或兼容的开源协议

---

## 📧 联系方式

- **问题反馈**: 请在 GitHub Issues 中提交
- **功能建议**: 欢迎在 GitHub Discussions 中讨论
- **商务合作**: 请发送邮件至 [157707905@qq.com]

---

## 🙏 致谢

感谢以下开源项目：
- [MediaPipe](https://mediapipe.dev/) - 人脸和姿态检测
- [OpenCV](https://opencv.org/) - 计算机视觉库
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) - Python GUI 框架
- [TensorFlow](https://www.tensorflow.org/) - 深度学习框架

---

<div align="center">

**Made with ❤️ by NoMoyu Team**

**⭐ 如果这个项目对您有帮助，请给我们一个 Star！**

</div>
