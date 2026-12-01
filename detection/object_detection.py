from pathlib import Path

from ultralytics import YOLO


class ObjectDetector:
    """Detect restricted objects using YOLO and a custom smartwatch model.

    Expected files:
      project-root/yolo11n.pt
      project-root/detection/weights.pt

    Note: the standard YOLO COCO model has no dedicated tablet/iPad class.
    Tablet detection works only if the loaded general model has those classes.
    """

    def __init__(self):
        detection_folder = Path(__file__).resolve().parent
        project_folder = detection_folder.parent
        general_model_path = project_folder / "yolo11n.pt"
        smartwatch_model_path = detection_folder / "weights.pt"

        if not general_model_path.exists():
            raise FileNotFoundError(f"General YOLO model was not found: {general_model_path}")
        if not smartwatch_model_path.exists():
            raise FileNotFoundError(f"Smartwatch model was not found: {smartwatch_model_path}")

        self.model = YOLO(str(general_model_path))
        self.smartwatch_model = YOLO(str(smartwatch_model_path))

        print("General YOLO model loaded. Classes:", self.model.names)
        print("Smartwatch model loaded. Classes:", self.smartwatch_model.names)

    @staticmethod
    def _class_name(names, class_id):
        try:
            return str(names[class_id]).strip().lower()
        except (KeyError, IndexError, TypeError):
            return str(class_id).lower()

    @staticmethod
    def _box_to_list(box):
        return [int(value) for value in box.xyxy[0].tolist()]

    def detect(self, frame):
        """Return detections with object, confidence, box, and source fields."""
        if frame is None or getattr(frame, "size", 0) == 0:
            return []

        detected_objects = []
        allowed_general_classes = {
            "person", "cell phone", "laptop", "tv", "tablet", "ipad"
        }

        # Standard YOLO commonly recognizes person, cell phone and laptop.
        # It does not reliably identify tablets unless trained for them.
        for result in self.model(frame, verbose=False, conf=0.40):
            for box in result.boxes:
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                class_name = self._class_name(result.names, class_id)
                if class_name not in allowed_general_classes:
                    continue
                detected_objects.append({
                    "object": class_name,
                    "confidence": confidence,
                    "box": self._box_to_list(box),
                    "source": "general",
                })

        # The custom model should have a class name containing "watch".
        for result in self.smartwatch_model(frame, verbose=False, conf=0.50):
            for box in result.boxes:
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                class_name = self._class_name(result.names, class_id)
                if "watch" not in class_name:
                    continue
                detected_objects.append({
                    "object": "smartwatch",
                    "confidence": confidence,
                    "box": self._box_to_list(box),
                    "source": "custom_smartwatch",
                })

        return detected_objects


def check_special_objects(detected_objects):
    """Convert object detections into violation dictionaries used by app.py."""
    object_to_violation = {
        "smartwatch": ("SMARTWATCH", "HIGH"),
        "cell phone": ("MOBILE_PHONE", "HIGH"),
        "phone": ("MOBILE_PHONE", "HIGH"),
        "tablet": ("TABLET", "HIGH"),
        "ipad": ("TABLET", "HIGH"),
        "laptop": ("EXTRA_LAPTOP", "HIGH"),
    }

    violations = []
    seen_types = set()

    for obj in detected_objects or []:
        object_name = str(obj.get("object", "")).strip().lower()
        if object_name not in object_to_violation:
            continue
        try:
            confidence = float(obj.get("confidence", 0))
        except (TypeError, ValueError):
            continue
        if not 0 <= confidence <= 1:
            continue

        violation_type, severity = object_to_violation[object_name]
        # One record per type per frame; app.py should apply a cooldown across frames.
        if violation_type in seen_types:
            continue
        seen_types.add(violation_type)
        violations.append({
            "type": violation_type,
            "severity": severity,
            "confidence": round(confidence * 100, 2),
        })

    return violations
