
import cv2
import mediapipe as mp
import numpy as np


class HeadDetector:

    def __init__(self):
        self.face_mesh = mp.solutions.face_mesh.FaceMesh(
            max_num_faces=2,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

    def detect(self, frame):

        height, width = frame.shape[:2]

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.face_mesh.process(rgb)

        if not result.multi_face_landmarks:
            return {
                "direction": "NO FACE",
                "eyes": "UNKNOWN",
                "face_count": 0
            }

        face = result.multi_face_landmarks[0].landmark

        def point(index):
            return np.array([
                face[index].x * width,
                face[index].y * height
            ])

        # Head direction
        left_eye = point(33)
        right_eye = point(263)
        nose = point(1)

        eye_center_x = (left_eye[0] + right_eye[0]) / 2
        eye_distance = max(
            np.linalg.norm(right_eye - left_eye), 1
        )

        head_ratio = (nose[0] - eye_center_x) / eye_distance

        if head_ratio < -0.12:
            direction = "LEFT"
        elif head_ratio > 0.12:
            direction = "RIGHT"
        else:
            direction = "CENTER"

        # Eye gaze using iris landmarks
        left_iris = np.mean(
            [point(i) for i in range(468, 473)], axis=0
        )
        right_iris = np.mean(
            [point(i) for i in range(473, 478)], axis=0
        )

        # Eye corners
        left_outer = point(33)
        left_inner = point(133)
        right_inner = point(362)
        right_outer = point(263)

        def iris_position(iris, corner_a, corner_b):
            x1 = corner_a[0]
            x2 = corner_b[0]

            if abs(x2 - x1) < 1:
                return 0.5

            return (iris[0] - x1) / (x2 - x1)

        left_gaze = iris_position(
            left_iris, left_outer, left_inner
        )
        right_gaze = iris_position(
            right_iris, right_inner, right_outer
        )

        gaze = (left_gaze + right_gaze) / 2

        if gaze < 0.35:
            eyes = "LOOKING LEFT"
        elif gaze > 0.65:
            eyes = "LOOKING RIGHT"
        else:
            eyes = "LOOKING CENTER"

        return {
            "direction": direction,
            "eyes": eyes,
            "face_count": len(result.multi_face_landmarks)
        }

    def close(self):
        self.face_mesh.close()
