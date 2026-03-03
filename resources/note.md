# MediaPipe Models

This directory contains MediaPipe model files used by No Touch Fish (不摸鱼).

## Model Files

- `face_landmark.task` - Face detection and landmark model (~3.8 MB)
- `pose_landmarker_full.task` - Pose detection model (~9.4 MB)

## Automatic Download

Models are automatically downloaded when you:

1. Run `quickpack.bat` (Windows)
2. Run `python extract_models.py` manually

## Manual Download

If you need to download models manually:

```bash
python extract_models.py
```

## Model Source

Models are downloaded from Google's MediaPipe storage:
- https://storage.googleapis.com/mediapipe-models/

## Version Information

Current models:
- Face Landmarker: float16/1
- Pose Landmarker Full: float16/1

## Notes

- Model files are large (~13 MB total) and are excluded from git
- The `.gitkeep` file keeps the directory in version control
- Models are loaded from this directory first, falling back to MediaPipe cache if not found
