import urllib.request

url = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"
urllib.request.urlretrieve(url, "pose_landmarker.task")

print("Downloaded model to current folder")