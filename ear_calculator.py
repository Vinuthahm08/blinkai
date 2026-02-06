# ear_calculator.py
from scipy.spatial import distance as dist

def calculate_ear(eye_points, landmarks, image_shape):
    coords = [(int(landmarks[p].x * image_shape[1]),
               int(landmarks[p].y * image_shape[0])) for p in eye_points]
    A = dist.euclidean(coords[1], coords[5])
    B = dist.euclidean(coords[2], coords[4])
    C = dist.euclidean(coords[0], coords[3])
    if C == 0:
        return 0.0
    return (A + B) / (2.0 * C)