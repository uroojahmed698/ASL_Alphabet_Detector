from collections import Counter, deque
from pathlib import Path
from queue import Queue
from threading import Thread

import cv2
import mediapipe as mp
import numpy as np
import win32com.client
from mediapipe.tasks import python
from sklearn.ensemble import RandomForestClassifier


PROJECT_DIR = Path(__file__).resolve().parent
LANDMARKER_PATH = PROJECT_DIR / "hand_landmarker.task"
ASL_CHART_PATH = Path(
    r"C:\Users\urooj\Projects\assets\american-sign-language-alphabet-chart-with-hand-gestures-for-letters-a-to-z-3BCK34R.jpg"
)
CALIBRATION_PATH = PROJECT_DIR / "asl_landmark_samples_v2.npz"
ASL_LABELS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
LANDMARK_CONFIDENCE_THRESHOLD = 0.35
STABLE_FRAME_COUNT = 4
HISTORY_LENGTH = 6
LANDMARK_COUNT = 21
FEATURE_SIZE = LANDMARK_COUNT * 3
SAMPLES_PER_TAKE = 24
FRAME_SKIP = 2
CALIBRATION_REPEATS = 3

mp_drawing = mp.tasks.vision.drawing_utils
mp_hands = mp.tasks.vision.HandLandmarksConnections
mp_drawing_styles = mp.tasks.vision.drawing_styles


def draw_landmarks(image, detection_result):
    image_copy = np.copy(image)

    for hand_landmarks in detection_result.hand_landmarks:
        mp_drawing.draw_landmarks(
            image_copy,
            hand_landmarks,
            mp_hands.HAND_CONNECTIONS,
            mp_drawing_styles.get_default_hand_landmarks_style(),
            mp_drawing_styles.get_default_hand_connections_style(),
        )

    return image_copy


def extract_hand_features(hand_landmarks):
    coordinates = np.array(
        [[landmark.x, landmark.y, landmark.z] for landmark in hand_landmarks],
        dtype=np.float32,
    )
    coordinates -= coordinates[0]
    scale = float(np.max(np.linalg.norm(coordinates[:, :2], axis=1)))
    if scale == 0:
        raise ValueError("Detected hand landmarks have no measurable size.")
    coordinates /= scale
    return coordinates.flatten()


def load_calibration_data():
    if not CALIBRATION_PATH.is_file():
        return [], []

    with np.load(CALIBRATION_PATH, allow_pickle=False) as saved_data:
        sequences = saved_data["sequences"]
        labels = saved_data["labels"]

    if sequences.ndim != 2 or sequences.shape[1] != FEATURE_SIZE:
        raise ValueError(f"Unexpected saved calibration feature shape: {sequences.shape}")
    if len(sequences) != len(labels):
        raise ValueError("Saved calibration data has mismatched samples and labels.")
    if not set(labels.tolist()).issubset(ASL_LABELS):
        raise ValueError("Saved calibration data contains an unknown letter.")
    return list(sequences), labels.tolist()


def save_calibration_data(sequences, labels):
    features = np.asarray(sequences, dtype=np.float32)
    if not sequences:
        features = np.empty((0, FEATURE_SIZE), dtype=np.float32)
    np.savez_compressed(
        CALIBRATION_PATH,
        sequences=features,
        labels=np.asarray(labels, dtype="U1"),
    )


def reset_calibration_letter(sequences, labels, letter):
    kept_samples = [
        sample for sample, label in zip(sequences, labels) if label != letter
    ]
    kept_labels = [label for label in labels if label != letter]
    removed_count = len(labels) - len(kept_labels)
    save_calibration_data(kept_samples, kept_labels)
    return kept_samples, kept_labels, removed_count


def next_calibration_target(labels):
    counts = Counter(labels)
    for letter in ASL_LABELS:
        samples_per_letter = CALIBRATION_REPEATS * SAMPLES_PER_TAKE
        if counts[letter] < samples_per_letter:
            take_number = counts[letter] // SAMPLES_PER_TAKE + 1
            return letter, take_number
    return None, None


def train_landmark_classifier(sequences, labels):
    features = np.asarray(sequences, dtype=np.float32)
    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(features, labels)
    return model


def draw_letter(frame, letter):
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 5
    thickness = 10
    (text_width, text_height), _ = cv2.getTextSize(
        letter,
        font,
        font_scale,
        thickness,
    )
    text_x = (frame.shape[1] - text_width) // 2
    text_y = (frame.shape[0] + text_height) // 2
    cv2.putText(
        frame,
        letter,
        (text_x, text_y),
        font,
        font_scale,
        (0, 255, 0),
        thickness,
    )


