# NoMoyu

<div align="center">

<img src="pic/nomoyu.png" alt="NoMoyu Logo" width="128" height="128">

[**🇨🇳 中文**](README_zh.md) | [**🇬🇧 English**](README.md)

**Desktop Camera for Monitoring Work Focus, Posture and Gaze Direction**

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-blue)](https://www.microsoft.com/windows)

</div>

---

## 📖 Introduction

**NoMoyu (Don't Slack Off)** is a desktop camera software that can real-time monitor your work focus, posture and gaze direction.

An intelligent desktop assistant based on computer vision to help you maintain healthy working posture and improve work efficiency.

---

## ✨ Core Features

- 🧘 **Posture Detection**: Real-time monitoring of poor postures like head down, slouching, neck protrusion
- 👀 **Gaze Tracking**: Detects if gaze deviates from screen to prevent distraction
- 😶‍🌫️ **Blank Staring Detection**: Identifies prolonged stationary staring state
- 🚶 **Absent Detection**: Detects if user leaves the seat
- ⏰ **Smart Alert**: Triggers alert after 3 seconds of abnormal state

---

## 🚀 Quick Start

### Method 1: Using Executable

1. Download the latest version from [Releases](https://github.com/letusskate/NoMoyu/releases)
2. Extract and run `NoMoyu.exe`
3. Click "Start Calibration" to complete 5-step calibration
4. Start using!

### Method 2: Running from Source

```bash
# 1. Clone the repository
git clone https://github.com/letusskate/NoMoyu.git
cd NoMoyu

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python main.py
```

---

## 📦 Packaging Instructions

```bash
# Windows one-click packaging
Double-click: quickpack.bat

# Or use command line
pyinstaller build.spec
```

After packaging, the executable is located at `dist/NoMoyu.exe`

**Packaging Notes:**
- First packaging will automatically download MediaPipe model files (requires internet connection)
- Packaging process takes about 1-3 minutes
- Generated exe file is approximately 100-150 MB
- You can distribute the entire dist directory to others

---

## ⚙️ Usage Guide

### Calibration Process

1. **Posture Calibration**: Maintain normal posture, click confirm
2. **Top-left**: Look at screen top-left, click confirm
3. **Top-right**: Look at screen top-right, click confirm
4. **Bottom-left**: Look at screen bottom-left, click confirm
5. **Bottom-right**: Look at screen bottom-right, click confirm
6. **Complete**: Start automatic monitoring

### Settings Options

- **Flip Camera**: Toggle camera mirror mode
- **Enable Sound**: Turn on/off alert sound
- **Show Annotations**: Display/hide facial and body keypoints
- **Annotation Duration**: Duration of each annotation display (1-10 seconds)
- **Annotation Interval**: Interval between annotation displays (1-60 seconds)
- **Detection Interval**: Detection frequency (frames)
- **Posture Threshold**: Posture detection sensitivity
- **Gaze Threshold**: Gaze detection sensitivity
- **Suppress Alerts**: Temporarily disable alert popups

### Software Performance
<img src="pic/专注中.jpg" alt="NoMoyu Logo" height="256">
<img src="pic/视线走神.jpg" alt="NoMoyu Logo" height="256">
<img src="pic/坐姿过低.jpg" alt="NoMoyu Logo" height="256">
<img src="pic/离开座位.jpg" alt="NoMoyu Logo" height="256">


---

## 🛠️ Tech Stack

- **Programming Language**: Python 3.8+
- **GUI Framework**: PyQt5
- **Computer Vision**: OpenCV, MediaPipe
- **Deep Learning**: TensorFlow Lite
- **Packaging Tool**: PyInstaller

---

## 📝 Development Notes

For development or code modification:

```bash
# 1. Clone the repository
git clone https://github.com/letusskate/NoMoyu.git
cd NoMoyu

# 2. Create virtual environment (optional)
python -m venv venv
venv\Scripts\activate  # Windows

# 3. Install development dependencies
pip install -r requirements.txt

# 4. Run the application
python main.py
```

### Project Structure

```
NoMoyu/
├── resources/              ← Model directory
│   ├── face_landmark.task  ← Downloaded
│   ├── pose_landmarker_full.task  ← Downloaded
│   ├── README.md
│   └── .gitkeep
├── download_models.py      ← Model download script
├── main.py                 ← Main program
├── build.spec              ← PyInstaller configuration
├── quickpack.bat           ← One-click packaging script
└── .gitignore              ← Git ignore configuration
```

---

## 📄 License

This project uses **GPL-3.0 License** + **Proprietary Commercial License** dual licensing:

- ✅ **Personal Use Allowed**: You can use, modify, and distribute this software for free
- ✅ **Learning & Research Allowed**: You can view source code and learn implementation
- ✅ **Commercial Use Allowed**: Requires proprietary commercial authorization
- ⚠️ **Copyleft Clause**: Derivative works must be open source
- ⚠️ **Commercial Restriction**: Unauthorized commercial use is prohibited

**Detailed Explanation**:
- Personal or non-commercial use: Follow GPL-3.0 license
- Commercial use: Contact author separately for commercial authorization
- Derivative works: Must use same or compatible open source license

---

## 📧 Contact

- **Bug Reports**: Please submit in GitHub Issues
- **Feature Requests**: Welcome to discuss in GitHub Discussions
- **Business Cooperation**: Please email to [157707905@qq.com]

---

## 🙏 Acknowledgments

Thanks to the following open source projects:
- [MediaPipe](https://mediapipe.dev/) - Face and pose detection
- [OpenCV](https://opencv.org/) - Computer vision library
- [PyQt5](https://www.riverbankcomputing.com/software/pyqt/) - Python GUI framework
- [TensorFlow](https://www.tensorflow.org/) - Deep learning framework

---

<div align="center">

**Made with ❤️ by NoMoyu Team**

**⭐ If this project helps you, please give us a Star!**

</div>
