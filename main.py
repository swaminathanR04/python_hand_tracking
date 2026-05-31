from pathlib import Path
from urllib.request import urlretrieve

import cv2
import mediapipe as mp


WINDOW_NAME = "Hand Tracking"
MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
HandLandmarksConnections = mp.tasks.vision.HandLandmarksConnections
RunningMode = mp.tasks.vision.RunningMode


def ensure_model() -> Path:
    if MODEL_PATH.exists():
        return MODEL_PATH

    print("Downloading MediaPipe hand landmarker model...")
    urlretrieve(MODEL_URL, MODEL_PATH)
    return MODEL_PATH


def create_landmarker():
    model_path = ensure_model()
    options = HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return HandLandmarker.create_from_options(options)


def draw_landmarks(frame, detection_result):
    height, width, _ = frame.shape

    for hand_landmarks, handedness in zip(
        detection_result.hand_landmarks,
        detection_result.handedness,
    ):
        for connection in HandLandmarksConnections.HAND_CONNECTIONS:
            start = hand_landmarks[connection.start]
            end = hand_landmarks[connection.end]
            start_point = (int(start.x * width), int(start.y * height))
            end_point = (int(end.x * width), int(end.y * height))
            cv2.line(frame, start_point, end_point, (0, 255, 0), 2)

        for landmark in hand_landmarks:
            point = (int(landmark.x * width), int(landmark.y * height))
            cv2.circle(frame, point, 5, (0, 191, 255), -1)

        if handedness:
            wrist = hand_landmarks[0]
            label_point = (int(wrist.x * width), max(int(wrist.y * height) - 16, 24))
            category_name = handedness[0].category_name
            if category_name == "Left":
                category_name = "Right"
            elif category_name == "Right":
                category_name = "Left"
            label = f"{category_name} {handedness[0].score:.2f}"
            cv2.putText(
                frame,
                label,
                label_point,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )


def main():
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)

    if not cap.isOpened():
        print("Could not open webcam")
        return

    with create_landmarker() as landmarker:
        frame_timestamp_ms = 0

        while True:
            attempt = 0
            success, frame = cap.read()
            while not success and attempt < 5:
                success, frame = cap.read()
                attempt += 1

            if not success:
                print("Failed to read frame")
                break

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            result = landmarker.detect_for_video(mp_image, frame_timestamp_ms)
            draw_landmarks(frame, result)
            cv2.imshow(WINDOW_NAME, frame)

            frame_timestamp_ms += 33
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            try:
                if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
                    break
            except cv2.error:
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