def draw_calibration_status(frame, letter, take, is_recording, sample_count):
    if is_recording:
        message = (
            f"CALIBRATION: recording {letter} "
            f"{sample_count}/{SAMPLES_PER_TAKE} - keep signing"
        )
    else:
        message = (
            f"CALIBRATION: show {letter}, then press SPACE "
            f"(take {take}/{CALIBRATION_REPEATS})"
        )
    cv2.putText(
        frame,
        message,
        (16, 32),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 255),
        2,
    )
    cv2.putText(
        frame,
        "Press a letter key to redo that letter.",
        (16, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 255),
        1,
    )

#creates voice for the letters detected by the model
def handle_chart_button(event, x, y, flags, state):
    if event != cv2.EVENT_LBUTTONDOWN:
        return

    left, top, right, bottom = state["button_bounds"]
    if left <= x <= right and top <= y <= bottom:
        state["chart_visible"] = not state["chart_visible"]


def draw_chart_button(frame, state):
    frame_height, frame_width = frame.shape[:2]
    button_width = min(190, frame_width - 20)
    left = frame_width - button_width - 16
    top = 16
    right = left + button_width
    bottom = top + 42
    state["button_bounds"] = (left, top, right, bottom)

    background = (40, 110, 40) if state["chart_visible"] else (60, 60, 60)
    label = "Hide ASL chart" if state["chart_visible"] else "ASL alphabet"
    cv2.rectangle(frame, (left, top), (right, bottom), background, cv2.FILLED)
    cv2.putText(
        frame,
        label,
        (left + 12, top + 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
    )


def draw_chart_overlay(frame, chart):
    frame_height, frame_width = frame.shape[:2]
    max_width = max(1, int(frame_width * 0.84))
    max_height = max(1, int(frame_height * 0.84))
    chart_height, chart_width = chart.shape[:2]
    scale = min(max_width / chart_width, max_height / chart_height)
    resized_width = max(1, int(chart_width * scale))
    resized_height = max(1, int(chart_height * scale))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
    resized_chart = cv2.resize(
        chart,
        (resized_width, resized_height),
        interpolation=interpolation,
    )

    left = (frame_width - resized_width) // 2
    top = (frame_height - resized_height) // 2
    right = left + resized_width
    bottom = top + resized_height
    cv2.rectangle(
        frame,
        (max(0, left - 8), max(0, top - 8)),
        (min(frame_width - 1, right + 7), min(frame_height - 1, bottom + 7)),
        (255, 255, 255),
        cv2.FILLED,
    )
    frame[top:bottom, left:right] = resized_chart


def speech_worker(speech_queue):
    import pythoncom

    pythoncom.CoInitialize()

    try:
        speaker = win32com.client.Dispatch("SAPI.SpVoice")

        while True:
            letter = speech_queue.get()

            if letter is None:
                break

            try:
                print("Speaking:", letter)
                speaker.Speak(str(letter))
            except Exception as e:
                print("Speech error:", e)

    finally:
        pythoncom.CoUninitialize()


def main():
    if not LANDMARKER_PATH.is_file():
        raise FileNotFoundError(f"Hand landmarker model not found: {LANDMARKER_PATH}")
    chart = cv2.imread(str(ASL_CHART_PATH))
    if chart is None:
        raise RuntimeError(f"Could not load ASL alphabet chart: {ASL_CHART_PATH}")

    calibration_sequences, calibration_labels = load_calibration_data()
    landmark_classifier = None
    target_letter, target_take = next_calibration_target(calibration_labels)
    if target_letter is None:
        landmark_classifier = train_landmark_classifier(
            calibration_sequences,
            calibration_labels,
        )
        print("Loaded your personalized A-Z landmark classifier.")
    elif calibration_labels:
        print(f"Calibration is incomplete. Press C to continue with {target_letter}.")
    else:
        print("Starting personal calibration. Hold each prompted sign and press SPACE.")

    base_options = python.BaseOptions(model_asset_path=str(LANDMARKER_PATH))
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=1,
    )
    detector = mp.tasks.vision.HandLandmarker.create_from_options(options)

    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        camera.release()
        detector.close()
        raise RuntimeError("Could not open the webcam.")

    speech_queue = Queue()
    speech_thread = Thread(
        target=speech_worker,
        args=(speech_queue,),
        daemon=True,
    )
    speech_thread.start()
    recent_predictions = deque(maxlen=HISTORY_LENGTH)
    last_spoken_letter = None
    frame_counter = 0
    calibration_mode = target_letter is not None
    capture_in_progress = False
    capture_frame_counter = 0
    captured_features = []
    chart_state = {
        "chart_visible": False,
        "button_bounds": (0, 0, 0, 0),
    }
    window_name = "ASL Alphabet"
    cv2.namedWindow(window_name)
    cv2.setMouseCallback(window_name, handle_chart_button, chart_state)

    try:
        while camera.isOpened():
            success, frame = camera.read()
            if not success:
                break

            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            detection_result = detector.detect(image)
            annotated_rgb = draw_landmarks(rgb_frame, detection_result)
            display_frame = cv2.cvtColor(annotated_rgb, cv2.COLOR_RGB2BGR)
            hand_features = None
            new_landmark_frame = False

            if detection_result.hand_landmarks:
                hand_landmarks = detection_result.hand_landmarks[0]
                hand_features = extract_hand_features(hand_landmarks)
                frame_counter += 1
                if frame_counter % FRAME_SKIP == 0:
                    new_landmark_frame = True

                if capture_in_progress:
                    capture_frame_counter += 1
                    if capture_frame_counter % FRAME_SKIP == 0:
                        captured_features.append(hand_features)
                        if len(captured_features) == SAMPLES_PER_TAKE:
                            calibration_sequences.extend(captured_features)
                            calibration_labels.extend(
                                [target_letter] * len(captured_features)
                            )
                            save_calibration_data(
                                calibration_sequences,
                                calibration_labels,
                            )
                            capture_in_progress = False
                            captured_features.clear()
                            target_letter, target_take = next_calibration_target(
                                calibration_labels
                            )
                            if target_letter is None:
                                landmark_classifier = train_landmark_classifier(
                                    calibration_sequences,
                                    calibration_labels,
                                )
                                calibration_mode = False
                                recent_predictions.clear()
                                print("Calibration complete. Personalized recognition is active.")
                            else:
                                print(
                                    f"Calibration: sign {target_letter}, "
                                    f"take {target_take}/{CALIBRATION_REPEATS}; "
                                    "press SPACE to record."
                                )

                if calibration_mode and target_letter is not None:
                    draw_letter(display_frame, target_letter)
                elif landmark_classifier is not None:
                    if new_landmark_frame:
                        probabilities = landmark_classifier.predict_proba(
                            hand_features.reshape(1, -1)
                        )[0]
                        prediction_index = int(np.argmax(probabilities))
                        letter = landmark_classifier.classes_[prediction_index]
                        confidence = float(probabilities[prediction_index])
                        if confidence >= LANDMARK_CONFIDENCE_THRESHOLD:
                            recent_predictions.append(letter)
                        else:
                            recent_predictions.clear()
                    if len(recent_predictions) == HISTORY_LENGTH:
                        stable_letter, count = Counter(recent_predictions).most_common(1)[0]
                        if count >= STABLE_FRAME_COUNT:
                            draw_letter(display_frame, stable_letter)
                            if stable_letter != last_spoken_letter:
                                speech_queue.put(stable_letter)
                                last_spoken_letter = stable_letter
                                print("Speaking:", stable_letter)
            else:
                recent_predictions.clear()
                last_spoken_letter = None
                if capture_in_progress:
                    capture_frame_counter = 0
                    captured_features.clear()
                if calibration_mode and target_letter is not None:
                    draw_letter(display_frame, target_letter)

            if calibration_mode and target_letter is not None:
                draw_calibration_status(
                    display_frame,
                    target_letter,
                    target_take,
                    capture_in_progress,
                    len(captured_features),
                )

            if chart_state["chart_visible"]:
                draw_chart_overlay(display_frame, chart)
            draw_chart_button(display_frame, chart_state)
            cv2.imshow(window_name, display_frame)
            key = cv2.waitKey(2) & 0xFF
            if key in (27, ord("q")):
                break
            if key == ord("c"):
                calibration_mode = not calibration_mode
                capture_in_progress = False
                captured_features.clear()
                recent_predictions.clear()
                if calibration_mode and target_letter is not None:
                    print(
                        f"Calibration: sign {target_letter}, take "
                        f"{target_take}/{CALIBRATION_REPEATS}; press SPACE to record."
                    )
                    print("For J and Z, make the complete motion during each recording.")
                elif calibration_mode:
                    print("Calibration data is complete.")
                    calibration_mode = False
                else:
                    print("Calibration paused.")
            elif ord("a") <= key <= ord("z") and calibration_mode:
                letter_to_redo = chr(key).upper()
                (
                    calibration_sequences,
                    calibration_labels,
                    removed_count,
                ) = reset_calibration_letter(
                    calibration_sequences,
                    calibration_labels,
                    letter_to_redo,
                )
                target_letter = letter_to_redo
                target_take = 1
                capture_in_progress = False
                captured_features.clear()
                recent_predictions.clear()
                print(
                    f"Restarted {letter_to_redo}: removed {removed_count} old "
                    "samples. Show the sign and press SPACE for take 1/3."
                )
            elif key == ord(" ") and calibration_mode and not capture_in_progress:
                if hand_features is None:
                    print("Show your hand before recording a calibration sample.")
                elif target_letter is not None:
                    capture_in_progress = True
                    capture_frame_counter = 0
                    captured_features.clear()
                    print(f"Recording {target_letter} take {target_take}...")
    finally:
        camera.release()
        detector.close()
        speech_queue.put(None)
        speech_thread.join()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()