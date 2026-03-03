import mediapipe as mp
print("MediaPipe version:", mp.__version__)
print("\nSolutions:")
for name in dir(mp.solutions):
    if not name.startswith('_'):
        print(f"  - {name}")
