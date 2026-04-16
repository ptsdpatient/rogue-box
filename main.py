import cv2
import mediapipe as mp
import time
import math
from collections import deque

# ==========================================================
# TWO PLAYER BOXING GAME
# ----------------------------------------------------------
# Changes:
# ✅ Score system (no health)
# ✅ Jab / Hook / Uppercut points
# ✅ Guard state (temporary invulnerable)
# ✅ First to target score wins
# ✅ Fix KeyError when only one player detected
# ==========================================================

# ----------------------------------------------------------
# CONFIG
# ----------------------------------------------------------
CONFIG = {

    "GENERAL": {
        "smooth_alpha": 0.30,
        "history_frames": 8,
        "cooldown": 0.55,
        "halt_speed": 0.010,
        "num_poses": 2,
        "win_score": 500
    },

    "POINTS": {
        "JAB": 10,
        "HOOK": 20,
        "UPPERCUT": 30
    },

    "JAB": {
        "max_shoulder_fist": 0.10
    },

    "HOOK": {
        "max_elbow_height_diff": 0.08
    },

    "UPPERCUT": {
        "min_above_shoulder": 0.08
    },

    "GUARD": {
        "max_face_dist": 0.16,
        "protect_time": 1.0
    },

    "DUCK": {
        "head_y_trigger": 0.58,
        "protect_time": 1.0
    }
}

# ----------------------------------------------------------
# MediaPipe
# ----------------------------------------------------------
mp_pose = mp.tasks.vision
BaseOptions = mp.tasks.BaseOptions
PoseLandmarker = mp_pose.PoseLandmarker
PoseLandmarkerOptions = mp_pose.PoseLandmarkerOptions
VisionRunningMode = mp_pose.RunningMode

model_path = r"C:\Users\tanis\Documents\Projects\body-track\pose_landmarker.task"

options = PoseLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=model_path),
    running_mode=VisionRunningMode.VIDEO,
    num_poses=2
)

pose = PoseLandmarker.create_from_options(options)

cap = cv2.VideoCapture(0)

# ----------------------------------------------------------
# Helpers
# ----------------------------------------------------------
def lm(p):
    return {"x": p.x, "y": p.y, "z": p.z}

def dist(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])

def smooth(curr, prev, alpha):
    if prev is None:
        return curr

    return {
        "x": prev["x"] + alpha * (curr["x"] - prev["x"]),
        "y": prev["y"] + alpha * (curr["y"] - prev["y"]),
        "z": prev["z"] + alpha * (curr["z"] - prev["z"])
    }

# ----------------------------------------------------------
# Fighter Class
# ----------------------------------------------------------
class Fighter:

    def __init__(self, pid):

        self.pid = pid

        self.prev_left = None
        self.prev_right = None

        self.hist_left = deque(maxlen=8)
        self.hist_right = deque(maxlen=8)

        self.last_action = ""
        self.last_action_time = 0

        self.score = 0
        self.combo = []

        self.guard_until = 0
        self.duck_until = 0

    # --------------------------------------
    def halted(self, hist):

        if len(hist) < 3:
            return False

        a = hist[-3]
        b = hist[-2]
        c = hist[-1]

        avg = (dist(a, b) + dist(b, c)) / 2

        return avg < CONFIG["GENERAL"]["halt_speed"]

    # --------------------------------------
    def is_guarding(self):
        return time.time() < self.guard_until

    def is_ducking(self):
        return time.time() < self.duck_until

    def protected(self):
        return self.is_guarding() or self.is_ducking()

    # --------------------------------------
    def register_combo(self, move):

        self.combo.append(move)

        if len(self.combo) > 5:
            self.combo.pop(0)

    # --------------------------------------
    def detect_guard(self, nose, lw, rw):

        if (
            dist(nose, lw) < CONFIG["GUARD"]["max_face_dist"]
            and
            dist(nose, rw) < CONFIG["GUARD"]["max_face_dist"]
        ):
            self.guard_until = time.time() + CONFIG["GUARD"]["protect_time"]
            return True

        return False

    # --------------------------------------
    def detect_duck(self, nose):

        if nose["y"] > CONFIG["DUCK"]["head_y_trigger"]:
            self.duck_until = time.time() + CONFIG["DUCK"]["protect_time"]
            return True

        return False

    # --------------------------------------
    def detect_side(self, side, hist, shoulder, elbow, wrist):

        if len(hist) < 3:
            return ""

        if not self.halted(hist):
            return ""

        # Jab
        if dist(shoulder, wrist) < CONFIG["JAB"]["max_shoulder_fist"]:
            return f"{side} JAB"

        # Hook
        if abs(wrist["y"] - elbow["y"]) < CONFIG["HOOK"]["max_elbow_height_diff"]:
            return f"{side} HOOK"

        # Uppercut
        if (shoulder["y"] - wrist["y"]) > CONFIG["UPPERCUT"]["min_above_shoulder"]:
            return f"{side} UPPERCUT"

        return ""

    # --------------------------------------
    def update(self, P):

        nose = lm(P[0])

        LS = lm(P[11])
        RS = lm(P[12])

        LE = lm(P[13])
        RE = lm(P[14])

        LW = smooth(lm(P[15]), self.prev_left, CONFIG["GENERAL"]["smooth_alpha"])
        RW = smooth(lm(P[16]), self.prev_right, CONFIG["GENERAL"]["smooth_alpha"])

        self.prev_left = LW
        self.prev_right = RW

        self.hist_left.append(LW)
        self.hist_right.append(RW)

        action = ""

        # Guard priority
        if self.detect_guard(nose, LW, RW):
            action = "GUARD"

        # Duck
        elif self.detect_duck(nose):
            action = "DUCK"

        now = time.time()

        if not action and now - self.last_action_time > CONFIG["GENERAL"]["cooldown"]:

            left = self.detect_side("LEFT", self.hist_left, LS, LE, LW)
            right = self.detect_side("RIGHT", self.hist_right, RS, RE, RW)

            action = left if left else right

            if action:
                self.last_action = action
                self.last_action_time = now
                self.register_combo(action)

        return {
            "nose": nose,
            "LS": LS,
            "RS": RS,
            "LE": LE,
            "RE": RE,
            "LW": LW,
            "RW": RW,
            "action": action
        }

