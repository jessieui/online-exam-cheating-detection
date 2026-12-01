
import cv2
from ultralytics import YOLO

print("===================================")
print("SMARTWATCH MODEL TEST")
print("===================================")

model = YOLO("detection/weights.pt")

print("Classes:", model.names)
print("")

cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("❌ Camera could not be opened")
    exit()

print("Camera started.")
print("Show your hand WITHOUT a smartwatch.")
print("Then show your smartwatch.")
print("Press Q to quit.")
print("===================================")

while True:

    ret, frame = cap.read()

    if not ret:
        print("❌ Failed to read camera frame")
        break

    results = model(
        frame,
        conf=0.30,
        verbose=False
    )

    for result in results:

        for box in result.boxes:

            confidence = float(box.conf[0])
            class_id = int(box.cls[0])

            class_name = result.names[class_id]

            x1, y1, x2, y2 = map(
                int,
                box.xyxy[0]
            )

            # --------------------------------
            # SMARTWATCH DETECTED
            # --------------------------------

            if confidence >= 0.75:

                print(
                    f"⚠️ SMARTWATCH DETECTED | "
                    f"Confidence: {confidence:.2f}"
                )

                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (0, 0, 255),
                    2
                )

                cv2.putText(
                    frame,
                    f"{class_name} {confidence:.2f}",
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

            else:

                # Low confidence prediction
                cv2.rectangle(
                    frame,
                    (x1, y1),
                    (x2, y2),
                    (255, 255, 0),
                    1
                )

                cv2.putText(
                    frame,
                    f"low {confidence:.2f}",
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 0),
                    1
                )

    cv2.imshow(
        "Smartwatch Model Test",
        frame
    )

    key = cv2.waitKey(1) & 0xFF

    if key == ord("q"):
        break


cap.release()
cv2.destroyAllWindows()

print("")
print("===================================")
print("SMARTWATCH TEST STOPPED")
print("===================================")
