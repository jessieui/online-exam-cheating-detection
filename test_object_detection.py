
import cv2
import sounddevice as sd
import numpy as np
import csv
import time
from pathlib import Path
from datetime import datetime
from threading import Lock

from detection.object_detection import ObjectDetector


# ---------------- SETTINGS ----------------

AUDIO_THRESHOLD = 0.08
AUDIO_COOLDOWN = 3
LOG_FILE = Path("monitoring_events.csv")

audio_level = 0.0
audio_lock = Lock()
last_audio_event = 0.0


# ---------------- SAVE EVENTS ----------------

def save_event(event_type, details):
    new_file = not LOG_FILE.exists()

    with LOG_FILE.open(
        "a", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)

        if new_file:
            writer.writerow([
                "Timestamp", "Event", "Details"
            ])

        writer.writerow([
            datetime.now().isoformat(timespec="seconds"),
            event_type,
            details
        ])

    print(f"[SAVED] {event_type}: {details}")


# ---------------- AUDIO CALLBACK ----------------

def audio_callback(indata, frames, callback_time, status):
    global audio_level

    level = float(
        np.sqrt(np.mean(np.square(indata.astype(np.float32))))
    )

    with audio_lock:
        audio_level = level


# ---------------- START SYSTEM ----------------

print("Loading AI monitoring system...")

detector = ObjectDetector()
camera = cv2.VideoCapture(0)

if not camera.isOpened():
    raise SystemExit(
        "Webcam not found. Close other camera applications."
    )


# ---------------- FACE DETECTION ----------------

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)


# ---------------- MICROPHONE ----------------

audio_stream = None

try:
    audio_stream = sd.InputStream(
        channels=1,
        samplerate=16000,
        callback=audio_callback
    )
    audio_stream.start()
    print("Microphone started.")

except Exception as error:
    print("Microphone error:", error)


print("Show your phone or laptop to the webcam.")
print("Play sound to test audio monitoring.")
print("Press Q to exit.")


# ---------------- MAIN LOOP ----------------

try:
    while True:

        success, frame = camera.read()

        if not success:
            print("Cannot read webcam.")
            break

        # Face detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40)
        )

        for x, y, w, h in faces:
            cv2.rectangle(
                frame, (x, y), (x+w, y+h),
                (255, 120, 0), 2
            )

        # Object detection
        objects = detector.detect(frame)
        names = []

        for obj in objects:
            name = obj["object"].lower()
            confidence = obj["confidence"]

            names.append(name)

            x1, y1, x2, y2 = obj["box"]

            if name == "cell phone":
                label = "MOBILE PHONE"
            elif name == "laptop":
                label = "LAPTOP"
            elif name == "person":
                label = "PERSON"
            else:
                label = name.upper()

            cv2.rectangle(
                frame, (x1, y1), (x2, y2),
                (0, 220, 0), 2
            )

            cv2.putText(
                frame,
                f"{label} {confidence:.2f}",
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (0, 220, 0), 2
            )

            # Save only when a supported suspicious
            # object is detected.
            if name in ("cell phone", "laptop"):
                save_event(
                    "OBJECT_DETECTED",
                    f"{label}; confidence={confidence:.2f}"
                )

        # Audio monitoring
        with audio_lock:
            level = audio_level

        now = time.monotonic()

        if level > AUDIO_THRESHOLD:
            audio_text = "LOUD SOUND DETECTED"
            color = (0, 0, 255)

            if now - last_audio_event >= AUDIO_COOLDOWN:
                save_event(
                    "LOUD_AUDIO",
                    f"RMS level={level:.4f}"
                )
                last_audio_event = now
        else:
            audio_text = "NORMAL AUDIO"
            color = (0, 200, 0)

        # Display information
        cv2.putText(
            frame, f"Faces: {len(faces)}",
            (10, 28), cv2.FONT_HERSHEY_SIMPLEX,
            0.65, (255, 255, 0), 2
        )

        cv2.putText(
            frame,
            "Objects: " + (", ".join(sorted(set(names))) or "None"),
            (10, 58), cv2.FONT_HERSHEY_SIMPLEX,
            0.5, (255, 255, 0), 2
        )

        cv2.putText(
            frame, audio_text,
            (10, 88), cv2.FONT_HERSHEY_SIMPLEX,
            0.65, color, 2
        )

        cv2.putText(
            frame,
            f"Audio level: {level:.4f}",
            (10, 118), cv2.FONT_HERSHEY_SIMPLEX,
            0.55, (255, 255, 0), 2
        )

        cv2.imshow("AI Exam Monitoring Test", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:
    camera.release()

    if audio_stream is not None:
        audio_stream.stop()
        audio_stream.close()

    cv2.destroyAllWindows()

    print("Monitoring stopped.")
    print("Event log:", LOG_FILE.resolve())