# ----------------------------------------------------------
# Score Logic
# ----------------------------------------------------------
def apply_score(attacker, defender, move):

    if not move:
        return

    if defender.protected():
        return

    if "JAB" in move:
        attacker.score += CONFIG["POINTS"]["JAB"]

    elif "HOOK" in move:
        attacker.score += CONFIG["POINTS"]["HOOK"]

    elif "UPPERCUT" in move:
        attacker.score += CONFIG["POINTS"]["UPPERCUT"]

# ----------------------------------------------------------
# Players
# ----------------------------------------------------------
players = {}

winner = ""

# ----------------------------------------------------------
# Main Loop
# ----------------------------------------------------------
while cap.isOpened():

    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)

    h, w, _ = frame.shape

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb
    )

    result = pose.detect_for_video(
        mp_image,
        int(time.time() * 1000)
    )

    outputs = {}

    if result.pose_landmarks:

        for pid, P in enumerate(result.pose_landmarks):

            if pid not in players:
                players[pid] = Fighter(pid)

            outputs[pid] = players[pid].update(P)

        # --------------------------------------
        # Safe hit resolution (fix KeyError)
        # --------------------------------------
        if 0 in outputs and 1 in outputs:

            apply_score(players[0], players[1], outputs[0]["action"])
            apply_score(players[1], players[0], outputs[1]["action"])

        # --------------------------------------
        # Winner check
        # --------------------------------------
        for pid in players:
            if players[pid].score >= CONFIG["GENERAL"]["win_score"]:
                winner = f"P{pid+1} WINS!"

        # --------------------------------------
        # Draw fighters
        # --------------------------------------
        for pid in outputs:

            data = outputs[pid]
            fighter = players[pid]

            hx = int(data["nose"]["x"] * w)
            hy = int(data["nose"]["y"] * h)

            cv2.circle(frame, (hx, hy), 20, (0,255,0), 3)

            arms = [
                (data["LS"], data["LE"], data["LW"]),
                (data["RS"], data["RE"], data["RW"])
            ]

            for A, B, C in arms:

                ax, ay = int(A["x"] * w), int(A["y"] * h)
                bx, by = int(B["x"] * w), int(B["y"] * h)
                cx, cy = int(C["x"] * w), int(C["y"] * h)

                cv2.line(frame, (ax, ay), (bx, by), (0,255,0), 3)
                cv2.line(frame, (bx, by), (cx, cy), (0,255,0), 3)
                cv2.circle(frame, (cx, cy), 14, (0,0,255), 3)

            # Label
            cv2.putText(
                frame,
                f"P{pid+1}: {data['action']}",
                (hx - 70, hy - 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0,255,255),
                2
            )

            # Score UI
            sx = 20 if pid == 0 else w - 240

            cv2.putText(
                frame,
                f"P{pid+1} SCORE: {fighter.score}",
                (sx, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255,255,255),
                2
            )

            cv2.putText(
                frame,
                f"TARGET: {CONFIG['GENERAL']['win_score']}",
                (sx, 70),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255,255,255),
                2
            )

            cv2.putText(
                frame,
                "Combo: " + " > ".join(fighter.combo[-3:]),
                (sx, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0,255,255),
                2
            )

            if fighter.is_guarding():
                cv2.putText(
                    frame,
                    "GUARD",
                    (sx, 130),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0,255,0),
                    2
                )

            elif fighter.is_ducking():
                cv2.putText(
                    frame,
                    "DUCK",
                    (sx, 130),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0,255,0),
                    2
                )

    # Winner
    if winner:
        cv2.putText(
            frame,
            winner,
            (w//2 - 150, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (0,255,255),
            3
        )

    cv2.imshow("2 Player Boxing Score Game", frame)

    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()