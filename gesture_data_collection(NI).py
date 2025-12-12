import cv2
import mediapipe as mp
import os
import numpy as np
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox
from threading import Thread

# MediaPipe setup
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.5)
mp_drawing = mp.solutions.drawing_utils

# Parameters
DATASET_PATH = "gesture_dataset"
os.makedirs(DATASET_PATH, exist_ok=True)
SEQUENCE_LENGTH = 30
DEFAULT_SAMPLE_SIZE = 100
SAMPLE_SIZE = DEFAULT_SAMPLE_SIZE

GESTURES = {
    0: "volume_up",
    1: "volume_down",
    2: "zoom_in",
    3: "zoom_out",
    4: "none"
}
GESTURE_LIST = list(GESTURES.values())

# Webcam setup
cap = cv2.VideoCapture(0)
is_recording = False
sample_count = 0
camera_active = True  # Flag to control camera feed

# Function to enhance frame for low illumination
def enhance_frame(frame):
    # Convert to HSV color space
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)

    # Apply adaptive histogram equalization to the Value channel
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    v_eq = clahe.apply(v)

    # Merge the equalized Value channel back into HSV
    hsv_eq = cv2.merge((h, s, v_eq))

    # Convert back to BGR
    enhanced_frame = cv2.cvtColor(hsv_eq, cv2.COLOR_HSV2BGR)
    return enhanced_frame

# Tkinter GUI
class GestureApp:
    def __init__(self, master):
        self.master = master
        master.title("🖐️ Gesture Dataset Recorder")
        master.geometry("400x350")
        master.resizable(False, False)
        master.configure(bg="#f5f5f5")

        self.selected_class = tk.StringVar(value=GESTURE_LIST[0])
        self.sample_size = tk.IntVar(value=DEFAULT_SAMPLE_SIZE)
        self.camera_active = tk.BooleanVar(value=True) # Control camera feed

        # Title
        title = tk.Label(master, text="Gesture Recorder", font=("Helvetica", 16, "bold"), bg="#f5f5f5", fg="#333")
        title.pack(pady=10)

        # Sample Size Customization
        sample_frame = tk.Frame(master, bg="#f5f5f5")
        sample_frame.pack(pady=5)
        ttk.Label(sample_frame, text="Number of Samples:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.sample_entry = ttk.Entry(sample_frame, textvariable=self.sample_size, width=10)
        self.sample_entry.grid(row=0, column=1, padx=5, pady=5, sticky="e")

        # Gesture selection
        form_frame = tk.Frame(master, bg="#f5f5f5")
        form_frame.pack(pady=5)

        ttk.Label(form_frame, text="Select Gesture Class:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.combo = ttk.Combobox(form_frame, textvariable=self.selected_class, values=GESTURE_LIST, state="readonly", width=25)
        self.combo.current(0)
        self.combo.grid(row=0, column=1, padx=5, pady=5, sticky="e")

        # Buttons
        self.start_button = ttk.Button(master, text="▶ Start Recording", command=self.start_recording)
        self.start_button.pack(pady=10)

        self.stop_button = ttk.Button(master, text="⏹ Stop Recording", command=self.stop_recording, state="disabled")
        self.stop_button.pack(pady=5)

        # Progress Bar
        self.progress = ttk.Progressbar(master, length=250, maximum=DEFAULT_SAMPLE_SIZE, mode='determinate')
        self.progress.pack(pady=10)

        # Status
        self.status_label = tk.Label(master, text="Status: Idle", font=("Arial", 10), bg="#f5f5f5", fg="gray")
        self.status_label.pack()

        # Start Camera Feed
        self.start_camera_feed()

    def start_camera_feed(self):
        Thread(target=self._camera_feed, daemon=True).start()

    def _camera_feed(self):
        global camera_active
        while camera_active:
            ret, frame = cap.read()
            if not ret:
                break
            enhanced_frame = enhance_frame(frame)
            rgb = cv2.cvtColor(enhanced_frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)
            annotated = enhanced_frame.copy()
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(annotated, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            cv2.imshow("Gesture Recorder", annotated)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                camera_active = False
                break
        cv2.destroyAllWindows()

    def start_recording(self):
        global is_recording, sample_count, SAMPLE_SIZE, camera_active
        try:
            SAMPLE_SIZE = int(self.sample_size.get())
            if SAMPLE_SIZE <= 0:
                messagebox.showerror("Error", "Sample size must be a positive integer.")
                return
            self.progress['maximum'] = SAMPLE_SIZE
        except ValueError:
            messagebox.showerror("Error", "Invalid sample size.")
            return

        sample_count = 0
        is_recording = True
        camera_active = False # Stop the independent camera feed during recording

        self.status_label.config(text="Status: Recording...")
        self.start_button.config(state="disabled")
        self.stop_button.config(state="normal")
        self.combo.config(state="disabled")
        self.sample_entry.config(state="disabled")

        selected_gesture = self.selected_class.get()

        gesture_name = selected_gesture
        gesture_dir = os.path.join(DATASET_PATH, gesture_name)
        os.makedirs(gesture_dir, exist_ok=True)

        Thread(target=self._record_gesture, args=(gesture_dir,), daemon=True).start()

    def stop_recording(self):
        global is_recording, camera_active
        if messagebox.askyesno("Confirm", "Stop current recording?"):
            is_recording = False
            self.status_label.config(text="Status: Recording Stopped.")
            self.start_button.config(state="normal")
            self.stop_button.config(state="disabled")
            self.combo.config(state="readonly")
            self.sample_entry.config(state="normal")
            camera_active = True # Resume camera feed
            self.start_camera_feed()

    def _record_gesture(self, gesture_dir):
        global is_recording, sample_count, SAMPLE_SIZE, camera_active
        while is_recording and sample_count < SAMPLE_SIZE:
            frames = []
            for _ in range(SEQUENCE_LENGTH):
                ret, frame = cap.read()
                if not ret:
                    continue

                # Enhance frame for low illumination
                enhanced_frame = enhance_frame(frame)

                rgb = cv2.cvtColor(enhanced_frame, cv2.COLOR_BGR2RGB)
                results = hands.process(rgb)
                annotated = enhanced_frame.copy()

                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        mp_drawing.draw_landmarks(annotated, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                cv2.putText(annotated, f"Sample {sample_count + 1}/{SAMPLE_SIZE}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.imshow("Gesture Recorder", annotated)

                if results.multi_hand_landmarks:
                    landmarks = []
                    for lm in results.multi_hand_landmarks[0].landmark:
                        landmarks.extend([lm.x, lm.y, lm.z])
                    frames.append(landmarks)

                if cv2.waitKey(1) & 0xFF == ord('q') or not is_recording:
                    break

            if len(frames) == SEQUENCE_LENGTH:
                filename = datetime.now().strftime("%Y%m%d_%H%M%S") + ".npy"
                np.save(os.path.join(gesture_dir, filename), frames)
                sample_count += 1
                self.progress["value"] = sample_count
                self.status_label.config(text=f"Saved sample {sample_count}/{SAMPLE_SIZE}")

        is_recording = False
        self.status_label.config(text="Status: Done. Select another gesture to continue.")
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
        self.combo.config(state="readonly")
        self.sample_entry.config(state="normal")
        camera_active = True # Resume camera feed after recording
        self.start_camera_feed()


# Exit cleanly
def on_close():
    global camera_active
    camera_active = False
    cap.release()
    cv2.destroyAllWindows()
    root.destroy()

# Launch app
if __name__ == "__main__":
    root = tk.Tk()
    app = GestureApp(root)
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()