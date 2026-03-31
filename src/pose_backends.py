import cv2
import numpy as np

MEDIAPIPE_TO_COCO = [
    0,   # nose
    2,   # left_eye
    5,   # right_eye
    7,   # left_ear
    8,   # right_ear
    11,  # left_shoulder
    12,  # right_shoulder
    13,  # left_elbow
    14,  # right_elbow
    15,  # left_wrist
    16,  # right_wrist
    23,  # left_hip
    24,  # right_hip
    25,  # left_knee
    26,  # right_knee
    27,  # left_ankle
    28,  # right_ankle
]


class MediaPipePoseDetector:
    def __init__(self, min_detection_confidence=0.5, min_tracking_confidence=0.5):
        import mediapipe as mp

        self._pose = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

    def detect(self, frame):
        height, width = frame.shape[:2]
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self._pose.process(rgb_frame)
        if not results.pose_landmarks:
            return []

        person = []
        for landmark_index in MEDIAPIPE_TO_COCO:
            landmark = results.pose_landmarks.landmark[landmark_index]
            x_coord = int(landmark.x * width)
            y_coord = int(landmark.y * height)
            confidence = float(getattr(landmark, "visibility", 1.0))
            person.append([x_coord, y_coord, confidence])
        return [np.array(person, dtype=np.float32)]


class Detectron2PoseDetector:
    def __init__(self):
        from detectron2 import model_zoo
        from detectron2.config import get_cfg
        from detectron2.engine import DefaultPredictor

        cfg = get_cfg()
        cfg.merge_from_file(
            model_zoo.get_config_file("COCO-Keypoints/keypoint_rcnn_R_50_FPN_3x.yaml")
        )
        cfg.MODEL.ROI_HEADS.SCORE_THRESH_TEST = 0.5
        cfg.MODEL.WEIGHTS = model_zoo.get_checkpoint_url(
            "COCO-Keypoints/keypoint_rcnn_R_50_FPN_3x.yaml"
        )
        self._predictor = DefaultPredictor(cfg)

    def detect(self, frame):
        from .utils import filter_persons

        outputs = self._predictor(frame)
        persons, person_indices = filter_persons(outputs)
        return [persons[index] for index in person_indices]


def create_pose_detector():
    backend_errors = []

    try:
        return MediaPipePoseDetector(), "mediapipe"
    except Exception as exc:
        backend_errors.append(f"MediaPipe unavailable: {exc}")

    try:
        return Detectron2PoseDetector(), "detectron2"
    except Exception as exc:
        backend_errors.append(f"Detectron2 unavailable: {exc}")

    raise RuntimeError(" | ".join(backend_errors))
