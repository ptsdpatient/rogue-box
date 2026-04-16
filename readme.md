# Python Boxing Pose Game

A webcam-based boxing game built with **Python**, **OpenCV**, and **MediaPipe Pose Landmarker**.


![preview](preview.png)


Players use real body movement to perform boxing actions such as **jab**, **hook**, **uppercut**, **guard**, and **duck**. The system tracks up to two people on camera and awards points for successful moves.

---

## Features

* Real-time body pose tracking using MediaPipe
* Two-player local play on one camera
* Motion-based boxing controls
* Moves detected:

  * Jab
  * Hook
  * Uppercut
  * Guard
  * Duck
* Score system with win target
* Combo tracking
* Move cooldown to reduce spam inputs
* Smoothed landmark motion for stability

---

## Requirements

* Python 3.10+ recommended
* Webcam
* Windows / Linux / macOS

### Python Packages

```bash
pip install opencv-python mediapipe
```

---

## Project Structure

```text
project/
├── test.py
├── pose_landmarker.task
└── README.md
```

* `test.py` = main game script
* `pose_landmarker.task` = MediaPipe pose model file

---

## Setup

1. Download the MediaPipe pose model (`pose_landmarker.task`).
2. Place it in your project folder.
3. Update the path inside the script if needed:

```python
model_path = r"C:\path\to\pose_landmarker.task"
```

---

## Run

```bash
python test.py
```

Press **ESC** to close the game window.

---

## Controls (Physical Movement)

### Jab

Keep fist close to shoulder and punch forward.

### Hook

Keep fist and elbow on similar height and swing sideways.

### Uppercut

Raise fist above shoulder line.

### Guard

Raise forearms near face.

### Duck

Lower head below the configured threshold.

---

## Scoring Example

* Jab = +10
* Hook = +20
* Uppercut = +30
* First player to target score wins.

Values can be changed in the script `CONFIG` section.

---

## Tuning Detection

All gameplay thresholds are inside the `CONFIG` dictionary near the top of the script.

Examples:

```python
CONFIG["GENERAL"]["win_score"] = 500
CONFIG["JAB"]["max_shoulder_fist"] = 0.10
CONFIG["HOOK"]["max_elbow_height_diff"] = 0.08
```

---

## Troubleshooting

### Camera not opening

Check webcam permissions and close other apps using the camera.

### Detection unstable

* Improve room lighting
* Keep upper body visible
* Stand farther from camera
* Use higher resolution webcam

### Only one player detected

Ensure both players are fully visible and not overlapping.

---

## Future Ideas

* Sound effects
* Round timer
* KO system
* Android port
* LibGDX version
* Online multiplayer
* AI opponent

---

## Disclaimer

This project is for entertainment / experimentation. It is not a medical fitness tracker.
