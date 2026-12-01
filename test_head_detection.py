
import cv2
from detection.head_detection import HeadDetector

detector = HeadDetector()
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    detector.close()
    raise SystemExit("Camera could not be opened")

print("HEAD AND EYE MOVEMENT TEST")
print("Move your head and eyes LEFT, RIGHT and CENTER")
print("Press Q to quit")

try:
    while True:
        success, frame = camera.read()

        if not success:
            print("Cannot read camera frame")
            break

        result = detector.detect(frame)

        direction = result["direction"]
        eyes = result["eyes"]
        face_count = result["face_count"]

        cv2.putText(
            frame, f"Head: {direction}", (30, 50),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2
        )

        cv2.putText(
            frame, f"Eyes: {eyes}", (30, 90),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2
        )

        cv2.putText(
            frame, f"Faces: {face_count}", (30, 130),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2
        )

        cv2.imshow("Head and Eye Movement Detection", frame)

        print(f"Head: {direction} | Eyes: {eyes}")

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()
    detector.close()
    cv2.destroyAllWindows()
