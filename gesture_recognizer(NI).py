# gesture_recognizer.py
import sys
print(sys.executable)
import numpy as np
import tensorflow as tf
import mediapipe as mp
import cv2

class GestureRecognizer:
    def __init__(self, model_path="gesture_model.h5"):
        try:
            self.model = tf.keras.models.load_model(model_path)
            print(f"[INFO] Model loaded successfully from: {model_path}")
        except FileNotFoundError:
            print(f"[ERROR] Model file not found at: {model_path}")
            self.model = None
        except Exception as e:
            print(f"[ERROR] Failed to load model: {e}")
            self.model = None

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.4,
            min_tracking_confidence=0.3
        )
        self.mp_drawing = mp.solutions.drawing_utils
        self.drawing_styles = mp.solutions.drawing_styles

        self.sequence = []
        self.SEQUENCE_LENGTH = 30
        self.gesture_threshold = 0.5
        self.current_gesture = None
        self.current_landmarks = None

        self.GESTURES = {
            0: "volume_up",
            1: "volume_down",
            2: "zoom_in",
            3: "zoom_out",
            4: "none"
        }

    def process_frame(self, frame):
        if self.model is None:
            print("[DEBUG] Model is None, returning None.")
            return None

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)
        self.current_landmarks = None  # Reset landmarks for each frame

        if results.multi_hand_landmarks:
            print("[DEBUG] Hand landmarks detected.")
            self.current_landmarks = results.multi_hand_landmarks[0]
            landmarks = []
            for landmark in self.current_landmarks.landmark:
                landmarks.extend([landmark.x, landmark.y, landmark.z])

            self.sequence.append(landmarks)
            self.sequence = self.sequence[-self.SEQUENCE_LENGTH:]
            print(f"[DEBUG] Sequence length: {len(self.sequence)}")

            if len(self.sequence) == self.SEQUENCE_LENGTH:
                prediction = self.model.predict(np.expand_dims(self.sequence, axis=0))[0]
                max_prob = np.max(prediction)
                predicted_class_index = np.argmax(prediction)
                predicted_gesture = self.GESTURES.get(predicted_class_index, "unknown")
                print(f"[DEBUG] Prediction: {prediction}")
                print(f"[DEBUG] Max probability: {max_prob}")
                print(f"[DEBUG] Predicted gesture index: {predicted_class_index}, label: {predicted_gesture}")

                if max_prob > self.gesture_threshold:
                    self.current_gesture = predicted_gesture
                    print(f"[DEBUG] Gesture recognized: {self.current_gesture}")
                else:
                    self.current_gesture = None
                    print("[DEBUG] Prediction below threshold.")
            else:
                self.current_gesture = None
        else:
            print("[DEBUG] No hand landmarks detected.")
            self.sequence = []
            self.current_gesture = None

        return self.current_gesture, self.current_landmarks

    def get_current_gesture(self):
        return self.current_gesture

if __name__ == "__main__":
    recognizer = GestureRecognizer()
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("[ERROR] Cannot open webcam")
        exit()

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Can't receive frame. Exiting ...")
            break

        frame = cv2.flip(frame, 1)
        gesture, landmarks = recognizer.process_frame(frame)

        if landmarks:
            recognizer.mp_drawing.draw_landmarks(
                frame,
                landmarks,
                recognizer.mp_hands.HAND_CONNECTIONS,
                recognizer.drawing_styles.get_default_hand_landmarks_style(),
                recognizer.drawing_styles.get_default_hand_connections_style())

        if gesture:
            print(f"Detected Gesture: {gesture}")
            cv2.putText(frame, gesture, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        cv2.imshow('Hand Gesture Recognition', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()