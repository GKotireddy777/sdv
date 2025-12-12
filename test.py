# import pandas as tf
# print(tf.__version__)

# import tkinter
# print(tkinter.TkVersion)

# import cv2
# import face_recognition
# import numpy as np
# import os
# import mysql.connector
# import tkinter as tk
# from tkinter import ttk, messagebox
# from PIL import Image, ImageTk
# import time
# from sklearn.svm import SVC
# import pickle

# # ==== Create Directories for Storage ====
# if not os.path.exists('images'):
#     os.makedirs('images')

# # ==== Database Settings ====
# DATABASE_TABLE_USERS = "users"
# DATABASE_TABLE_FACE_SAMPLES = "face_samples"
# COLUMN_USERS_ID = "id"
# COLUMN_USERS_NAME = "name"
# COLUMN_USERS_NATIONAL_ID = "national_id"
# COLUMN_SAMPLES_ID = "id"
# COLUMN_SAMPLES_USER_ID = "user_id"
# COLUMN_SAMPLES_NO = "sample_no"
# COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"
# COLUMN_SAMPLES_IMAGE_PATH = "image_path"

# # ==== Setup MySQL Connection ====
# def connect_to_mysql():
#     try:
#         return mysql.connector.connect(
#             host="localhost",
#             user="root",
#             password="abassakanni",
#             database="face_auth"
#         )
#     except mysql.connector.Error as err:
#         messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
#         return None

# # ==== Enhance frame for low illumination ====
# def enhance_face(frame):
#     img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
#     img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
#     enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
#     return enhanced_frame

# # ==== Save user details to MySQL and get ID ====
# def save_user_details_to_mysql(user_name, national_id):
#     connection = connect_to_mysql()
#     user_id = None
#     if connection:
#         cursor = connection.cursor()
#         try:
#             query = f"INSERT INTO {DATABASE_TABLE_USERS} ({COLUMN_USERS_NAME}, {COLUMN_USERS_NATIONAL_ID}) VALUES (%s, %s)"
#             cursor.execute(query, (user_name, national_id))
#             connection.commit()
#             user_id = cursor.lastrowid  # Get the auto-generated ID
#         except mysql.connector.Error as err:
#             messagebox.showerror("Database Error", f"Failed to save user details: {err}")
#         finally:
#             cursor.close()
#             connection.close()
#     return user_id

# # ==== GUI Class ====
# class FaceAuthGUI(tk.Tk):
#     def __init__(self):
#         super().__init__()
#         self.title("Face Registration (Capture Switch Mode)")
#         self.geometry("650x600")
#         self.resizable(False, False)

#         self.registration_mode = True
#         self.registering_name = ""
#         self.registering_national_id = ""
#         self.current_user_id = None
#         self.captured_count = 0
#         self.capturing_faces = False
#         self.capture_target = 100  # default 100

#         self.create_widgets()
#         self.init_camera()
#         self.update_frame()

#     def create_widgets(self):
#         self.camera_label = ttk.Label(self)
#         self.camera_label.pack(pady=5)

#         self.registration_frame = ttk.LabelFrame(self, text="User Registration")
#         self.registration_frame.pack(pady=5, padx=10, fill="x")

#         ttk.Label(self.registration_frame, text="Enter Name:").grid(row=0, column=0, padx=5, pady=5)
#         self.name_entry = ttk.Entry(self.registration_frame)
#         self.name_entry.grid(row=0, column=1, padx=5, pady=5)

#         ttk.Label(self.registration_frame, text="Enter National ID:").grid(row=1, column=0, padx=5, pady=5)
#         self.national_id_entry = ttk.Entry(self.registration_frame)
#         self.national_id_entry.grid(row=1, column=1, padx=5, pady=5)

#         ttk.Label(self.registration_frame, text="Select Images to Capture:").grid(row=2, column=0, padx=5, pady=5)
#         self.capture_target_var = tk.StringVar(value="100")
#         self.capture_options = ttk.Combobox(self.registration_frame, textvariable=self.capture_target_var, state="readonly")
#         self.capture_options['values'] = ("100", "200", "300", "500", "Custom")
#         self.capture_options.grid(row=2, column=1, padx=5, pady=5)
#         self.capture_options.bind("<<ComboboxSelected>>", self.capture_option_selected)

#         self.custom_capture_entry = ttk.Entry(self.registration_frame, state="disabled")
#         self.custom_capture_entry.grid(row=3, column=1, padx=5, pady=5)

#         self.capture_button = ttk.Button(self.registration_frame, text="Start Face Capture", command=self.start_capture)
#         self.capture_button.grid(row=4, column=0, columnspan=2, pady=5)

#         self.train_button = ttk.Button(self, text="Train", command=self.train_model)
#         self.train_button.pack(pady=5)

#         self.capture_count_label = ttk.Label(self, text=f"Captured Images: 0 / {self.capture_target}")
#         self.capture_count_label.pack(pady=5)

#         self.quit_button = ttk.Button(self, text="Quit", command=self.on_closing)
#         self.quit_button.pack(pady=5)

#     def capture_option_selected(self, event=None):
#         selected = self.capture_target_var.get()
#         if selected == "Custom":
#             self.custom_capture_entry.config(state="normal")
#         else:
#             self.custom_capture_entry.config(state="disabled")

#     def init_camera(self):
#         self.video_capture = cv2.VideoCapture(0)
#         if not self.video_capture.isOpened():
#             messagebox.showerror("Camera Error", "Could not open webcam.")
#             self.destroy()

#     def start_capture(self):
#         name = self.name_entry.get().strip()
#         national_id = self.national_id_entry.get().strip()
#         if name and national_id:
#             selected = self.capture_target_var.get()
#             if selected == "Custom":
#                 try:
#                     self.capture_target = int(self.custom_capture_entry.get())
#                     if self.capture_target <= 0:
#                         raise ValueError
#                 except ValueError:
#                     messagebox.showerror("Input Error", "Please enter a valid positive integer for custom capture target.")
#                     return
#             else:
#                 self.capture_target = int(selected)

#             self.registration_mode = True
#             self.registering_name = name
#             self.registering_national_id = national_id
#             self.captured_count = 0
#             self.update_capture_count()
#             self.current_user_id = save_user_details_to_mysql(name, national_id)
#             if self.current_user_id:
#                 self.capturing_faces = True
#                 messagebox.showinfo("Registration", f"Capturing started for '{name}' (ID: {national_id}).")
#             else:
#                 messagebox.showerror("Database Error", "Failed to get User ID. Aborting registration.")
#         else:
#             messagebox.showerror("Input Error", "Please enter both Name and National ID.")

#     def update_capture_count(self):
#         self.capture_count_label.config(text=f"Captured Images: {self.captured_count} / {self.capture_target}")

#     def save_face_data_to_mysql(self, user_id, encoding, image_path):
#         connection = connect_to_mysql()
#         if connection:
#             cursor = connection.cursor()
#             encoding_bytes = np.array(encoding, dtype=np.float64).tobytes()
#             sample_no = self.captured_count + 1
#             try:
#                 query = f"INSERT INTO {DATABASE_TABLE_FACE_SAMPLES} ({COLUMN_SAMPLES_USER_ID}, {COLUMN_SAMPLES_NO}, {COLUMN_SAMPLES_FACE_ENCODING}, {COLUMN_SAMPLES_IMAGE_PATH}) VALUES (%s, %s, %s, %s)"
#                 cursor.execute(query, (user_id, sample_no, encoding_bytes, image_path))
#                 connection.commit()
#                 return True
#             except mysql.connector.Error as err:
#                 messagebox.showerror("Database Error", f"Failed to save face data to MySQL: {err}")
#                 return False
#             finally:
#                 cursor.close()
#                 connection.close()
#         return False

#     def update_frame(self):
#         ret, frame = self.video_capture.read()
#         if not ret:
#             self.after(10, self.update_frame)
#             return

#         frame = cv2.flip(frame, 1)
#         small_frame = cv2.resize(frame, (320, 240))  # Smaller frame for faster processing
#         enhanced_frame = enhance_face(small_frame)
#         rgb_small_frame = cv2.cvtColor(enhanced_frame, cv2.COLOR_BGR2RGB)

#         if self.capturing_faces:
#             face_locations = face_recognition.face_locations(rgb_small_frame)
#             face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

#             for (top, right, bottom, left), encoding in zip(face_locations, face_encodings):
#                 top *= 2
#                 right *= 2
#                 bottom *= 2
#                 left *= 2

#                 cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

#                 image_filename = f"{self.current_user_id}_{self.registering_name.replace(' ', '_')}_{self.captured_count + 1}.jpg"
#                 image_path = os.path.join("images", image_filename)

#                 face_crop = frame[top:bottom, left:right]

#                 try:
#                     cv2.imwrite(image_path, face_crop)
#                     self.save_face_data_to_mysql(self.current_user_id, encoding, image_path)
#                     self.captured_count += 1
#                     self.update_capture_count()
#                     time.sleep(0.05)  # small pause to avoid camera overload
#                 except Exception as e:
#                     print(f"Error saving image or DB: {e}")

#                 if self.captured_count >= self.capture_target:
#                     self.capturing_faces = False
#                     messagebox.showinfo("Done", f"Captured {self.capture_target} face samples successfully.")
#                     break

#         img = Image.fromarray(rgb_small_frame)
#         imgtk = ImageTk.PhotoImage(image=img)
#         self.camera_label.imgtk = imgtk
#         self.camera_label.configure(image=imgtk)

#         self.after(10, self.update_frame)

#     def train_model(self):
#         # Load face samples from database for training
#         connection = connect_to_mysql()
#         if connection:
#             cursor = connection.cursor()
#             try:
#                 query = f"SELECT {COLUMN_SAMPLES_USER_ID}, {COLUMN_SAMPLES_FACE_ENCODING} FROM {DATABASE_TABLE_FACE_SAMPLES}"
#                 cursor.execute(query)
#                 rows = cursor.fetchall()
                
#                 if not rows:
#                     messagebox.showerror("Training Error", "No face samples found to train the model.")
#                     return

#                 X_train = []  # List to store face encodings
#                 y_train = []  # List to store corresponding user IDs

#                 for row in rows:
#                     user_id, encoding_bytes = row
#                     encoding = np.frombuffer(encoding_bytes, dtype=np.float64)  # Convert bytes back to np array
#                     X_train.append(encoding)
#                     y_train.append(user_id)

#                 # Convert lists to numpy arrays
#                 X_train = np.array(X_train)
#                 y_train = np.array(y_train)

#                 # Train a Support Vector Classifier (SVC) on the face encodings
#                 clf = SVC(kernel='linear', probability=True)
#                 clf.fit(X_train, y_train)

#                 # Save the trained model to a file using pickle
#                 with open("face_recognition_model.pkl", "wb") as model_file:
#                     pickle.dump(clf, model_file)

#                 messagebox.showinfo("Training Success", "Model trained successfully!")

#             except mysql.connector.Error as err:
#                 messagebox.showerror("Database Error", f"Failed to load face samples: {err}")
#             except Exception as e:
#                 messagebox.showerror("Training Error", f"An error occurred during training: {e}")
#             finally:
#                 cursor.close()
#                 connection.close()
            
#     def on_closing(self):
#         if messagebox.askokcancel("Quit", "Do you want to quit?"):
#             if self.video_capture.isOpened():
#                 self.video_capture.release()
#             cv2.destroyAllWindows()
#             self.destroy()

# if __name__ == "__main__":
#     app = FaceAuthGUI()
#     app.protocol("WM_DELETE_WINDOW", app.on_closing)
#     app.mainloop()



# # -*- coding: utf-8 -*-
# import csv
# import copy
# import argparse
# import itertools
# import math
# from collections import Counter
# from collections import deque

# import cv2 as cv
# import numpy as np
# import mediapipe as mp
# import pycaw.pycaw as pycaw
# from comtypes import CLSCTX_ALL

# from utils import CvFpsCalc
# from model import KeyPointClassifier
# from model import PointHistoryClassifier


# def get_args():
#     parser = argparse.ArgumentParser()

#     parser.add_argument("--device", type=int, default=0)
#     parser.add_argument("--width", help='cap width', type=int, default=960)
#     parser.add_argument("--height", help='cap height', type=int, default=540)

#     parser.add_argument('--use_static_image_mode', action='store_true')
#     parser.add_argument("--min_detection_confidence",
#                         help='min_detection_confidence',
#                         type=float,
#                         default=0.7)
#     parser.add_argument("--min_tracking_confidence",
#                         help='min_tracking_confidence',
#                         type=int,
#                         default=0.5)

#     args = parser.parse_args()

#     return args


# def main():
#     args = get_args()

#     cap_device = args.device
#     cap_width = args.width
#     cap_height = args.height

#     use_static_image_mode = args.use_static_image_mode
#     min_detection_confidence = args.min_detection_confidence
#     min_tracking_confidence = args.min_tracking_confidence

#     use_brect = True

#     cap = cv.VideoCapture(cap_device)
#     cap.set(cv.CAP_PROP_FRAME_WIDTH, cap_width)
#     cap.set(cv.CAP_PROP_FRAME_HEIGHT, cap_height)

#     mp_hands = mp.solutions.hands
#     hands = mp_hands.Hands(
#         static_image_mode=use_static_image_mode,
#         max_num_hands=1,  # Only track one hand for volume control
#         min_detection_confidence=min_detection_confidence,
#         min_tracking_confidence=min_tracking_confidence,
#     )

#     keypoint_classifier = KeyPointClassifier()
#     point_history_classifier = PointHistoryClassifier()

#     with open('model/keypoint_classifier/keypoint_classifier_label.csv',
#               encoding='utf-8-sig') as f:
#         keypoint_classifier_labels = csv.reader(f)
#         keypoint_classifier_labels = [
#             row[0] for row in keypoint_classifier_labels
#         ]

#     cvFpsCalc = CvFpsCalc(buffer_len=10)

#     # Volume Control Initialization
#     devices = pycaw.AudioUtilities.GetSpeakers()
#     interface = devices.Activate(
#         pycaw.IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
#     volume = interface.QueryInterface(pycaw.IAudioEndpointVolume)
#     volume_range = volume.GetVolumeRange()
#     min_vol, max_vol = volume_range[0], volume_range[1]
    
#     # Volume variables
#     vol = 0
#     vol_bar = 400
#     vol_per = 0
#     volume_locked = False

#     while True:
#         fps = cvFpsCalc.get()

#         key = cv.waitKey(10)
#         if key & 0xFF == ord('q'):
#             break

#         ret, image = cap.read()
#         if not ret:
#             break
#         image = cv.flip(image, 1)
#         debug_image = copy.deepcopy(image)

#         image = cv.cvtColor(image, cv.COLOR_BGR2RGB)

#         image.flags.writeable = False
#         results = hands.process(image)
#         image.flags.writeable = True

#         if results.multi_hand_landmarks:
#             for hand_landmarks in results.multi_hand_landmarks:
#                 # Get landmark positions
#                 landmark_list = calc_landmark_list(debug_image, hand_landmarks)
#                 if len(landmark_list) == 0:
#                     continue

#                 # Get thumb (4) and index (8) positions
#                 thumb_tip = landmark_list[4]
#                 index_tip = landmark_list[8]
                
#                 # Calculate distance between thumb and index finger
#                 length = math.hypot(index_tip[0]-thumb_tip[0], index_tip[1]-thumb_tip[1])
                
#                 # Convert distance to volume level
#                 vol = np.interp(length, [30, 250], [0.0, 1.0])
#                 vol_bar = np.interp(length, [30, 250], [400, 150])
#                 vol_per = np.interp(length, [30, 250], [0, 100])
                
#                 # Check for lock gesture (raised index finger)
#                 index_finger_raised = (landmark_list[8][1] < landmark_list[6][1])  # Tip higher than PIP joint
#                 middle_finger_down = (landmark_list[12][1] > landmark_list[10][1])  # Tip lower than PIP joint
                
#                 if index_finger_raised and middle_finger_down:
#                     if not volume_locked:  # Only set once
#                         locked_volume = vol  # Store current volume when locked
#                     volume_locked = True
#                 else:
#                     volume_locked = False
                
#                 # Apply volume if not locked
#                 if not volume_locked:
#                     volume.SetMasterVolumeLevelScalar(vol, None)
#                 else:
#                     volume.SetMasterVolumeLevelScalar(locked_volume, None)
#                     vol_per = int(locked_volume * 100)
#                     vol_bar = int((1 - locked_volume) * 250 + 150)

#                 # Draw landmarks
#                 cv.circle(debug_image, (thumb_tip[0], thumb_tip[1]), 15, (255, 0, 255), cv.FILLED)
#                 cv.circle(debug_image, (index_tip[0], index_tip[1]), 15, (255, 0, 255), cv.FILLED)
#                 cv.line(debug_image, (thumb_tip[0], thumb_tip[1]), 
#                         (index_tip[0], index_tip[1]), (255, 0, 255), 3)

#         # Draw volume bar and status
#         cv.rectangle(debug_image, (50, 150), (85, 400), (255, 0, 0), 3)
#         cv.rectangle(debug_image, (50, int(vol_bar)), (85, 400), (255, 0, 0), cv.FILLED)
#         cv.putText(debug_image, f'{int(vol_per)}%', (40, 450), 
#                   cv.FONT_HERSHEY_COMPLEX, 1, (255, 0, 0), 2)
        
#         # Display lock status
#         status_text = "LOCKED" if volume_locked else "FREE"
#         status_color = (0, 255, 0) if volume_locked else (0, 0, 255)
#         cv.putText(debug_image, f"Volume: {status_text}", (10, 70), 
#                   cv.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)

#         # Display FPS
#         cv.putText(debug_image, f"FPS: {int(fps)}", (10, 30), 
#                   cv.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)

#         cv.imshow('Hand Gesture Volume Control', debug_image)

#     cap.release()
#     cv.destroyAllWindows()


# def select_mode(key, mode):
#     number = -1
#     if 48 <= key <= 57:  # 0 ~ 9
#         number = key - 48
#     if key == 110:  # n
#         mode = 0
#     if key == 107:  # k
#         mode = 1
#     if key == 104:  # h
#         mode = 2
#     return number, mode


# def calc_bounding_rect(image, landmarks):
#     image_width, image_height = image.shape[1], image.shape[0]

#     landmark_array = np.empty((0, 2), int)

#     for _, landmark in enumerate(landmarks.landmark):
#         landmark_x = min(int(landmark.x * image_width), image_width - 1)
#         landmark_y = min(int(landmark.y * image_height), image_height - 1)

#         landmark_point = [np.array((landmark_x, landmark_y))]

#         landmark_array = np.append(landmark_array, landmark_point, axis=0)

#     x, y, w, h = cv.boundingRect(landmark_array)

#     return [x, y, x + w, y + h]


# def calc_landmark_list(image, landmarks):
#     image_width, image_height = image.shape[1], image.shape[0]

#     landmark_point = []

#     for _, landmark in enumerate(landmarks.landmark):
#         landmark_x = min(int(landmark.x * image_width), image_width - 1)
#         landmark_y = min(int(landmark.y * image_height), image_height - 1)

#         landmark_point.append([landmark_x, landmark_y])

#     return landmark_point


# def pre_process_landmark(landmark_list):
#     temp_landmark_list = copy.deepcopy(landmark_list)

#     base_x, base_y = 0, 0
#     for index, landmark_point in enumerate(temp_landmark_list):
#         if index == 0:
#             base_x, base_y = landmark_point[0], landmark_point[1]

#         temp_landmark_list[index][0] = temp_landmark_list[index][0] - base_x
#         temp_landmark_list[index][1] = temp_landmark_list[index][1] - base_y

#     temp_landmark_list = list(
#         itertools.chain.from_iterable(temp_landmark_list))

#     max_value = max(list(map(abs, temp_landmark_list)))

#     def normalize_(n):
#         return n / max_value

#     temp_landmark_list = list(map(normalize_, temp_landmark_list))

#     return temp_landmark_list


# def pre_process_point_history(image, point_history):
#     image_width, image_height = image.shape[1], image.shape[0]

#     temp_point_history = copy.deepcopy(point_history)

#     base_x, base_y = 0, 0
#     for index, point in enumerate(temp_point_history):
#         if index == 0:
#             base_x, base_y = point[0], point[1]

#         temp_point_history[index][0] = (temp_point_history[index][0] -
#                                          base_x) / image_width
#         temp_point_history[index][1] = (temp_point_history[index][1] -
#                                          base_y) / image_height

#     temp_point_history = list(
#         itertools.chain.from_iterable(temp_point_history))

#     return temp_point_history


# def logging_csv(number, mode, landmark_list, point_history_list):
#     if mode == 0:
#         pass
#     if mode == 1 and (0 <= number <= 9):
#         csv_path = 'model/keypoint_classifier/keypoint.csv'
#         with open(csv_path, 'a', newline="") as f:
#             writer = csv.writer(f)
#             writer.writerow([number, *landmark_list])
#     if mode == 2 and (0 <= number <= 9):
#         csv_path = 'model/point_history_classifier/point_history.csv'
#         with open(csv_path, 'a', newline="") as f:
#             writer = csv.writer(f)
#             writer.writerow([number, *point_history_list])
#     return


# def draw_landmarks(image, landmark_point):
#     if len(landmark_point) > 0:
#         # Thumb
#         cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[3]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[3]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[3]), tuple(landmark_point[4]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[3]), tuple(landmark_point[4]),
#                 (255, 255, 255), 2)

#         # Index finger
#         cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[6]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[6]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[6]), tuple(landmark_point[7]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[6]), tuple(landmark_point[7]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[7]), tuple(landmark_point[8]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[7]), tuple(landmark_point[8]),
#                 (255, 255, 255), 2)

#         # Middle finger
#         cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[10]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[10]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[10]), tuple(landmark_point[11]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[10]), tuple(landmark_point[11]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[11]), tuple(landmark_point[12]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[11]), tuple(landmark_point[12]),
#                 (255, 255, 255), 2)

#         # Ring finger
#         cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[14]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[14]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[14]), tuple(landmark_point[15]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[14]), tuple(landmark_point[15]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[15]), tuple(landmark_point[16]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[15]), tuple(landmark_point[16]),
#                 (255, 255, 255), 2)

#         # Little finger
#         cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[18]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[18]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[18]), tuple(landmark_point[19]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[18]), tuple(landmark_point[19]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[19]), tuple(landmark_point[20]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[19]), tuple(landmark_point[20]),
#                 (255, 255, 255), 2)

#         # Palm
#         cv.line(image, tuple(landmark_point[0]), tuple(landmark_point[1]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[0]), tuple(landmark_point[1]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[1]), tuple(landmark_point[2]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[1]), tuple(landmark_point[2]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[5]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[5]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[9]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[9]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[13]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[13]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[17]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[17]),
#                 (255, 255, 255), 2)
#         cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[0]),
#                 (0, 0, 0), 6)
#         cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[0]),
#                 (255, 255, 255), 2)

#         # Key points
#         for index, landmark in enumerate(landmark_point):
#             if index == 0:  # Wrist
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 1:  # Thumb: CMC
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 2:  # Thumb: MCP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 3:  # Thumb: IP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 4:  # Thumb: TIP
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
#             if index == 5:  # Index finger: MCP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 6:  # Index finger: PIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 7:  # Index finger: DIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 8:  # Index finger: TIP
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
#             if index == 9:  # Middle finger: MCP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 10:  # Middle finger: PIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 11:  # Middle finger: DIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 12:  # Middle finger: TIP
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
#             if index == 13:  # Ring finger: MCP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 14:  # Ring finger: PIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 15:  # Ring finger: DIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 16:  # Ring finger: TIP
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
#             if index == 17:  # Little finger: MCP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 18:  # Little finger: PIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 19:  # Little finger: DIP
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
#             if index == 20:  # Little finger: TIP
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
#                           -1)
#                 cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)

#     return image


# def draw_bounding_rect(use_brect, image, brect):
#     if use_brect:
#         cv.rectangle(image, (brect[0], brect[1]), (brect[2], brect[3]),
#                      (0, 0, 0), 1)
#     return image


# def draw_info_text(image, brect, handedness, hand_sign_text,
#                     finger_gesture_text):
#     cv.rectangle(image, (brect[0], brect[1]), (brect[2], brect[1] - 22),
#                  (0, 0, 0), -1)

#     info_text = handedness.classification[0].label[0:]
#     if hand_sign_text != "":
#         info_text = info_text + ':' + hand_sign_text
#     cv.putText(image, info_text, (brect[0] + 5, brect[1] - 4),
#                cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv.LINE_AA)

#     if finger_gesture_text != "":
#         cv.putText(image, "Gesture:" + finger_gesture_text, (10, 90),
#                    cv.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 4, cv.LINE_AA)
#         cv.putText(image, "Gesture:" + finger_gesture_text, (10, 90),
#                    cv.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2,
#                    cv.LINE_AA)

#     return image


# def draw_point_history(image, point_history):
#     for index, point in enumerate(point_history):
#         if point[0] != 0 and point[1] != 0:
#             cv.circle(image, (point[0], point[1]), 1 + int(index / 2),
#                       (152, 251, 152), 2)
#     return image


# def draw_info(image, fps, mode, number):
#     cv.putText(image, "FPS:" + str(fps), (10, 30), cv.FONT_HERSHEY_SIMPLEX,
#                1.0, (0, 0, 0), 4, cv.LINE_AA)
#     cv.putText(image, "FPS:" + str(fps), (10, 30), cv.FONT_HERSHEY_SIMPLEX,
#                1.0, (255, 255, 255), 2, cv.LINE_AA)

#     mode_string = ['Logging Key Point', 'Logging Point History']
#     if 1 <= mode <= 2:
#         cv.putText(image, "MODE:" + mode_string[mode - 1], (10, 120),
#                    cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1,
#                    cv.LINE_AA)
#         if 0 <= number <= 9:
#             cv.putText(image, "NUM:" + str(number), (10, 140),
#                        cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1,
#                        cv.LINE_AA)
#     return image


# if __name__ == '__main__':
#     main()


import os
import cv2
import face_recognition
import numpy as np
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
import threading
import smtplib
from email.mime.text import MIMEText
import pyttsx3
import winsound
import can
from gesture_recognizer import GestureRecognizer
import random
import string
from datetime import datetime, timedelta

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '0'  # Show all TensorFlow messages

# ==== Configuration ====
AUTHENTICATION_THRESHOLD = 0.3
UNAUTHORIZED_DETECTION_INTERVAL = 5
NO_AUTHORIZED_FACE_INTERVAL = 10
ALERT_COOLDOWN = 60
THEFT_DETECTION_ENABLED = True
ENGINE_TRIGGER_ENABLED = True
AUTHORIZATION_DELAY = 5
DISPLAY_AUTHORIZATION_TEXT = True
UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"
OTP_LENGTH = 6
OTP_VALID_MINUTES = 5
DEFAULT_TEMP_AUTH_DURATION_HOURS = 24
MIN_TEMP_AUTH_MINUTES = 15  # Minimum 15 minute authorization
MAX_TEMP_AUTH_DAYS = 7      # Maximum 7 days authorization

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_EMAIL = "email"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

last_alert_time = 0
engine_started = False
unauthorized_alarm_active = False

# ==== Setup MySQL Connection ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
        return None

def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql():
    known_encodings = []
    known_names_auth = []
    known_emails = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} 
                            FROM {DATABASE_TABLE_USERS} u 
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
                            ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
            cursor.execute(query)
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                email = row[1]
                encoding_bytes = row[2]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
                known_emails.append(email)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails

class VehicleControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.connected = False
        self.engine_running = False
        self.vehicle_speed = 0  # km/h
        
    def connect(self):
        """Connect to vehicle systems"""
        try:
            if self.simulation_mode:
                print("[SIM] Connected to vehicle systems")
            else:
                pass
            self.connected = True
            return True
        except Exception as e:
            print(f"Connection failed: {str(e)}")
            return False
    
    def stop_engine(self):
        """Graceful engine stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] Stopping engine gracefully")
                if self.vehicle_speed > 0:
                    print("[SIM] First slowing down vehicle...")
                    self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Engine stop failed: {str(e)}")
            return False
    
    def emergency_stop(self):
        """Immediate safety stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] EMERGENCY STOP ACTIVATED")
                print("[SIM] Engaging parking brake")
                self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Emergency stop failed: {str(e)}")
            return False
    
    def get_status(self):
        """Return vehicle status"""
        return {
            'connected': self.connected,
            'engine_running': self.engine_running,
            'speed': self.vehicle_speed,
            'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
        }


# class SDVFaceAuthGUI(tk.Tk):
#     def __init__(self, simulation_mode=True):
#         super().__init__()
#         self.title("SDV Continuous Face Authentication")
#         self.geometry("700x700")  # Increased size for new controls
#         self.resizable(False, False)
#         self.gesture_recognizer = GestureRecognizer()
#         self.gesture_actions = {
#             "volume_up": self.increase_volume,
#             "volume_down": self.decrease_volume,
#             "zoom_in": self.zoom_in,
#             "zoom_out": self.zoom_out
#         }
        
#         # Voice Engine Initialization
#         self.engine = pyttsx3.init()
#         self.voices = self.engine.getProperty('voices')
        
#         # Set female voice if available
#         female_voice_id = None
#         for voice in self.voices:
#             if hasattr(voice, 'gender') and voice.gender == 'female':
#                 female_voice_id = voice.id
#                 break
#             elif 'female' in voice.name.lower():
#                 female_voice_id = voice.id
#                 break
        
#         if female_voice_id:
#             self.engine.setProperty('voice', female_voice_id)

#         # Face Recognition Initialization
#         self.known_encodings, self.known_names, self.known_emails = load_authorized_encodings_from_mysql()
#         self.AUTHORIZED_NAMES = set(self.known_names)
        
#         # State Variables
#         self.authorized_present = False
#         self.unauthorized_detected = False
#         self.last_unauthorized_check = time.time()
#         self.last_no_authorized_check = time.time()
#         self.engine_started = False
#         self.authorization_start_time = 0
#         self.unauthorized_alarm_active = False
#         self.authorization_announced = False
#         self.unauthorized_detection_count = 0
#         self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
#         self.last_face_detection_time = time.time()
#         self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
#         self.last_unauthorized_alert_time = 0
#         self.ALERT_COOLDOWN = 300
        
#         # OTP System Variables
#         self.current_otp = None
#         self.otp_expiry = None
#         self.temp_authorized = False
#         self.temp_authorized_name = "Temporary Driver"
        
#         # New Vehicle Control Variables
#         self.simulation_mode = simulation_mode
#         self.vehicle_connected = False
#         self.vehicle_stop_timer = None
#         self.EMERGENCY_STOP_DELAY = 180  # 3 minutes in seconds
        
#         # Initialize Systems
#         try:
#             if self.simulation_mode:
#                 print("[SIM] Vehicle control system initialized")
#             else:
#                 pass
#             self.vehicle_connected = True
#         except Exception as e:
#             print(f"Vehicle control init failed: {str(e)}")
#             self.vehicle_connected = False

#         # Initialize Camera
#         self.cap = cv2.VideoCapture(0)
#         self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

#         # Create UI
#         self.create_widgets()
#         self.create_otp_widgets()
#         self.update_frame()

#     def create_widgets(self):
#         # Original Widgets
#         self.camera_label = ttk.Label(self)
#         self.camera_label.pack(pady=10)

#         self.status_label = ttk.Label(self, text="System Initialized. Waiting for authorized person.")
#         self.status_label.pack(pady=10)

#         self.alert_indicator = ttk.Label(self, text="", font=("Arial", 16, "bold"))
#         self.alert_indicator.pack(pady=10)
        
#         # New Vehicle Status Display
#         self.vehicle_status_label = ttk.Label(self, text="Vehicle Status: Disconnected", font=('Arial', 10))
#         self.vehicle_status_label.pack(pady=5)
        
#         # Emergency Stop Button
#         self.emergency_btn = ttk.Button(
#             self, 
#             text="EMERGENCY STOP", 
#             command=self.emergency_stop,
#             style='Emergency.TButton'
#         )
#         self.emergency_btn.pack(pady=10)
        
#         # Configure Button Style
#         style = ttk.Style()
#         style.configure('Emergency.TButton', foreground='white', background='red', font=('Arial', 12, 'bold'))

#     def create_otp_widgets(self):
#         """Create OTP management controls"""
#         # OTP Frame
#         self.otp_frame = ttk.LabelFrame(self, text="Temporary Authorization", padding=10)
#         self.otp_frame.pack(pady=10, fill=tk.X)
        
#         # Duration Selection
#         self.duration_frame = ttk.Frame(self.otp_frame)
#         self.duration_frame.pack(pady=5)
        
#         self.duration_label = ttk.Label(self.duration_frame, text="Authorization Duration:")
#         self.duration_label.pack(side=tk.LEFT)
        
#         self.duration_var = tk.StringVar(value=str(DEFAULT_TEMP_AUTH_DURATION_HOURS))
#         self.duration_entry = ttk.Entry(self.duration_frame, width=5, textvariable=self.duration_var)
#         self.duration_entry.pack(side=tk.LEFT, padx=5)
        
#         self.duration_unit = ttk.Label(self.duration_frame, text="hours (1-168)")
#         self.duration_unit.pack(side=tk.LEFT)
        
#         # Generate OTP Button
#         self.generate_btn = ttk.Button(
#             self.otp_frame,
#             text="Generate Temporary Access Code",
#             command=self.generate_otp
#         )
#         self.generate_btn.pack(pady=5)
        
#         # OTP Entry for temporary users
#         self.otp_label = ttk.Label(self.otp_frame, text="Enter Access Code:")
#         self.otp_label.pack(pady=5)
        
#         self.otp_entry = ttk.Entry(self.otp_frame, width=10)
#         self.otp_entry.pack(pady=5)
        
#         self.verify_btn = ttk.Button(
#             self.otp_frame,
#             text="Verify Code",
#             command=self.verify_otp
#         )
#         self.verify_btn.pack(pady=5)
        
#         # OTP Status Display
#         self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
#         self.otp_status.pack(pady=5)

#     def generate_otp(self):
#         """Generate and send OTP to owner's email with custom duration"""
#         if not self.known_emails:
#             messagebox.showerror("Error", "No registered email found for owner")
#             return
            
#         try:
#             duration_hours = float(self.duration_var.get())
#             if duration_hours < MIN_TEMP_AUTH_MINUTES/60:
#                 messagebox.showerror("Error", f"Minimum duration is {MIN_TEMP_AUTH_MINUTES} minutes")
#                 return
#             if duration_hours > MAX_TEMP_AUTH_DAYS*24:
#                 messagebox.showerror("Error", f"Maximum duration is {MAX_TEMP_AUTH_DAYS} days")
#                 return
#         except ValueError:
#             messagebox.showerror("Error", "Please enter a valid number for duration")
#             return
        
#         # Generate random OTP
#         self.current_otp = ''.join(random.choices(string.digits, k=OTP_LENGTH))
#         duration_minutes = int(duration_hours * 60)
#         self.otp_expiry = datetime.now() + timedelta(minutes=duration_minutes)
        
#         # Send email
#         owner_email = self.known_emails[0]
#         subject = "Your SDV Temporary Access Code"
#         body = f"""Your temporary access code is: {self.current_otp}
        
#     This code grants vehicle access for {duration_hours:.1f} hours (until {self.otp_expiry.strftime('%Y-%m-%d %H:%M:%S')}).

#     Share this code with the person you want to grant temporary access to your vehicle."""
        
#         try:
#             msg = MIMEText(body)
#             msg['Subject'] = subject
#             msg['From'] = SENDER_EMAIL
#             msg['To'] = owner_email

#             with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
#                 server.login(SENDER_EMAIL, SENDER_PASSWORD)
#                 server.sendmail(SENDER_EMAIL, [owner_email], msg.as_string())
                
#             self.otp_status.config(
#                 text=f"Access code sent to {owner_email}. Valid for {duration_hours:.1f} hours",
#                 foreground="green"
#             )
#             messagebox.showinfo("Code Generated", 
#                             f"Temporary access code sent to your email. Valid for {duration_hours:.1f} hours.")
            
#         except Exception as e:
#             messagebox.showerror("Error", f"Failed to send email: {e}")
#             self.current_otp = None
#             self.otp_expiry = None

#     def verify_otp(self):
#         """Verify entered OTP for temporary access"""
#         entered_otp = self.otp_entry.get().strip()
        
#         if not entered_otp:
#             messagebox.showerror("Error", "Please enter an access code")
#             return
            
#         if not self.current_otp or datetime.now() > self.otp_expiry:
#             messagebox.showerror("Error", "No valid code exists or code has expired")
#             self.otp_status.config(text="Code expired", foreground="red")
#             return
            
#         if entered_otp == self.current_otp:
#             # Grant temporary authorization
#             self.temp_authorized = True
#             remaining_time = self.otp_expiry - datetime.now()
#             hours = remaining_time.total_seconds() / 3600
            
#             # Update status
#             self.otp_status.config(
#                 text=f"Temporary Access Granted - Valid for {hours:.1f} hours", 
#                 foreground="green"
#             )
#             self.status_label.config(text="Temporary Access Authorized! You can now start the car.")
#             self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
#             # Announce
#             self.engine.say(f"Temporary access authorized for {hours:.1f} hours. You can now start the car.")
#             self.engine.runAndWait()
            
#             # Set expiration timer (convert hours to milliseconds)
#             self.after(int(hours * 3600 * 1000), self.revoke_temp_access)
            
#             messagebox.showinfo("Success", f"Access granted for {hours:.1f} hours")
#         else:
#             messagebox.showerror("Error", "Invalid access code")
#             self.otp_status.config(text="Invalid code", foreground="red")
            
#     def revoke_temp_access(self):
#         """Revoke temporary access after expiration"""
#         if self.temp_authorized:
#             self.temp_authorized = False
#             self.AUTHORIZED_NAMES.discard(self.temp_authorized_name)
#             self.current_otp = None
#             self.otp_expiry = None
            
#             self.otp_status.config(text="Temporary access expired", foreground="red")
            
#             if not self.authorized_present:
#                 self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
#                 self.alert_indicator.config(text="", foreground="")
                
#                 # Stop engine if running
#                 if self.engine_started:
#                     self.emergency_stop()
                    
#                 self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
#                 self.engine.runAndWait()

#     def send_alert_email(self, subject, body):
#         global last_alert_time
#         current_time = time.time()
        
#         if not EMAIL_ENABLED:
#             return
            
#         if current_time - last_alert_time <= ALERT_COOLDOWN:
#             return
            
#         if not self.known_emails:
#             print("No registered emails found for alerts")
#             return

#         try:
#             msg = MIMEText(body)
#             msg['Subject'] = subject
#             msg['From'] = SENDER_EMAIL
#             msg['To'] = self.known_emails[0]  # Send to first registered user

#             with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
#                 server.login(SENDER_EMAIL, SENDER_PASSWORD)
#                 server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
#             print(f"Alert email sent to {msg['To']}")
#             last_alert_time = current_time
#         except Exception as e:
#             print(f"Error sending email: {e}")
            
#     def enable_gesture_control(self):
#         """Enable gesture control after authorization"""
#         self.gesture_recognizer.enable_volume_control(True)
#         print("Gesture control enabled")

#     def disable_gesture_control(self):
#         """Disable gesture control"""
#         self.gesture_recognizer.enable_volume_control(False)
#         print("Gesture control disabled")

#     def increase_volume(self):
#         """Handle volume up gesture"""
#         if self.engine_started:
#             print("Volume increased (thumb_up gesture detected)")
#             self.status_label.config(text="Volume increased")
#             self.engine.say("Volume increased")
#             self.engine.runAndWait()

#     def decrease_volume(self):
#         """Handle volume down gesture"""
#         if self.engine_started:
#             print("Volume decreased (thumb_down gesture detected)")
#             self.status_label.config(text="Volume decreased")
#             self.engine.say("Volume decreased")
#             self.engine.runAndWait() 
    
#     def zoom_in(self):
#         """Handle zoom in gesture"""
#         if self.engine_started:
#             print("Zoom in gesture detected")
#             self.status_label.config(text="Zooming in")
#             self.engine.say("Zooming in")
#             self.engine.runAndWait()

#     def zoom_out(self):
#         """Handle zoom out gesture"""
#         if self.engine_started:
#             print("Zoom out gesture detected")
#             self.status_label.config(text="Zooming out")
#             self.engine.say("Zooming out")
#             self.engine.runAndWait()       

#     def trigger_engine_start(self):
#         global engine_started
#         if ENGINE_TRIGGER_ENABLED and not engine_started:
#             if DISPLAY_AUTHORIZATION_TEXT:
#                 self.status_label.config(text="User Authorized! You can now start the car.")
#                 self.alert_indicator.config(text="AUTHORIZED", foreground="green")
            
#             self.engine.say("User Authorized! You can now start the car.")
#             self.engine.runAndWait()
#             engine_started = True
#             self.engine_started = True
            
#             # Enable gesture control
#             self.enable_gesture_control()
            
#             # Update vehicle status
#             if self.simulation_mode:
#                 print("[SIM] Vehicle engine started")
#             else:
#                 pass

#     def play_unauthorized_alarm(self):
#         global unauthorized_alarm_active
#         if not unauthorized_alarm_active:
#             try:
#                 winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
#                 unauthorized_alarm_active = True
#                 threading.Timer(5, self.stop_unauthorized_alarm).start()
#             except Exception as e:
#                 print(f"Error playing sound: {e}")

#     def stop_unauthorized_alarm(self):
#         global unauthorized_alarm_active
#         if unauthorized_alarm_active:
#             winsound.PlaySound(None, winsound.SND_PURGE)
#             unauthorized_alarm_active = False

#     def emergency_stop(self):
#         """Immediately stop the vehicle"""
#         if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
#             self.after_cancel(self.vehicle_stop_timer)
#             self.vehicle_stop_timer = None

#         if self.simulation_mode:
#             print("[SIM] EMERGENCY STOP ACTIVATED")
#         else:
#             pass
            
#         self.engine_started = False
#         self.disable_gesture_control()  # Disable gesture control
#         self.status_label.config(text="EMERGENCY STOP ACTIVATED!")
#         self.alert_indicator.config(text="STOPPED", foreground="red")
#         self.play_unauthorized_alarm()
        
#         self.send_alert_email(
#             "SDV Emergency Stop Activated",
#             f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
#         )

#     def stop_vehicle(self):
#         """Stop the vehicle after detection threshold"""
#         self.vehicle_stop_timer = None  # Reset the timer identifier

#         if self.simulation_mode:
#             print("[SIM] Stopping vehicle due to unauthorized access")
#         else:
#             pass
            
#         self.engine_started = False
#         self.disable_gesture_control()  # Disable gesture control
#         self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
#         self.alert_indicator.config(text="STOPPED", foreground="red")
        
#         self.send_alert_email(
#             "SDV Vehicle Stopped",
#             f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
#         )

#     def update_frame(self):
#         ret, frame = self.cap.read()
#         if not ret:
#             print("[ERROR] Failed to grab frame")
#             self.after(30, self.update_frame)
#             return

#         frame = cv2.flip(frame, 1)
#         enhanced_frame = enhance_face(frame)
        
#         # Gesture recognition and action
#         processed_frame, current_gesture = self.gesture_recognizer.process_frame(enhanced_frame)
#         if current_gesture and current_gesture in self.gesture_actions:
#             self.gesture_actions[current_gesture]()
        
#         # Convert to RGB for face recognition
#         rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
#         face_locations = face_recognition.face_locations(rgb_frame)
#         face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

#         found_authorized = False
#         found_unauthorized = False
#         current_authorized_name = None
#         current_time = time.time()
#         any_face_detected = len(face_locations) > 0

#         # Face detection and processing - DRAW ON THE PROCESSED FRAME
#         for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
#             if self.known_encodings:
#                 matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
#                 face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
#                 best_match_index = np.argmin(face_distances)

#                 if matches[best_match_index]:
#                     distance = face_distances[best_match_index]
#                     name = self.known_names[best_match_index]

#                     if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
#                         found_authorized = True
#                         current_authorized_name = name
#                         print(f"[INFO] Authorized: {name}")
#                         cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 0), 2)
#                         cv2.putText(processed_frame, f"Authorized: {name}", (left + 6, bottom - 6),
#                                     cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
#                         # Reset unauthorized counter
#                         self.unauthorized_detection_count = 0
#                         if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
#                             self.after_cancel(self.vehicle_stop_timer)
#                             self.vehicle_stop_timer = None
#                             print("[SECURITY] Vehicle stop canceled - authorized user detected")
#                     else:
#                         # Check if temporary authorized
#                         if self.temp_authorized:
#                             # Grant access to any face while temp authorized
#                             found_authorized = True
#                             current_authorized_name = self.temp_authorized_name
#                             cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
#                             cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
#                                        (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
#                         else:
#                             found_unauthorized = True
#                             print("[ALERT] Unauthorized access attempt detected!")
#                             cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
#                             cv2.putText(processed_frame, "Unauthorized", (left + 6, bottom - 6),
#                                         cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
#                 else:
#                     # Check if temporary authorized
#                     if self.temp_authorized:
#                         # Grant access to any face while temp authorized
#                         found_authorized = True
#                         current_authorized_name = self.temp_authorized_name
#                         cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
#                         cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
#                                    (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
#                     else:
#                         found_unauthorized = True
#                         print("[ALERT] Unknown face detected!")
#                         cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
#                         cv2.putText(processed_frame, "Unknown", (left + 6, bottom - 6),
#                                     cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
#             else:
#                 found_unauthorized = True
#                 print("[WARNING] No authorized users loaded from database.")
#                 cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
#                 cv2.putText(processed_frame, "No auth users", (left + 6, bottom - 6),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

#         self.authorized_present = found_authorized

#         # Update face detection time for inactivity check
#         if any_face_detected:
#             self.last_face_detection_time = current_time
#         else:
#             # Check for 48-hour inactivity
#             idle_duration = current_time - self.last_face_detection_time
#             if idle_duration > self.IDLE_ALERT_THRESHOLD:
#                 self.send_alert_email(
#                     "SDV Inactivity Alert",
#                     f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
#                 )
#                 self.last_face_detection_time = current_time

#         # Handle authorized user flow
#         if found_authorized:
#             self.stop_unauthorized_alarm()
#             if self.authorization_start_time == 0:
#                 self.authorization_announced = False
#                 self.authorization_start_time = current_time
#             elif current_time - self.authorization_start_time >= AUTHORIZATION_DELAY:
#                 if not self.engine_started:
#                     self.trigger_engine_start()
#                 if not self.authorization_announced:
#                     self.status_label.config(text="User Authorized! You can now start the car.")
#                     self.alert_indicator.config(text="AUTHORIZED", foreground="green")
#                     self.authorization_announced = True
#             else:
#                 self.status_label.config(text=f"Authorized: {current_authorized_name}. Verifying...")
#                 self.alert_indicator.config(text="VERIFYING...", foreground="blue")
#         else:
#             self.authorization_start_time = 0

#         # Handle unauthorized detection
#         if found_unauthorized:
#             self.unauthorized_detected = True
#             self.status_label.config(text="WARNING: Unauthorized person detected!")
#             self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
#             self.play_unauthorized_alarm()

#             # Increment counter and check for threshold
#             self.unauthorized_detection_count += 1
#             print(f"[ALERT] Unauthorized detection count: {self.unauthorized_detection_count}")

#             if THEFT_DETECTION_ENABLED and self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
#                 # Send alert immediately on 3rd detection
#                 self.send_alert_email(
#                     "SDV Security Alert: Unauthorized Person Detected",
#                     f"Unauthorized person detected 3 consecutive times at {time.strftime('%Y-%m-%d %H:%M:%S')}. Vehicle will stop in 3 minutes unless authorized user appears."
#                 )
                
#                 # Only schedule stop if not already scheduled
#                 if self.vehicle_stop_timer is None:
#                     self.vehicle_stop_timer = self.after(self.EMERGENCY_STOP_DELAY * 1000, self.stop_vehicle)
#                     print("[SECURITY] Vehicle stop scheduled in 3 minutes")
                
#                 self.unauthorized_detection_count = 0
#                 self.last_unauthorized_alert_time = current_time
#                 self.engine_started = False

#         elif not found_unauthorized and not found_authorized:
#             self.unauthorized_detected = False
#             self.status_label.config(text="Waiting for authorized person...")
#             self.alert_indicator.config(text="", foreground="")
#             self.stop_unauthorized_alarm()

#         # Update vehicle status display
#         status_text = f"Vehicle Status: {'Connected' if self.vehicle_connected else 'Disconnected'} | "
#         status_text += f"Engine: {'Running' if self.engine_started else 'Off'} | "
#         status_text += f"Mode: {'SIMULATION' if self.simulation_mode else 'REAL'}"
#         self.vehicle_status_label.config(text=status_text)

#         # Display the processed frame with both gesture overlays and face rectangles
#         img = Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
#         imgtk = ImageTk.PhotoImage(image=img)
#         self.camera_label.imgtk = imgtk
#         self.camera_label.configure(image=imgtk)

#         self.after(30, self.update_frame)

#     def on_closing(self):
#         """Cleanup when closing the application"""
#         self.stop_unauthorized_alarm()
#         if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
#             self.after_cancel(self.vehicle_stop_timer)
#         self.cap.release()
#         cv2.destroyAllWindows()
#         self.destroy()

# if __name__ == "__main__":
#     app = SDVFaceAuthGUI()
#     app.protocol("WM_DELETE_WINDOW", app.on_closing)
#     app.mainloop()


# import os
# import cv2
# import face_recognition
# import numpy as np
# import mysql.connector
# import tkinter as tk
# from tkinter import ttk, messagebox
# from PIL import Image, ImageTk
# import time
# import threading
# import smtplib
# from email.mime.text import MIMEText
# import pyttsx3
# import winsound
# import can
# from gesture_recognizer import GestureRecognizer
# import random
# import string
# from datetime import datetime, timedelta

# os.environ['TF_CPP_MIN_LOG_LEVEL'] = '0'  # Show all TensorFlow messages

# # ==== Configuration ====
# AUTHENTICATION_THRESHOLD = 0.3
# UNAUTHORIZED_DETECTION_INTERVAL = 5
# NO_AUTHORIZED_FACE_INTERVAL = 10
# ALERT_COOLDOWN = 60
# THEFT_DETECTION_ENABLED = True
# ENGINE_TRIGGER_ENABLED = True
# AUTHORIZATION_DELAY = 5
# DISPLAY_AUTHORIZATION_TEXT = True
# UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"
# OTP_LENGTH = 6
# OTP_VALID_MINUTES = 5
# DEFAULT_TEMP_AUTH_DURATION_HOURS = 24
# MIN_TEMP_AUTH_MINUTES = 15  # Minimum 15 minute authorization
# MAX_TEMP_AUTH_DAYS = 7      # Maximum 7 days authorization

# # ==== Email Alert Configuration ====
# EMAIL_ENABLED = True
# SENDER_EMAIL = "medcare903@gmail.com"
# SENDER_PASSWORD = "qbauposkdhzojmcu"

# # ==== Database Settings ====
# DATABASE_TABLE_USERS = "users"
# DATABASE_TABLE_FACE_SAMPLES = "face_samples"
# COLUMN_USERS_ID = "id"
# COLUMN_USERS_NAME = "name"
# COLUMN_USERS_EMAIL = "email"
# COLUMN_SAMPLES_USER_ID = "user_id"
# COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

# last_alert_time = 0
# engine_started = False
# unauthorized_alarm_active = False

# # ==== Setup MySQL Connection ====
# def connect_to_mysql():
#     try:
#         return mysql.connector.connect(
#             host="localhost",
#             user="root",
#             password="abassakanni",
#             database="face_auth"
#         )
#     except mysql.connector.Error as err:
#         messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
#         return None

# def enhance_face(frame):
#     img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
#     clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
#     img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
#     enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
#     return enhanced_frame

# def load_authorized_encodings_from_mysql():
#     known_encodings = []
#     known_names_auth = []
#     known_emails = []
#     connection = connect_to_mysql()
#     if connection:
#         cursor = connection.cursor()
#         try:
#             query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
#                             fs.{COLUMN_SAMPLES_FACE_ENCODING} 
#                             FROM {DATABASE_TABLE_USERS} u 
#                             JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
#                             ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
#             cursor.execute(query)
#             results = cursor.fetchall()
#             for row in results:
#                 name = row[0]
#                 email = row[1]
#                 encoding_bytes = row[2]
#                 encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
#                 known_encodings.append(encoding)
#                 known_names_auth.append(name)
#                 known_emails.append(email)
#         except mysql.connector.Error as err:
#             messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
#         finally:
#             cursor.close()
#             connection.close()
#     return known_encodings, known_names_auth, known_emails

# class VehicleControl:
#     def __init__(self, simulation_mode=True):
#         self.simulation_mode = simulation_mode
#         self.connected = False
#         self.engine_running = False
#         self.vehicle_speed = 0  # km/h
        
#     def connect(self):
#         """Connect to vehicle systems"""
#         try:
#             if self.simulation_mode:
#                 print("[SIM] Connected to vehicle systems")
#             else:
#                 pass
#             self.connected = True
#             return True
#         except Exception as e:
#             print(f"Connection failed: {str(e)}")
#             return False
    
#     def stop_engine(self):
#         """Graceful engine stop"""
#         if not self.connected:
#             return False
            
#         try:
#             if self.simulation_mode:
#                 print("[SIM] Stopping engine gracefully")
#                 if self.vehicle_speed > 0:
#                     print("[SIM] First slowing down vehicle...")
#                     self.vehicle_speed = 0
#             else:
#                 pass
            
#             self.engine_running = False
#             return True
#         except Exception as e:
#             print(f"Engine stop failed: {str(e)}")
#             return False
    
#     def emergency_stop(self):
#         """Immediate safety stop"""
#         if not self.connected:
#             return False
            
#         try:
#             if self.simulation_mode:
#                 print("[SIM] EMERGENCY STOP ACTIVATED")
#                 print("[SIM] Engaging parking brake")
#                 self.vehicle_speed = 0
#             else:
#                 pass
            
#             self.engine_running = False
#             return True
#         except Exception as e:
#             print(f"Emergency stop failed: {str(e)}")
#             return False
    
#     def get_status(self):
#         """Return vehicle status"""
#         return {
#             'connected': self.connected,
#             'engine_running': self.engine_running,
#             'speed': self.vehicle_speed,
#             'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
#         }


# class SDVFaceAuthGUI(tk.Tk):
#     def __init__(self, simulation_mode=True):
#         super().__init__()
#         self.title("SDV Continuous Face Authentication")
#         self.geometry("1000x800")  # Larger initial window size
#         self.resizable(True, True)  # Make window resizable
#         self.minsize(800, 600)     # Set minimum window size
        
#         # Configure grid weights for resizing
#         self.grid_rowconfigure(0, weight=1)
#         self.grid_columnconfigure(0, weight=1)
        
#         # Create main container frame
#         self.main_frame = ttk.Frame(self)
#         self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
#         self.main_frame.grid_rowconfigure(0, weight=1)
#         self.main_frame.grid_columnconfigure(0, weight=1)
        
#         # Create paned window for resizable split
#         self.paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
#         self.paned_window.grid(row=0, column=0, sticky="nsew")
        
#         # Left pane for camera feed
#         self.left_pane = ttk.Frame(self.paned_window, padding=10)
#         self.paned_window.add(self.left_pane, weight=1)
        
#         # Right pane for controls
#         self.right_pane = ttk.Frame(self.paned_window, padding=10)
#         self.paned_window.add(self.right_pane, weight=1)
        
#         # Initialize gesture recognizer
#         try:
#             self.gesture_recognizer = GestureRecognizer()
#             self.gesture_actions = {
#                 "volume_up": self.increase_volume,
#                 "volume_down": self.decrease_volume,
#                 "zoom_in": self.zoom_in,
#                 "zoom_out": self.zoom_out
#             }
#         except Exception as e:
#             print(f"Gesture recognizer init failed: {e}")
#             self.gesture_recognizer = None
        
#         # Voice Engine Initialization
#         self.engine = pyttsx3.init()
#         self.voices = self.engine.getProperty('voices')
        
#         # Set female voice if available
#         female_voice_id = None
#         for voice in self.voices:
#             if hasattr(voice, 'gender') and voice.gender == 'female':
#                 female_voice_id = voice.id
#                 break
#             elif 'female' in voice.name.lower():
#                 female_voice_id = voice.id
#                 break
        
#         if female_voice_id:
#             self.engine.setProperty('voice', female_voice_id)

#         # Face Recognition Initialization
#         self.known_encodings, self.known_names, self.known_emails = load_authorized_encodings_from_mysql()
#         self.AUTHORIZED_NAMES = set(self.known_names)
        
#         # State Variables
#         self.authorized_present = False
#         self.unauthorized_detected = False
#         self.last_unauthorized_check = time.time()
#         self.last_no_authorized_check = time.time()
#         self.engine_started = False
#         self.authorization_start_time = 0
#         self.unauthorized_alarm_active = False
#         self.authorization_announced = False
#         self.unauthorized_detection_count = 0
#         self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
#         self.last_face_detection_time = time.time()
#         self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
#         self.last_unauthorized_alert_time = 0
#         self.ALERT_COOLDOWN = 300
        
#         # OTP System Variables
#         self.current_otp = None
#         self.otp_expiry = None
#         self.temp_authorized = False
#         self.temp_authorized_name = "Temporary Driver"
        
#         # New Vehicle Control Variables
#         self.simulation_mode = simulation_mode
#         self.vehicle_connected = False
#         self.vehicle_stop_timer = None
#         self.EMERGENCY_STOP_DELAY = 180  # 3 minutes in seconds
        
#         # Initialize Systems
#         try:
#             if self.simulation_mode:
#                 print("[SIM] Vehicle control system initialized")
#             else:
#                 pass
#             self.vehicle_connected = True
#         except Exception as e:
#             print(f"Vehicle control init failed: {str(e)}")
#             self.vehicle_connected = False

#         # Initialize Camera
#         self.cap = cv2.VideoCapture(0)
#         self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

#         # Create UI
#         self.create_widgets()
#         self.create_otp_widgets()
#         self.update_frame()

#     def create_widgets(self):
#         # Camera feed in left pane
#         self.camera_frame = ttk.LabelFrame(self.left_pane, text="Camera Feed", padding=10)
#         self.camera_frame.pack(fill=tk.BOTH, expand=True)
        
#         self.camera_label = ttk.Label(self.camera_frame)
#         self.camera_label.pack(fill=tk.BOTH, expand=True)
        
#         # Status information in right pane
#         self.status_frame = ttk.LabelFrame(self.right_pane, text="System Status", padding=10)
#         self.status_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
#         self.status_label = ttk.Label(self.status_frame, text="System Initialized. Waiting for authorized person.")
#         self.status_label.pack(pady=5, anchor="w")
        
#         self.alert_indicator = ttk.Label(self.status_frame, text="", font=("Arial", 16, "bold"))
#         self.alert_indicator.pack(pady=5, anchor="w")
        
#         # Vehicle status
#         self.vehicle_status_label = ttk.Label(self.status_frame, 
#                                            text="Vehicle Status: Disconnected", 
#                                            font=('Arial', 10))
#         self.vehicle_status_label.pack(pady=5, anchor="w")
        
#         # Emergency button
#         self.emergency_btn = ttk.Button(
#             self.status_frame, 
#             text="EMERGENCY STOP", 
#             command=self.emergency_stop,
#             style='Emergency.TButton'
#         )
#         self.emergency_btn.pack(pady=10, fill=tk.X)
        
#         # Configure Button Style
#         style = ttk.Style()
#         style.configure('Emergency.TButton', foreground='white', background='red', font=('Arial', 12, 'bold'))

#     def create_otp_widgets(self):
#         """Create OTP management controls"""
#         # OTP Frame
#         self.otp_frame = ttk.LabelFrame(self.right_pane, text="Temporary Authorization", padding=10)
#         self.otp_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
#         # Duration Selection
#         self.duration_frame = ttk.Frame(self.otp_frame)
#         self.duration_frame.pack(pady=5, fill=tk.X)
        
#         self.duration_label = ttk.Label(self.duration_frame, text="Authorization Duration:")
#         self.duration_label.pack(side=tk.LEFT)
        
#         self.duration_var = tk.StringVar(value=str(DEFAULT_TEMP_AUTH_DURATION_HOURS))
#         self.duration_entry = ttk.Entry(self.duration_frame, width=5, textvariable=self.duration_var)
#         self.duration_entry.pack(side=tk.LEFT, padx=5)
        
#         self.duration_unit = ttk.Label(self.duration_frame, text="hours (0.25-168)")
#         self.duration_unit.pack(side=tk.LEFT)
        
#         # Generate OTP Button
#         self.generate_btn = ttk.Button(
#             self.otp_frame,
#             text="Generate Temporary Access Code",
#             command=self.generate_otp
#         )
#         self.generate_btn.pack(pady=5, fill=tk.X)
        
#         # OTP Entry for temporary users
#         self.otp_label = ttk.Label(self.otp_frame, text="Enter Access Code:")
#         self.otp_label.pack(pady=5, anchor="w")
        
#         self.otp_entry = ttk.Entry(self.otp_frame, width=15)
#         self.otp_entry.pack(pady=5, fill=tk.X)
        
#         self.verify_btn = ttk.Button(
#             self.otp_frame,
#             text="Verify Code",
#             command=self.verify_otp
#         )
#         self.verify_btn.pack(pady=5, fill=tk.X)
        
#         # OTP Status Display
#         self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
#         self.otp_status.pack(pady=5, anchor="w")

#     def generate_otp(self):
#         """Generate and send OTP to owner's email with custom duration"""
#         if not self.known_emails:
#             messagebox.showerror("Error", "No registered email found for owner")
#             return
            
#         try:
#             duration_hours = float(self.duration_var.get())
#             if duration_hours < MIN_TEMP_AUTH_MINUTES/60:
#                 messagebox.showerror("Error", f"Minimum duration is {MIN_TEMP_AUTH_MINUTES} minutes")
#                 return
#             if duration_hours > MAX_TEMP_AUTH_DAYS*24:
#                 messagebox.showerror("Error", f"Maximum duration is {MAX_TEMP_AUTH_DAYS} days")
#                 return
#         except ValueError:
#             messagebox.showerror("Error", "Please enter a valid number for duration")
#             return
        
#         # Generate random OTP
#         self.current_otp = ''.join(random.choices(string.digits, k=OTP_LENGTH))
#         duration_minutes = int(duration_hours * 60)
#         self.otp_expiry = datetime.now() + timedelta(minutes=duration_minutes)
        
#         # Send email
#         owner_email = self.known_emails[0]
#         subject = "Your SDV Temporary Access Code"
#         body = f"""Your temporary access code is: {self.current_otp}
        
# This code grants vehicle access for {duration_hours:.1f} hours (until {self.otp_expiry.strftime('%Y-%m-%d %H:%M:%S')}).

# Share this code with the person you want to grant temporary access to your vehicle."""
        
#         try:
#             msg = MIMEText(body)
#             msg['Subject'] = subject
#             msg['From'] = SENDER_EMAIL
#             msg['To'] = owner_email

#             with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
#                 server.login(SENDER_EMAIL, SENDER_PASSWORD)
#                 server.sendmail(SENDER_EMAIL, [owner_email], msg.as_string())
                
#             self.otp_status.config(
#                 text=f"Access code sent to {owner_email}. Valid for {duration_hours:.1f} hours",
#                 foreground="green"
#             )
#             messagebox.showinfo("Code Generated", 
#                             f"Temporary access code sent to your email. Valid for {duration_hours:.1f} hours.")
            
#         except Exception as e:
#             messagebox.showerror("Error", f"Failed to send email: {e}")
#             self.current_otp = None
#             self.otp_expiry = None

#     def verify_otp(self):
#         """Verify entered OTP for temporary access"""
#         entered_otp = self.otp_entry.get().strip()
        
#         if not entered_otp:
#             messagebox.showerror("Error", "Please enter an access code")
#             return
            
#         if not self.current_otp or datetime.now() > self.otp_expiry:
#             messagebox.showerror("Error", "No valid code exists or code has expired")
#             self.otp_status.config(text="Code expired", foreground="red")
#             return
            
#         if entered_otp == self.current_otp:
#             # Grant temporary authorization
#             self.temp_authorized = True
#             remaining_time = self.otp_expiry - datetime.now()
#             hours = remaining_time.total_seconds() / 3600
            
#             # Update status
#             self.otp_status.config(
#                 text=f"Temporary Access Granted - Valid for {hours:.1f} hours", 
#                 foreground="green"
#             )
#             self.status_label.config(text="Temporary Access Authorized! You can now start the car.")
#             self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
#             # Announce
#             self.engine.say(f"Temporary access authorized for {hours:.1f} hours. You can now start the car.")
#             self.engine.runAndWait()
            
#             # Set expiration timer (convert hours to milliseconds)
#             self.after(int(hours * 3600 * 1000), self.revoke_temp_access)
            
#             messagebox.showinfo("Success", f"Access granted for {hours:.1f} hours")
#         else:
#             messagebox.showerror("Error", "Invalid access code")
#             self.otp_status.config(text="Invalid code", foreground="red")
            
#     def revoke_temp_access(self):
#         """Revoke temporary access after expiration"""
#         if self.temp_authorized:
#             self.temp_authorized = False
#             self.AUTHORIZED_NAMES.discard(self.temp_authorized_name)
#             self.current_otp = None
#             self.otp_expiry = None
            
#             self.otp_status.config(text="Temporary access expired", foreground="red")
            
#             if not self.authorized_present:
#                 self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
#                 self.alert_indicator.config(text="", foreground="")
                
#                 # Stop engine if running
#                 if self.engine_started:
#                     self.emergency_stop()
                    
#                 self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
#                 self.engine.runAndWait()

#     def send_alert_email(self, subject, body):
#         global last_alert_time
#         current_time = time.time()
        
#         if not EMAIL_ENABLED:
#             return
            
#         if current_time - last_alert_time <= ALERT_COOLDOWN:
#             return
            
#         if not self.known_emails:
#             print("No registered emails found for alerts")
#             return

#         try:
#             msg = MIMEText(body)
#             msg['Subject'] = subject
#             msg['From'] = SENDER_EMAIL
#             msg['To'] = self.known_emails[0]  # Send to first registered user

#             with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
#                 server.login(SENDER_EMAIL, SENDER_PASSWORD)
#                 server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
#             print(f"Alert email sent to {msg['To']}")
#             last_alert_time = current_time
#         except Exception as e:
#             print(f"Error sending email: {e}")
            
#     def enable_gesture_control(self):
#         """Enable gesture control after authorization"""
#         if self.gesture_recognizer:
#             self.gesture_recognizer.enable_volume_control(True)
#             print("Gesture control enabled")

#     def disable_gesture_control(self):
#         """Disable gesture control"""
#         if self.gesture_recognizer:
#             self.gesture_recognizer.enable_volume_control(False)
#             print("Gesture control disabled")

#     def increase_volume(self):
#         """Handle volume up gesture"""
#         if self.engine_started and self.gesture_recognizer:
#             print("Volume increased (thumb_up gesture detected)")
#             self.status_label.config(text="Volume increased")
#             self.engine.say("Volume increased")
#             self.engine.runAndWait()

#     def decrease_volume(self):
#         """Handle volume down gesture"""
#         if self.engine_started and self.gesture_recognizer:
#             print("Volume decreased (thumb_down gesture detected)")
#             self.status_label.config(text="Volume decreased")
#             self.engine.say("Volume decreased")
#             self.engine.runAndWait() 
    
#     def zoom_in(self):
#         """Handle zoom in gesture"""
#         if self.engine_started and self.gesture_recognizer:
#             print("Zoom in gesture detected")
#             self.status_label.config(text="Zooming in")
#             self.engine.say("Zooming in")
#             self.engine.runAndWait()

#     def zoom_out(self):
#         """Handle zoom out gesture"""
#         if self.engine_started and self.gesture_recognizer:
#             print("Zoom out gesture detected")
#             self.status_label.config(text="Zooming out")
#             self.engine.say("Zooming out")
#             self.engine.runAndWait()       

#     def trigger_engine_start(self):
#         global engine_started
#         if ENGINE_TRIGGER_ENABLED and not engine_started:
#             if DISPLAY_AUTHORIZATION_TEXT:
#                 self.status_label.config(text="User Authorized! You can now start the car.")
#                 self.alert_indicator.config(text="AUTHORIZED", foreground="green")
            
#             self.engine.say("User Authorized! You can now start the car.")
#             self.engine.runAndWait()
#             engine_started = True
#             self.engine_started = True
            
#             # Enable gesture control
#             self.enable_gesture_control()
            
#             # Update vehicle status
#             if self.simulation_mode:
#                 print("[SIM] Vehicle engine started")
#             else:
#                 pass

#     def play_unauthorized_alarm(self):
#         global unauthorized_alarm_active
#         if not unauthorized_alarm_active:
#             try:
#                 winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
#                 unauthorized_alarm_active = True
#                 threading.Timer(5, self.stop_unauthorized_alarm).start()
#             except Exception as e:
#                 print(f"Error playing sound: {e}")

#     def stop_unauthorized_alarm(self):
#         global unauthorized_alarm_active
#         if unauthorized_alarm_active:
#             winsound.PlaySound(None, winsound.SND_PURGE)
#             unauthorized_alarm_active = False

#     def emergency_stop(self):
#         """Immediately stop the vehicle"""
#         if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
#             self.after_cancel(self.vehicle_stop_timer)
#             self.vehicle_stop_timer = None

#         if self.simulation_mode:
#             print("[SIM] EMERGENCY STOP ACTIVATED")
#         else:
#             pass
            
#         self.engine_started = False
#         self.disable_gesture_control()  # Disable gesture control
#         self.status_label.config(text="EMERGENCY STOP ACTIVATED!")
#         self.alert_indicator.config(text="STOPPED", foreground="red")
#         self.play_unauthorized_alarm()
        
#         self.send_alert_email(
#             "SDV Emergency Stop Activated",
#             f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
#         )

#     def stop_vehicle(self):
#         """Stop the vehicle after detection threshold"""
#         self.vehicle_stop_timer = None  # Reset the timer identifier

#         if self.simulation_mode:
#             print("[SIM] Stopping vehicle due to unauthorized access")
#         else:
#             pass
            
#         self.engine_started = False
#         self.disable_gesture_control()  # Disable gesture control
#         self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
#         self.alert_indicator.config(text="STOPPED", foreground="red")
        
#         self.send_alert_email(
#             "SDV Vehicle Stopped",
#             f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
#         )

#     def update_frame(self):
#         ret, frame = self.cap.read()
#         if not ret:
#             print("[ERROR] Failed to grab frame")
#             self.after(30, self.update_frame)
#             return

#         frame = cv2.flip(frame, 1)
#         enhanced_frame = enhance_face(frame)
        
#         # Reduce frame size for display (adjust based on window size)
#         window_width = self.winfo_width()
#         if window_width < 900:
#             display_size = (480, 360)  # Smaller size for smaller windows
#         else:
#             display_size = (640, 480)  # Standard size
        
#         display_frame = cv2.resize(enhanced_frame, display_size)
        
#         # Gesture recognition and action
#         if self.gesture_recognizer:
#             try:
#                 processed_frame, current_gesture = self.gesture_recognizer.process_frame(display_frame)
#                 if current_gesture and current_gesture in self.gesture_actions:
#                     self.gesture_actions[current_gesture]()
#             except Exception as e:
#                 print(f"Gesture recognition error: {e}")
#                 processed_frame = display_frame
#         else:
#             processed_frame = display_frame
        
#         # Convert to RGB for face recognition
#         rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
#         face_locations = face_recognition.face_locations(rgb_frame)
#         face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

#         found_authorized = False
#         found_unauthorized = False
#         current_authorized_name = None
#         current_time = time.time()
#         any_face_detected = len(face_locations) > 0

#         # Face detection and processing - DRAW ON THE PROCESSED FRAME
#         for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
#             if self.known_encodings:
#                 matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
#                 face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
#                 best_match_index = np.argmin(face_distances)

#                 if matches[best_match_index]:
#                     distance = face_distances[best_match_index]
#                     name = self.known_names[best_match_index]

#                     if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
#                         found_authorized = True
#                         current_authorized_name = name
#                         print(f"[INFO] Authorized: {name}")
#                         cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 0), 2)
#                         cv2.putText(processed_frame, f"Authorized: {name}", (left + 6, bottom - 6),
#                                     cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
#                         # Reset unauthorized counter
#                         self.unauthorized_detection_count = 0
#                         if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
#                             self.after_cancel(self.vehicle_stop_timer)
#                             self.vehicle_stop_timer = None
#                             print("[SECURITY] Vehicle stop canceled - authorized user detected")
#                     else:
#                         # Check if temporary authorized
#                         if self.temp_authorized:
#                             # Grant access to any face while temp authorized
#                             found_authorized = True
#                             current_authorized_name = self.temp_authorized_name
#                             cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
#                             cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
#                                        (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
#                         else:
#                             found_unauthorized = True
#                             print("[ALERT] Unauthorized access attempt detected!")
#                             cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
#                             cv2.putText(processed_frame, "Unauthorized", (left + 6, bottom - 6),
#                                         cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
#                 else:
#                     # Check if temporary authorized
#                     if self.temp_authorized:
#                         # Grant access to any face while temp authorized
#                         found_authorized = True
#                         current_authorized_name = self.temp_authorized_name
#                         cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
#                         cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
#                                    (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
#                     else:
#                         found_unauthorized = True
#                         print("[ALERT] Unknown face detected!")
#                         cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
#                         cv2.putText(processed_frame, "Unknown", (left + 6, bottom - 6),
#                                     cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
#             else:
#                 found_unauthorized = True
#                 print("[WARNING] No authorized users loaded from database.")
#                 cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
#                 cv2.putText(processed_frame, "No auth users", (left + 6, bottom - 6),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

#         self.authorized_present = found_authorized

#         # Update face detection time for inactivity check
#         if any_face_detected:
#             self.last_face_detection_time = current_time
#         else:
#             # Check for 48-hour inactivity
#             idle_duration = current_time - self.last_face_detection_time
#             if idle_duration > self.IDLE_ALERT_THRESHOLD:
#                 self.send_alert_email(
#                     "SDV Inactivity Alert",
#                     f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
#                 )
#                 self.last_face_detection_time = current_time

#         # Handle authorized user flow
#         if found_authorized:
#             self.stop_unauthorized_alarm()
#             if self.authorization_start_time == 0:
#                 self.authorization_announced = False
#                 self.authorization_start_time = current_time
#             elif current_time - self.authorization_start_time >= AUTHORIZATION_DELAY:
#                 if not self.engine_started:
#                     self.trigger_engine_start()
#                 if not self.authorization_announced:
#                     self.status_label.config(text="User Authorized! You can now start the car.")
#                     self.alert_indicator.config(text="AUTHORIZED", foreground="green")
#                     self.authorization_announced = True
#             else:
#                 self.status_label.config(text=f"Authorized: {current_authorized_name}. Verifying...")
#                 self.alert_indicator.config(text="VERIFYING...", foreground="blue")
#         else:
#             self.authorization_start_time = 0

#         # Handle unauthorized detection
#         if found_unauthorized:
#             self.unauthorized_detected = True
#             self.status_label.config(text="WARNING: Unauthorized person detected!")
#             self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
#             self.play_unauthorized_alarm()

#             # Increment counter and check for threshold
#             self.unauthorized_detection_count += 1
#             print(f"[ALERT] Unauthorized detection count: {self.unauthorized_detection_count}")

#             if THEFT_DETECTION_ENABLED and self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
#                 # Send alert immediately on 3rd detection
#                 self.send_alert_email(
#                     "SDV Security Alert: Unauthorized Person Detected",
#                     f"Unauthorized person detected 3 consecutive times at {time.strftime('%Y-%m-%d %H:%M:%S')}. Vehicle will stop in 3 minutes unless authorized user appears."
#                 )
                
#                 # Only schedule stop if not already scheduled
#                 if self.vehicle_stop_timer is None:
#                     self.vehicle_stop_timer = self.after(self.EMERGENCY_STOP_DELAY * 1000, self.stop_vehicle)
#                     print("[SECURITY] Vehicle stop scheduled in 3 minutes")
                
#                 self.unauthorized_detection_count = 0
#                 self.last_unauthorized_alert_time = current_time
#                 self.engine_started = False

#         elif not found_unauthorized and not found_authorized:
#             self.unauthorized_detected = False
#             self.status_label.config(text="Waiting for authorized person...")
#             self.alert_indicator.config(text="", foreground="")
#             self.stop_unauthorized_alarm()

#         # Update vehicle status display
#         status_text = f"Vehicle Status: {'Connected' if self.vehicle_connected else 'Disconnected'} | "
#         status_text += f"Engine: {'Running' if self.engine_started else 'Off'} | "
#         status_text += f"Mode: {'SIMULATION' if self.simulation_mode else 'REAL'}"
#         self.vehicle_status_label.config(text=status_text)

#         # Display the processed frame
#         img = Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
#         imgtk = ImageTk.PhotoImage(image=img)
#         self.camera_label.imgtk = imgtk
#         self.camera_label.configure(image=imgtk)

#         self.after(30, self.update_frame)

#     def on_closing(self):
#         """Cleanup when closing the application"""
#         self.stop_unauthorized_alarm()
#         if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
#             self.after_cancel(self.vehicle_stop_timer)
#         self.cap.release()
#         cv2.destroyAllWindows()
#         self.destroy()

# if __name__ == "__main__":
#     app = SDVFaceAuthGUI()
#     app.protocol("WM_DELETE_WINDOW", app.on_closing)
#     app.mainloop()
    
    
    
    #------------gesture_recognizer-----------------------#
    
# -*- coding: utf-8 -*-
import csv
import copy
import argparse
import itertools
from collections import Counter
from collections import deque

# gesture_recognizer.py
import cv2 as cv
import numpy as np
import mediapipe as mp
from collections import deque
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from model import KeyPointClassifier, PointHistoryClassifier
from utils import CvFpsCalc

def get_args():
    parser = argparse.ArgumentParser()

    parser.add_argument("--device", type=int, default=0)
    parser.add_argument("--width", help='cap width', type=int, default=960)
    parser.add_argument("--height", help='cap height', type=int, default=540)

    parser.add_argument('--use_static_image_mode', action='store_true')
    parser.add_argument("--min_detection_confidence",
                        help='min_detection_confidence',
                        type=float,
                        default=0.7)
    parser.add_argument("--min_tracking_confidence",
                        help='min_tracking_confidence',
                        type=int,
                        default=0.5)

    args = parser.parse_args()

    return args
    # Updated GestureRecognizer class with zoom controls
class GestureRecognizer:
    def __init__(self, args=None):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5
        )
        
        if args is None:
            args = self.get_default_args()
            
        self.args = args
        self.cap = None
        self.volume_control_enabled = False  # Will be enabled after auth
        self.zoom_control_enabled = False    # Will be enabled after auth
        self.current_zoom = 1.0              # Default zoom level
        self.zoom_step = 0.1                 # Zoom increment/decrement
        self.min_zoom = 0.5
        self.max_zoom = 3.0
        
        # Initialize models and components
        self.initialize_models()
        self.initialize_volume_control()
        
    # ... (keep all existing methods unchanged until process_frame)
    def get_default_args(self):
        """Default arguments if none provided"""
        class Args:
            pass
        args = Args()
        args.device = 0
        args.width = 960
        args.height = 540
        args.use_static_image_mode = False
        args.min_detection_confidence = 0.7
        args.min_tracking_confidence = 0.5
        return args

    def initialize_models(self):
        """Initialize all the ML models and components"""
        self.hands = mp.solutions.hands.Hands(
            static_image_mode=self.args.use_static_image_mode,
            max_num_hands=2,
            min_detection_confidence=self.args.min_detection_confidence,
            min_tracking_confidence=self.args.min_tracking_confidence
        )
        
        self.keypoint_classifier = KeyPointClassifier()
        self.point_history_classifier = PointHistoryClassifier()
        
        # Load labels
        with open('model/keypoint_classifier/keypoint_classifier_label.csv', encoding='utf-8-sig') as f:
            self.keypoint_classifier_labels = [row[0] for row in csv.reader(f)]
        with open('model/point_history_classifier/point_history_classifier_label.csv', encoding='utf-8-sig') as f:
            self.point_history_classifier_labels = [row[0] for row in csv.reader(f)]
        
        # Initialize tracking histories
        self.history_length = 16
        self.point_history = deque(maxlen=self.history_length)
        self.finger_gesture_history = deque(maxlen=self.history_length)
        
    def initialize_volume_control(self):
        """Initialize system volume control"""
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        self.volume = cast(interface, POINTER(IAudioEndpointVolume))
        self.vol_range = self.volume.GetVolumeRange()
        
    def enable_volume_control(self, enable=True):
        """Enable/disable volume control gestures"""
        self.volume_control_enabled = enable
    def enable_zoom_control(self, enable=True):
        """Enable/disable zoom control gestures"""
        self.zoom_control_enabled = enable
        if not enable:
            self.current_zoom = 1.0  # Reset zoom when disabled

    def process_frame(self, frame):
        """
        Process a single frame for gesture recognition
        Returns: (processed_frame, gesture_detected)
        """
        debug_image = copy.deepcopy(frame)
        image = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
        
        # Process hands
        image.flags.writeable = False
        results = self.hands.process(image)
        image.flags.writeable = True
        
        current_gesture = None
        
        if results.multi_hand_landmarks is not None:
            for hand_landmarks, handedness in zip(results.multi_hand_landmarks,
                                                results.multi_handedness):
                # Process hand landmarks
                brect = self.calc_bounding_rect(debug_image, hand_landmarks)
                landmark_list = self.calc_landmark_list(debug_image, hand_landmarks)
                
                # Classify gesture
                pre_processed_landmark_list = self.pre_process_landmark(landmark_list)
                hand_sign_id = self.keypoint_classifier(pre_processed_landmark_list)
                gesture_label = self.keypoint_classifier_labels[hand_sign_id]
                
                # Handle gestures
                if self.volume_control_enabled:
                    if gesture_label == 'Volume_Up':
                        current_vol = self.volume.GetMasterVolumeLevel()
                        new_vol = min(current_vol + 1.0, self.vol_range[1])
                        self.volume.SetMasterVolumeLevel(new_vol, None)
                        current_gesture = "volume_up"
                    elif gesture_label == 'Volume_Down':
                        current_vol = self.volume.GetMasterVolumeLevel()
                        new_vol = max(current_vol - 1.0, self.vol_range[0])
                        self.volume.SetMasterVolumeLevel(new_vol, None)
                        current_gesture = "volume_down"
                
                if self.zoom_control_enabled:
                    if gesture_label == 'Zoom_In':
                        self.current_zoom = min(self.current_zoom + self.zoom_step, self.max_zoom)
                        current_gesture = "zoom_in"
                        print(f"Zooming in to {self.current_zoom:.1f}x")  # Debug print
                    elif gesture_label == 'Zoom_Out':
                        self.current_zoom = max(self.current_zoom - self.zoom_step, self.min_zoom)
                        current_gesture = "zoom_out"
                        print(f"Zooming out to {self.current_zoom:.1f}x")  # Debug print
                
                # Update point history
                if hand_sign_id == 2:  # Point gesture
                    self.point_history.append(landmark_list[8])
                else:
                    self.point_history.append([0, 0])
                
                # Draw debug info
                debug_image = self.draw_bounding_rect(True, debug_image, brect)
                debug_image = self.draw_landmarks(debug_image, landmark_list)
                debug_image = self.draw_info_text(
                    debug_image,
                    brect,
                    handedness,
                    gesture_label,
                    ""
                )
        
        # Draw volume bar if enabled
        if self.volume_control_enabled:
            current_vol = self.volume.GetMasterVolumeLevel()
            debug_image = self.draw_volume_bar(debug_image, current_vol, self.vol_range[0], self.vol_range[1])
        
        # Apply zoom transformation if enabled and zoom level changed
        if self.zoom_control_enabled and self.current_zoom != 1.0:
            h, w = debug_image.shape[:2]
            center = (w // 2, h // 2)
            
            # Create zoom transformation matrix
            M = cv.getRotationMatrix2D(center, 0, self.current_zoom)
            
            # Calculate new image size after zoom
            new_w = int(w * self.current_zoom)
            new_h = int(h * self.current_zoom)
            
            # Adjust transformation matrix for the new size
            M[0, 2] += (new_w - w) / 2
            M[1, 2] += (new_h - h) / 2
            
            # Apply the zoom transformation
            debug_image = cv.warpAffine(debug_image, M, (new_w, new_h))
            
            # Crop to maintain original dimensions (centered)
            start_x = (new_w - w) // 2
            start_y = (new_h - h) // 2
            debug_image = debug_image[start_y:start_y+h, start_x:start_x+w]
            
            # Draw zoom level indicator
            cv.putText(debug_image, f"Zoom: {self.current_zoom:.1f}x", 
                      (10, 60), cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        
        return debug_image, current_gesture


    # def enable_zoom_control(self, enable=True):
    #     """Enable/disable zoom control gestures"""
    #     self.zoom_control_enabled = enable
    #     if not enable:
    #         self.current_zoom = 1.0  # Reset zoom when disabled

    # def enable_volume_control(self, enable=True):
    #     """Enable/disable volume control gestures"""
    #     self.volume_control_enabled = enable

    # ... (keep all remaining existing methods unchanged)
    
    def cleanup(self):
        """Release resources"""
        if self.hands:
            self.hands.close()
        if self.cap and self.cap.isOpened():
            self.cap.release()
        
    def draw_volume_bar(self, image, volume, min_vol, max_vol):
        h, w, _ = image.shape
        bar_x, bar_y = 50, 100
        bar_height = 300
        bar_width = 30

        # Map volume level to bar height
        vol_ratio = (volume - min_vol) / (max_vol - min_vol)
        filled_bar_height = int(vol_ratio * bar_height)

        # Draw bar background
        cv.rectangle(image, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height), (255, 255, 255), 2)

        # Draw filled volume level
        cv.rectangle(image,
                    (bar_x, bar_y + bar_height - filled_bar_height),
                    (bar_x + bar_width, bar_y + bar_height),
                    (0, 255, 0), -1)

        # Draw text
        vol_percentage = int(vol_ratio * 100)
        cv.putText(image, f'{vol_percentage} %', (bar_x - 10, bar_y - 20),
                cv.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        return image    
        
    def select_mode(self, key, mode):
        number = -1
        if 48 <= key <= 57:  
            number = key - 48
        if key == 110:  
            mode = 0
        if key == 107:  
            mode = 1
        if key == 104: 
            mode = 2
        return number, mode

    def calc_bounding_rect(self, image, landmarks):
        image_width, image_height = image.shape[1], image.shape[0]

        landmark_array = np.empty((0, 2), int)

        for _, landmark in enumerate(landmarks.landmark):
            landmark_x = min(int(landmark.x * image_width), image_width - 1)
            landmark_y = min(int(landmark.y * image_height), image_height - 1)

            landmark_point = [np.array((landmark_x, landmark_y))]

            landmark_array = np.append(landmark_array, landmark_point, axis=0)

        x, y, w, h = cv.boundingRect(landmark_array)

        return [x, y, x + w, y + h]

    def calc_landmark_list(self, image, landmarks):
        image_width, image_height = image.shape[1], image.shape[0]

        landmark_point = []

        for _, landmark in enumerate(landmarks.landmark):
            landmark_x = min(int(landmark.x * image_width), image_width - 1)
            landmark_y = min(int(landmark.y * image_height), image_height - 1)

            landmark_point.append([landmark_x, landmark_y])

        return landmark_point

    def pre_process_landmark(self, landmark_list):
        temp_landmark_list = copy.deepcopy(landmark_list)

        base_x, base_y = 0, 0
        for index, landmark_point in enumerate(temp_landmark_list):
            if index == 0:
                base_x, base_y = landmark_point[0], landmark_point[1]

            temp_landmark_list[index][0] = temp_landmark_list[index][0] - base_x
            temp_landmark_list[index][1] = temp_landmark_list[index][1] - base_y

        temp_landmark_list = list(
            itertools.chain.from_iterable(temp_landmark_list))

        max_value = max(list(map(abs, temp_landmark_list)))

        def normalize_(n):
            return n / max_value

        temp_landmark_list = list(map(normalize_, temp_landmark_list))

        return temp_landmark_list

    def pre_process_point_history(self, image, point_history):
        image_width, image_height = image.shape[1], image.shape[0]

        temp_point_history = copy.deepcopy(point_history)

        base_x, base_y = 0, 0
        for index, point in enumerate(temp_point_history):
            if index == 0:
                base_x, base_y = point[0], point[1]

            temp_point_history[index][0] = (temp_point_history[index][0] -
                                            base_x) / image_width
            temp_point_history[index][1] = (temp_point_history[index][1] -
                                            base_y) / image_height

        temp_point_history = list(
            itertools.chain.from_iterable(temp_point_history))

        return temp_point_history

    def logging_csv(self, number, mode, landmark_list, point_history_list):
        if mode == 0:
            pass
        if mode == 1 and (0 <= number <= 9):
            csv_path = 'model/keypoint_classifier/keypoint.csv'
            with open(csv_path, 'a', newline="") as f:
                writer = csv.writer(f)
                writer.writerow([number, *landmark_list])
        if mode == 2 and (0 <= number <= 9):
            csv_path = 'model/point_history_classifier/point_history.csv'
            with open(csv_path, 'a', newline="") as f:
                writer = csv.writer(f)
                writer.writerow([number, *point_history_list])
        return

    def draw_landmarks(self, image, landmark_point):
        if len(landmark_point) > 0:
            # Thumb
            cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[3]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[3]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[3]), tuple(landmark_point[4]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[3]), tuple(landmark_point[4]),
                    (255, 255, 255), 2)

            # Index finger
            cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[6]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[6]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[6]), tuple(landmark_point[7]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[6]), tuple(landmark_point[7]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[7]), tuple(landmark_point[8]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[7]), tuple(landmark_point[8]),
                    (255, 255, 255), 2)

            # Middle finger
            cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[10]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[10]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[10]), tuple(landmark_point[11]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[10]), tuple(landmark_point[11]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[11]), tuple(landmark_point[12]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[11]), tuple(landmark_point[12]),
                    (255, 255, 255), 2)

            # Ring finger
            cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[14]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[14]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[14]), tuple(landmark_point[15]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[14]), tuple(landmark_point[15]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[15]), tuple(landmark_point[16]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[15]), tuple(landmark_point[16]),
                    (255, 255, 255), 2)

            # Little finger
            cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[18]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[18]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[18]), tuple(landmark_point[19]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[18]), tuple(landmark_point[19]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[19]), tuple(landmark_point[20]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[19]), tuple(landmark_point[20]),
                    (255, 255, 255), 2)

            # Palm
            cv.line(image, tuple(landmark_point[0]), tuple(landmark_point[1]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[0]), tuple(landmark_point[1]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[1]), tuple(landmark_point[2]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[1]), tuple(landmark_point[2]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[5]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[2]), tuple(landmark_point[5]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[9]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[5]), tuple(landmark_point[9]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[13]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[9]), tuple(landmark_point[13]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[17]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[13]), tuple(landmark_point[17]),
                    (255, 255, 255), 2)
            cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[0]),
                    (0, 0, 0), 6)
            cv.line(image, tuple(landmark_point[17]), tuple(landmark_point[0]),
                    (255, 255, 255), 2)

        # Draw landmarks
        for index, landmark in enumerate(landmark_point):
            if index == 0:  # Wrist
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 1:  # Thumb cmc
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 2:  # Thumb mcp
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 3:  # Thumb ip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 4:  # Thumb tip
                cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
            if index == 5:  # Index finger mcp
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 6:  # Index finger pip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 7:  # Index finger dip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 8:  # Index finger tip
                cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
            if index == 9:  # Middle finger mcp
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 10:  # Middle finger pip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 11:  # Middle finger dip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 12:  # Middle finger tip
                cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
            if index == 13:  # Ring finger mcp
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 14:  # Ring finger pip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 15:  # Ring finger dip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 16:  # Ring finger tip
                cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)
            if index == 17:  # Little finger mcp
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 18:  # Little finger pip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 19:  # Little finger dip
                cv.circle(image, (landmark[0], landmark[1]), 5, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 5, (0, 0, 0), 1)
            if index == 20:  # Little finger tip
                cv.circle(image, (landmark[0], landmark[1]), 8, (255, 255, 255),
                        -1)
                cv.circle(image, (landmark[0], landmark[1]), 8, (0, 0, 0), 1)

        return image

    def draw_bounding_rect(self, use_brect, image, brect):
        if use_brect:
            cv.rectangle(image, (brect[0], brect[1]), (brect[2], brect[3]),
                        (0, 0, 0), 1)

        return image

    def draw_info_text(self, image, brect, handedness, hand_sign_text,
                    finger_gesture_text):
        cv.rectangle(image, (brect[0], brect[1]), (brect[2], brect[1] - 22),
                    (0, 0, 0), -1)

        info_text = handedness.classification[0].label[0:]
        if hand_sign_text != "":
            info_text = info_text + ':' + hand_sign_text
        cv.putText(image, info_text, (brect[0] + 5, brect[1] - 4),
                cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv.LINE_AA)

        if finger_gesture_text != "":
            cv.putText(image, "Finger Gesture:" + finger_gesture_text, (10, 60),
                    cv.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 4, cv.LINE_AA)
            cv.putText(image, "Finger Gesture:" + finger_gesture_text, (10, 60),
                    cv.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2,
                    cv.LINE_AA)

        return image

    def draw_point_history(self, image, point_history):
        for index, point in enumerate(point_history):
            if point[0] != 0 and point[1] != 0:
                cv.circle(image, (point[0], point[1]), 1 + int(index / 2),
                        (152, 251, 152), 2)

        return image

    def draw_info(self, image, fps, mode, number):
        cv.putText(image, "FPS:" + str(fps), (10, 30), cv.FONT_HERSHEY_SIMPLEX,
                1.0, (0, 0, 0), 4, cv.LINE_AA)
        cv.putText(image, "FPS:" + str(fps), (10, 30), cv.FONT_HERSHEY_SIMPLEX,
                1.0, (255, 255, 255), 2, cv.LINE_AA)

        mode_string = ['Logging Key Point', 'Logging Point History']
        if 1 <= mode <= 2:
            cv.putText(image, "MODE:" + mode_string[mode - 1], (10, 90),
                    cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1,
                    cv.LINE_AA)
            if 0 <= number <= 9:
                cv.putText(image, "NUM:" + str(number), (10, 110),
                        cv.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1,
                        cv.LINE_AA)
        return image 

if __name__ == '__main__':
    cvFpsCalc = CvFpsCalc(buffer_len=10)  # Calculate average FPS over last 10 frames
    # Standalone mode - creates and runs its own instance
    recognizer = GestureRecognizer()
    recognizer.enable_volume_control(True)
    recognizer.enable_zoom_control(True)  # Enable zoom control for standalone mode

    cap = cv.VideoCapture(0)
    try:
        while True:
            # Calculate FPS
            fps = cvFpsCalc.get()

            ret, frame = cap.read()
            if not ret:
                break

            processed_frame, gesture = recognizer.process_frame(frame)

            # Display FPS on the frame
            cv.putText(processed_frame, f"FPS: {int(fps)}", (10, 30),
                        cv.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2, cv.LINE_AA)


            cv.imshow('Gesture Recognition', processed_frame)

            if cv.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv.destroyAllWindows()
        recognizer.cleanup()
    
    
    
    
    
import pyttsx3
import speech_recognition as sr
import time
import sys
# import pvporcupine
import pyaudio
import struct
import wave

if sys.platform.startswith('win'):
    import msvcrt  # Windows-specific module for keyboard input
else:
    def kbhit():
        """Simulate kbhit for non-Windows platforms (always returns False)"""
        return False
    def getch():
        """Simulate getch for non-Windows platforms (returns None)"""
        return None

class VehicleVoiceControl:
    def __init__(self, simulation_mode=True, microphone_index=None):
        self.simulation_mode = simulation_mode
        self.engine = pyttsx3.init()
        self.recognizer = sr.Recognizer()
        self.microphone_index = microphone_index
        self.microphone = None
        
        # Print available microphones
        print("\nAvailable Microphones:")
        for i, name in enumerate(sr.Microphone.list_microphone_names()):
            print(f"{i}: {name}")
            if "default" in name.lower() and self.microphone_index is None:
                self.microphone_index = i
                print(f"Auto-selecting default microphone: {i}")

        try:
            self.microphone = sr.Microphone(device_index=self.microphone_index)
            print(f"Using microphone index {self.microphone_index}")
        except OSError as e:
            print(f"Error initializing microphone: {e}")
            self.microphone = None

        self.is_active = False
        self.running = True
        self.wake_word = "hello rover"
        self.porcupine = None
        self.pa = None
        self.audio_stream = None
        self.porcupine_keyword_path = 'Hello_Rover.ppn'
        self.porcupine_access_key = 'cx5JYGQPTe7IREgOZNBVQUohISg9s1Sc+4v4CQHHyPqIhrW1SgR5Aw=='
        self.porcupine_sensitivity = 0.7  # Increased sensitivity
        
        # Configure speech recognition
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        
        self._setup_porcupine()
        self.setup_voice()

        # Vehicle state
        self.vehicle_state = {
            'windows': {'front_left': False, 'front_right': False,
                        'rear_left': False, 'rear_right': False},
            'sunroof': False,
            'speed': 0,
            'direction': 'straight',
            'side_mirrors': {'left': False, 'right': False},
            'headlights': False,
            'boot': False,
            'bonnet': False,
            'doors': {'front_left': False, 'front_right': False,
                      'rear_left': False, 'rear_right': False}
        }

        # Command mappings
        self.command_mappings = {
            'window': self.handle_window_command,
            'sunroof': self.handle_sunroof_command,
            'speed': self.handle_speed_command,
            'turn': self.handle_turn_command,
            'mirror': self.handle_mirror_command,
            'headlight': self.handle_headlight_command,
            'boot': self.handle_boot_command,
            'bonnet': self.handle_bonnet_command,
            'door': self.handle_door_command,
            'terminate': self.handle_terminate_command
        }

    def _setup_porcupine(self):
        """Initialize the Porcupine wake word engine."""
        try:
            # self.porcupine = pvporcupine.create(
            #     access_key=self.porcupine_access_key,
            #     keyword_paths=[self.porcupine_keyword_path],
            #     sensitivities=[self.porcupine_sensitivity]
            # )
            self.pa = pyaudio.PyAudio()
            self.audio_stream = self.pa.open(
                rate=self.porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.porcupine.frame_length,
                input_device_index=self.microphone_index
            )
            print(f"Porcupine initialized with sample rate: {self.porcupine.sample_rate}")
        except Exception as e:
            print(f"Error initializing Porcupine: {e}")
            self.porcupine = None

    def _release_porcupine(self):
        """Release Porcupine resources."""
        if self.audio_stream:
            self.audio_stream.stop_stream()
            self.audio_stream.close()
        if self.pa:
            self.pa.terminate()
        if self.porcupine:
            self.porcupine.delete()

    def setup_voice(self):
        """Configure voice properties"""
        voices = self.engine.getProperty('voices')
        for voice in voices:
            if 'female' in voice.name.lower():
                self.engine.setProperty('voice', voice.id)
                break
        self.engine.setProperty('rate', 150)

    def activate(self):
        """Start the system"""
        if not self.check_audio_config():
            self.speak("Audio system not working properly")
            return

        self.running = True
        self.is_active = False
        self.speak("System ready. Listening for wake word.")
        self.listen_for_wake_word()

    def check_audio_config(self):
        """Verify audio system is working"""
        try:
            test_audio = pyaudio.PyAudio()
            stream = test_audio.open(format=pyaudio.paInt16, 
                                   channels=1,
                                   rate=44100,
                                   input=True,
                                   frames_per_buffer=1024,
                                   input_device_index=self.microphone_index)
            stream.start_stream()
            data = stream.read(1024)
            stream.stop_stream()
            stream.close()
            test_audio.terminate()
            return len(data) > 0
        except Exception as e:
            print(f"Audio test failed: {e}")
            return False

    def deactivate(self):
        """Shutdown the system"""
        self.is_active = False
        self.running = False
        self._release_porcupine()
        self.speak("System shut down")

    def speak(self, text):
        """Output speech"""
        print(f"SYSTEM: {text}")
        self.engine.say(text)
        self.engine.runAndWait()

    def listen_for_wake_word(self):
        """Listen for wake word using both Porcupine and speech recognition"""
        if not self.running:
            return

        print(f"\nListening for wake word: '{self.wake_word}' (Press ESC to quit)")
        
        while self.running and not self.is_active:
            # Try Porcupine first if available
            if self.porcupine:
                try:
                    pcm = self.audio_stream.read(self.porcupine.frame_length)
                    pcm = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                    if self.porcupine.process(pcm) == 0:
                        print("Wake word detected via Porcupine!")
                        self.is_active = True
                        self.speak("Yes?")
                        break
                except Exception as e:
                    print(f"Porcupine error: {e}")
            
            # Fallback to speech recognition
            if self.microphone and not self.is_active:
                try:
                    with self.microphone as source:
                        self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                        print("Listening via speech_recognition...")
                        audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=3)
                        text = self.recognizer.recognize_google(audio).lower()
                        print(f"Heard: {text}")
                        if self.wake_word in text:
                            self.is_active = True
                            self.speak("Yes?")
                            break
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    continue
                except Exception as e:
                    print(f"Speech recognition error: {e}")
            
            # Check for ESC key press
            if sys.platform.startswith('win') and msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                self.running = False
                break

        if self.is_active:
            self.main_loop()
        else:
            self.deactivate()

    def main_loop(self):
        """Main command processing loop"""
        if not self.microphone or not self.running:
            return

        print("\nVoice control active. Listening for commands...")
        with self.microphone as source:
            while self.running and self.is_active:
                try:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)
                    command = self.recognizer.recognize_google(audio).lower()
                    print(f"Command: {command}")
                    self.process_command(command)
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    self.speak("Sorry, I didn't catch that.")
                except Exception as e:
                    print(f"Command error: {e}")
                    self.speak("There was an error processing your command.")
                
                if sys.platform.startswith('win') and msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                    self.is_active = False
                    self.speak("Returning to wake word mode.")
                    break

        if self.running and not self.is_active:
            self.listen_for_wake_word()
        else:
            self.deactivate()

    def process_command(self, command):
        """Process voice commands"""
        if not command:
            return

        command = command.lower()
        
        if 'exit' in command:
            self.is_active = False
            self.speak("Going back to wake word mode.")
        elif 'terminate' in command:
            self.speak("Shutting down system.")
            self.running = False
        else:
            handled = False
            for keyword, handler in self.command_mappings.items():
                if keyword in command:
                    handler(command)
                    handled = True
                    break
            if not handled:
                self.speak("I didn't understand that command.")

    # All the command handler methods remain the same as in your original code
    # (handle_window_command, handle_sunroof_command, etc.)
    # ...

    def handle_terminate_command(self, command):
        """Handles the terminate command."""
        if 'terminate' in command:
            self.speak("Terminating voice control system.")
            self.running = False

    # Command handlers with state checking and confirmation
    def handle_window_command(self, command):
        window_pos = None
        action = None

        if 'front left' in command:
            window_pos = 'front_left'
        elif 'front right' in command:
            window_pos = 'front_right'
        elif 'rear left' in command:
            window_pos = 'rear_left'
        elif 'rear right' in command:
            window_pos = 'rear_right'
        elif 'all' in command:
            window_pos = 'all'

        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if window_pos and action is not None:
            if window_pos == 'all':
                for window in self.vehicle_state['windows']:
                    if self.vehicle_state['windows'][window] == action:
                        self.speak(f"The {window.replace('_', ' ')} window is already {'open' if action else 'closed'}.")
                    else:
                        self.vehicle_state['windows'][window] = action
                        self.speak(f"All windows are now {'open' if action else 'closed'}.")
                if self.simulation_mode:
                    print(f"[SIM] Windows state: {self.vehicle_state['windows']}")
            else:
                if self.vehicle_state['windows'][window_pos] == action:
                    self.speak(f"The {window_pos.replace('_', ' ')} window is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['windows'][window_pos] = action
                    self.speak(f"The {window_pos.replace('_', ' ')} window is now {'open' if action else 'closed'}.")
                    if self.simulation_mode:
                        print(f"[SIM] Windows state: {self.vehicle_state['windows']}")
        else:
            self.speak("Window command not understood. Please specify which window and action (open/close).")

    def handle_sunroof_command(self, command):
        if 'open' in command:
            if self.vehicle_state['sunroof']:
                self.speak("Sunroof is already open.")
            else:
                self.vehicle_state['sunroof'] = True
                self.speak("Sunroof opened.")
        elif 'close' in command:
            if not self.vehicle_state['sunroof']:
                self.speak("Sunroof is already closed.")
            else:
                self.vehicle_state['sunroof'] = False
                self.speak("Sunroof closed.")

        if self.simulation_mode:
            print(f"[SIM] Sunroof state: {self.vehicle_state['sunroof']}")

    def handle_speed_command(self, command):
        if 'increase' in command or 'speed up' in command or 'accelerate' in command:
            self.vehicle_state['speed'] += 10
            self.speak(f"Increasing speed to {self.vehicle_state['speed']} km/h.")
        elif 'decrease' in command or 'slow down' in command or 'decelerate' in command:
            self.vehicle_state['speed'] = max(0, self.vehicle_state['speed'] - 10)
            self.speak(f"Decreasing speed to {self.vehicle_state['speed']} km/h.")
        elif 'stop' in command:
            self.vehicle_state['speed'] = 0
            self.speak("Vehicle stopped.")

        if self.simulation_mode:
            print(f"[SIM] Speed: {self.vehicle_state['speed']} km/h")

    def handle_turn_command(self, command):
        if 'right' in command:
            if self.vehicle_state['direction'] == 'right':
                self.speak("Already turning right.")
            else:
                self.vehicle_state['direction'] = 'right'
                self.speak("Turning right.")
        elif 'left' in command:
            if self.vehicle_state['direction'] == 'left':
                self.speak("Already turning left.")
            else:
                self.vehicle_state['direction'] = 'left'
                self.speak("Turning left.")
        elif 'straight' in command:
            if self.vehicle_state['direction'] == 'straight':
                self.speak("Already going straight.")
            else:
                self.vehicle_state['direction'] = 'straight'
                self.speak("Going straight.")

        if self.simulation_mode:
            print(f"[SIM] Direction: {self.vehicle_state['direction']}")

    def handle_mirror_command(self, command):
        mirror_pos = None
        action = None

        if 'left' in command:
            mirror_pos = 'left'
        elif 'right' in command:
            mirror_pos = 'right'
        elif 'both' in command:
            mirror_pos = 'both'

        if 'open' in command or 'extend' in command:
            action = True
        elif 'close' in command or 'fold' in command:
            action = False

        if mirror_pos and action is not None:
            if mirror_pos == 'both':
                changed = False
                if self.vehicle_state['side_mirrors']['left'] != action:
                    self.vehicle_state['side_mirrors']['left'] = action
                    changed = True
                if self.vehicle_state['side_mirrors']['right'] != action:
                    self.vehicle_state['side_mirrors']['right'] = action
                    changed = True
                if changed:
                    self.speak(f"Both mirrors are now {'open' if action else 'closed'}.")
                else:
                    self.speak(f"Both mirrors are already {'open' if action else 'closed'}.")
            else:
                if self.vehicle_state['side_mirrors'][mirror_pos] == action:
                    self.speak(f"The {mirror_pos} mirror is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['side_mirrors'][mirror_pos] = action
                    self.speak(f"The {mirror_pos} mirror is now {'open' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Mirrors state: {self.vehicle_state['side_mirrors']}")
        else:
            self.speak("Mirror command not understood. Please specify which mirror (left/right/both) and action (open/close).")

    def handle_headlight_command(self, command):
        action = None
        if 'on' in command:
            action = True
        elif 'off' in command:
            action = False

        if action is not None:
            if self.vehicle_state['headlights'] == action:
                self.speak(f"Headlights are already {'on' if action else 'off'}.")
            else:
                self.vehicle_state['headlights'] = action
                self.speak(f"Headlights turned {'on' if action else 'off'}.")

            if self.simulation_mode:
                print(f"[SIM] Headlights: {'on' if self.vehicle_state['headlights'] else 'off'}")
        else:
            self.speak("Headlight command not understood (on/off).")

    def handle_boot_command(self, command):
        action = None
        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if action is not None:
            if self.vehicle_state['boot'] == action:
                self.speak(f"Boot is already {'open' if action else 'closed'}.")
            else:
                self.vehicle_state['boot'] = action
                self.speak(f"Boot {'opened' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Boot: {'open' if self.vehicle_state['boot'] else 'closed'}")
        else:
            self.speak("Boot command not understood (open/close).")

    def handle_bonnet_command(self, command):
        action = None
        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if action is not None:
            if self.vehicle_state['bonnet'] == action:
                self.speak(f"Bonnet is already {'open' if action else 'closed'}.")
            else:
                self.vehicle_state['bonnet'] = action
                self.speak(f"Bonnet {'opened' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Bonnet: {'open' if self.vehicle_state['bonnet'] else 'closed'}")
        else:
            self.speak("Bonnet command not understood (open/close).")

    def handle_door_command(self, command):
        door_pos = None
        action = None

        if 'front left' in command:
            door_pos = 'front_left'
        elif 'front right' in command:
            door_pos = 'front_right'
        elif 'rear left' in command:
            door_pos = 'rear_left'
        elif 'rear right' in command:
            door_pos = 'rear_right'
        elif 'all' in command:
            door_pos = 'all'

        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if door_pos and action is not None:
            if door_pos == 'all':
                for door in self.vehicle_state['doors']:
                    if self.vehicle_state['doors'][door] == action:
                        self.speak(f"The {door.replace('_', ' ')} door is already {'open' if action else 'closed'}.")
                    else:
                        self.vehicle_state['doors'][door] = action
                        self.speak(f"All doors are now {'open' if action else 'closed'}.")
                if self.simulation_mode:
                    print(f"[SIM] Doors state: {self.vehicle_state['doors']}")
            else:
                if self.vehicle_state['doors'][door_pos] == action:
                    self.speak(f"The {door_pos.replace('_', ' ')} door is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['doors'][door_pos] = action
                    self.speak(f"The {door_pos.replace('_', ' ')} door is now {'open' if action else 'closed'}.")
                    if self.simulation_mode:
                        print(f"[SIM] Doors state: {self.vehicle_state['doors']}")
        else:
            self.speak("Door command not understood. Please specify which door (front left/front right/rear left/rear right/all) and action (open/close).")
    
if __name__ == "__main__":
    print("Vehicle Voice Control System - Improved Version")
    print("Initializing...\n")
    
    # Try to auto-select microphone, or specify index manually
    vvc = VehicleVoiceControl(simulation_mode=True, microphone_index=None)
    vvc.activate()
    
    
    
    
    
import pyttsx3
import speech_recognition as sr
import time
import sys
# import pvporcupine
import pyaudio
import struct
import wave
from collections import deque

if sys.platform.startswith('win'):
    import msvcrt
else:
    def kbhit(): return False
    def getch(): return None

class VehicleVoiceControl:
    def __init__(self, simulation_mode=True, microphone_index=13):  # Changed default to 13 based on your list
        self.simulation_mode = simulation_mode
        self.engine = pyttsx3.init()
        
        # Enhanced recognizer configuration
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 3000
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.15
        self.recognizer.dynamic_energy_ratio = 1.5
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.3
        
        self.microphone_index = microphone_index
        self.microphone = None
        
        print("\nAvailable Microphones:")
        for i, name in enumerate(sr.Microphone.list_microphone_names()):
            print(f"{i}: {name}")
        
        try:
            self.microphone = sr.Microphone(device_index=self.microphone_index)
            print(f"\nUsing microphone index {self.microphone_index}: {sr.Microphone.list_microphone_names()[self.microphone_index]}")
        except Exception as e:
            print(f"Microphone initialization error: {e}")
            self.microphone = None

        self.is_active = False
        self.running = True
        self.wake_word = "hello rover"
        self.wake_word_alternatives = ["hello rova", "hello roma", "hello ruby"]  # Common mishearings
        
        # Porcupine configuration
        self.porcupine = None
        self.pa = None
        self.audio_stream = None
        self.porcupine_keyword_path = 'Hello_Rover.ppn'
        self.porcupine_access_key = 'cx5JYGQPTe7IREgOZNBVQUohISg9s1Sc+4v4CQHHyPqIhrW1SgR5Aw=='
        self.porcupine_sensitivity = 0.65  # Adjusted sensitivity
        
        # Speech recognition history for context
        self.speech_history = deque(maxlen=5)
        
        self._setup_porcupine()
        self.setup_voice()

        # Rest of your initialization remains the same...
        # [Previous vehicle state and command mappings code]
        # Vehicle state
        self.vehicle_state = {
            'windows': {'front_left': False, 'front_right': False,
                        'rear_left': False, 'rear_right': False},
            'sunroof': False,
            'speed': 0,
            'direction': 'straight',
            'side_mirrors': {'left': False, 'right': False},
            'headlights': False,
            'boot': False,
            'bonnet': False,
            'doors': {'front_left': False, 'front_right': False,
                      'rear_left': False, 'rear_right': False}
        }

        # Command mappings
        self.command_mappings = {
            'window': self.handle_window_command,
            'sunroof': self.handle_sunroof_command,
            'speed': self.handle_speed_command,
            'turn': self.handle_turn_command,
            'mirror': self.handle_mirror_command,
            'headlight': self.handle_headlight_command,
            'boot': self.handle_boot_command,
            'bonnet': self.handle_bonnet_command,
            'door': self.handle_door_command,
            'terminate': self.handle_terminate_command
        }


    def _setup_porcupine(self):
        """Initialize Porcupine with better error handling"""
        try:
            # self.porcupine = pvporcupine.create(
            #     access_key=self.porcupine_access_key,
            #     keyword_paths=[self.porcupine_keyword_path],
            #     sensitivities=[self.porcupine_sensitivity]
            # )
            self.pa = pyaudio.PyAudio()
            self.audio_stream = self.pa.open(
                rate=self.porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.porcupine.frame_length,
                input_device_index=self.microphone_index
            )
            print(f"Porcupine initialized with sample rate: {self.porcupine.sample_rate}")
        except Exception as e:
            print(f"Porcupine initialization failed: {e}")
            self.porcupine = None

    def listen_for_wake_word(self):
        """Enhanced wake word detection with multiple strategies"""
        print(f"\nListening for wake word: '{self.wake_word}' (Press ESC to quit)")
        
        # Calibrate microphone first
        if self.microphone:
            with self.microphone as source:
                print("Calibrating microphone for ambient noise...")
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
                print("Calibration complete")
        
        while self.running and not self.is_active:
            # Strategy 1: Porcupine wake word detection
            if self.porcupine and self.audio_stream:
                try:
                    pcm = self.audio_stream.read(self.porcupine.frame_length)
                    pcm = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                    if self.porcupine.process(pcm) == 0:
                        print("Wake word detected via Porcupine!")
                        self.is_active = True
                        self.speak("Yes?")
                        break
                except Exception as e:
                    print(f"Porcupine error: {e}")
            
            # Strategy 2: Enhanced speech recognition with context
            if self.microphone and not self.is_active:
                try:
                    with self.microphone as source:
                        print("Listening... (speak clearly)")
                        audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=3)
                        
                        # Save audio to file for debugging
                        with wave.open("last_command.wav", "wb") as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(44100)
                            wf.writeframes(audio.get_wav_data())
                        
                        # Use Google Speech Recognition with hints
                        text = self.recognizer.recognize_google(
                            audio,
                            language="en-US",
                            show_all=False,
                            pfilter=0,  # Profanity filter off
                            with_confidence=False
                        ).lower()
                        
                        print(f"Heard: {text}")
                        self.speech_history.append(text)
                        
                        # Check for wake word or common variations
                        if (self.wake_word in text or 
                            any(alt in text for alt in self.wake_word_alternatives) or
                            ("hello" in text and "ro" in text)):  # Catches "rova", "roma", etc.
                            print("Wake word detected via speech recognition!")
                            self.is_active = True
                            self.speak("Yes?")
                            break
                            
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    print("Could not understand audio")
                    continue
                except Exception as e:
                    print(f"Recognition error: {e}")
            
            # Check for ESC key
            if sys.platform.startswith('win') and msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                self.running = False
                break

        if self.is_active:
            self.main_loop()
        else:
            self.deactivate()

    # [Rest of your existing methods...]
    def main_loop(self):
        """Main command processing loop"""
        if not self.microphone or not self.running:
            return

        print("\nVoice control active. Listening for commands...")
        with self.microphone as source:
            while self.running and self.is_active:
                try:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)
                    command = self.recognizer.recognize_google(audio).lower()
                    print(f"Command: {command}")
                    self.process_command(command)
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    self.speak("Sorry, I didn't catch that.")
                except Exception as e:
                    print(f"Command error: {e}")
                    self.speak("There was an error processing your command.")
                
                if sys.platform.startswith('win') and msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                    self.is_active = False
                    self.speak("Returning to wake word mode.")
                    break

        if self.running and not self.is_active:
            self.listen_for_wake_word()
        else:
            self.deactivate()

    def process_command(self, command):
        """Process voice commands"""
        if not command:
            return

        command = command.lower()
        
        if 'exit' in command:
            self.is_active = False
            self.speak("Going back to wake word mode.")
        elif 'terminate' in command:
            self.speak("Shutting down system.")
            self.running = False
        else:
            handled = False
            for keyword, handler in self.command_mappings.items():
                if keyword in command:
                    handler(command)
                    handled = True
                    break
            if not handled:
                self.speak("I didn't understand that command.")

    def handle_terminate_command(self, command):
        """Handles the terminate command."""
        if 'terminate' in command:
            self.speak("Terminating voice control system.")
            self.running = False

    # Command handlers with state checking and confirmation
    def handle_window_command(self, command):
        window_pos = None
        action = None

        if 'front left' in command:
            window_pos = 'front_left'
        elif 'front right' in command:
            window_pos = 'front_right'
        elif 'rear left' in command:
            window_pos = 'rear_left'
        elif 'rear right' in command:
            window_pos = 'rear_right'
        elif 'all' in command:
            window_pos = 'all'

        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if window_pos and action is not None:
            if window_pos == 'all':
                for window in self.vehicle_state['windows']:
                    if self.vehicle_state['windows'][window] == action:
                        self.speak(f"The {window.replace('_', ' ')} window is already {'open' if action else 'closed'}.")
                    else:
                        self.vehicle_state['windows'][window] = action
                        self.speak(f"All windows are now {'open' if action else 'closed'}.")
                if self.simulation_mode:
                    print(f"[SIM] Windows state: {self.vehicle_state['windows']}")
            else:
                if self.vehicle_state['windows'][window_pos] == action:
                    self.speak(f"The {window_pos.replace('_', ' ')} window is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['windows'][window_pos] = action
                    self.speak(f"The {window_pos.replace('_', ' ')} window is now {'open' if action else 'closed'}.")
                    if self.simulation_mode:
                        print(f"[SIM] Windows state: {self.vehicle_state['windows']}")
        else:
            self.speak("Window command not understood. Please specify which window and action (open/close).")

    def handle_sunroof_command(self, command):
        if 'open' in command:
            if self.vehicle_state['sunroof']:
                self.speak("Sunroof is already open.")
            else:
                self.vehicle_state['sunroof'] = True
                self.speak("Sunroof opened.")
        elif 'close' in command:
            if not self.vehicle_state['sunroof']:
                self.speak("Sunroof is already closed.")
            else:
                self.vehicle_state['sunroof'] = False
                self.speak("Sunroof closed.")

        if self.simulation_mode:
            print(f"[SIM] Sunroof state: {self.vehicle_state['sunroof']}")

    def handle_speed_command(self, command):
        if 'increase' in command or 'speed up' in command or 'accelerate' in command:
            self.vehicle_state['speed'] += 10
            self.speak(f"Increasing speed to {self.vehicle_state['speed']} km/h.")
        elif 'decrease' in command or 'slow down' in command or 'decelerate' in command:
            self.vehicle_state['speed'] = max(0, self.vehicle_state['speed'] - 10)
            self.speak(f"Decreasing speed to {self.vehicle_state['speed']} km/h.")
        elif 'stop' in command:
            self.vehicle_state['speed'] = 0
            self.speak("Vehicle stopped.")

        if self.simulation_mode:
            print(f"[SIM] Speed: {self.vehicle_state['speed']} km/h")

    def handle_turn_command(self, command):
        if 'right' in command:
            if self.vehicle_state['direction'] == 'right':
                self.speak("Already turning right.")
            else:
                self.vehicle_state['direction'] = 'right'
                self.speak("Turning right.")
        elif 'left' in command:
            if self.vehicle_state['direction'] == 'left':
                self.speak("Already turning left.")
            else:
                self.vehicle_state['direction'] = 'left'
                self.speak("Turning left.")
        elif 'straight' in command:
            if self.vehicle_state['direction'] == 'straight':
                self.speak("Already going straight.")
            else:
                self.vehicle_state['direction'] = 'straight'
                self.speak("Going straight.")

        if self.simulation_mode:
            print(f"[SIM] Direction: {self.vehicle_state['direction']}")

    def handle_mirror_command(self, command):
        mirror_pos = None
        action = None

        if 'left' in command:
            mirror_pos = 'left'
        elif 'right' in command:
            mirror_pos = 'right'
        elif 'both' in command:
            mirror_pos = 'both'

        if 'open' in command or 'extend' in command:
            action = True
        elif 'close' in command or 'fold' in command:
            action = False

        if mirror_pos and action is not None:
            if mirror_pos == 'both':
                changed = False
                if self.vehicle_state['side_mirrors']['left'] != action:
                    self.vehicle_state['side_mirrors']['left'] = action
                    changed = True
                if self.vehicle_state['side_mirrors']['right'] != action:
                    self.vehicle_state['side_mirrors']['right'] = action
                    changed = True
                if changed:
                    self.speak(f"Both mirrors are now {'open' if action else 'closed'}.")
                else:
                    self.speak(f"Both mirrors are already {'open' if action else 'closed'}.")
            else:
                if self.vehicle_state['side_mirrors'][mirror_pos] == action:
                    self.speak(f"The {mirror_pos} mirror is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['side_mirrors'][mirror_pos] = action
                    self.speak(f"The {mirror_pos} mirror is now {'open' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Mirrors state: {self.vehicle_state['side_mirrors']}")
        else:
            self.speak("Mirror command not understood. Please specify which mirror (left/right/both) and action (open/close).")

    def handle_headlight_command(self, command):
        action = None
        if 'on' in command:
            action = True
        elif 'off' in command:
            action = False

        if action is not None:
            if self.vehicle_state['headlights'] == action:
                self.speak(f"Headlights are already {'on' if action else 'off'}.")
            else:
                self.vehicle_state['headlights'] = action
                self.speak(f"Headlights turned {'on' if action else 'off'}.")

            if self.simulation_mode:
                print(f"[SIM] Headlights: {'on' if self.vehicle_state['headlights'] else 'off'}")
        else:
            self.speak("Headlight command not understood (on/off).")

    def handle_boot_command(self, command):
        action = None
        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if action is not None:
            if self.vehicle_state['boot'] == action:
                self.speak(f"Boot is already {'open' if action else 'closed'}.")
            else:
                self.vehicle_state['boot'] = action
                self.speak(f"Boot {'opened' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Boot: {'open' if self.vehicle_state['boot'] else 'closed'}")
        else:
            self.speak("Boot command not understood (open/close).")

    def handle_bonnet_command(self, command):
        action = None
        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if action is not None:
            if self.vehicle_state['bonnet'] == action:
                self.speak(f"Bonnet is already {'open' if action else 'closed'}.")
            else:
                self.vehicle_state['bonnet'] = action
                self.speak(f"Bonnet {'opened' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Bonnet: {'open' if self.vehicle_state['bonnet'] else 'closed'}")
        else:
            self.speak("Bonnet command not understood (open/close).")

    def handle_door_command(self, command):
        door_pos = None
        action = None

        if 'front left' in command:
            door_pos = 'front_left'
        elif 'front right' in command:
            door_pos = 'front_right'
        elif 'rear left' in command:
            door_pos = 'rear_left'
        elif 'rear right' in command:
            door_pos = 'rear_right'
        elif 'all' in command:
            door_pos = 'all'

        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if door_pos and action is not None:
            if door_pos == 'all':
                for door in self.vehicle_state['doors']:
                    if self.vehicle_state['doors'][door] == action:
                        self.speak(f"The {door.replace('_', ' ')} door is already {'open' if action else 'closed'}.")
                    else:
                        self.vehicle_state['doors'][door] = action
                        self.speak(f"All doors are now {'open' if action else 'closed'}.")
                if self.simulation_mode:
                    print(f"[SIM] Doors state: {self.vehicle_state['doors']}")
            else:
                if self.vehicle_state['doors'][door_pos] == action:
                    self.speak(f"The {door_pos.replace('_', ' ')} door is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['doors'][door_pos] = action
                    self.speak(f"The {door_pos.replace('_', ' ')} door is now {'open' if action else 'closed'}.")
                    if self.simulation_mode:
                        print(f"[SIM] Doors state: {self.vehicle_state['doors']}")
        else:
            self.speak("Door command not understood. Please specify which door (front left/front right/rear left/rear right/all) and action (open/close).")

if __name__ == "__main__":
    print("Enhanced Vehicle Voice Control System")
    print("Initializing with improved speech recognition...\n")
    
    # Use microphone index 13 (Realtek HD Audio Mic input) from your list
    vvc = VehicleVoiceControl(simulation_mode=True, microphone_index=13)
    vvc.activate()
      # The activate method starts the wake word listening loop, and termination
    # is handled within that loop and the main command processing loop.
    # The program will exit when self.running is set to False.
    # No further code needs to be generated here as the main logic for
    # activation, wake word detection, command processing, and termination
    # is already implemented in the VehicleVoiceControl class and the
    # activate() method call. The program will continue to run until the
    # 'terminate' command is spoken or the ESC key is pressed (on Windows).
    
    
    
    #--------------Authentication---------------------------#
    
    import os
import cv2
import face_recognition
import numpy as np
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
import threading
import smtplib
from email.mime.text import MIMEText
import pyttsx3
import winsound
import can
from gesture_recognizer import GestureRecognizer
import random
import string
from datetime import datetime, timedelta

# os.environ['TF_CPP_MIN_LOG_LEVEL'] = '0'  # Show all TensorFlow messages

# ==== Configuration ====
AUTHENTICATION_THRESHOLD = 0.3
UNAUTHORIZED_DETECTION_INTERVAL = 5
NO_AUTHORIZED_FACE_INTERVAL = 10
ALERT_COOLDOWN = 60
THEFT_DETECTION_ENABLED = True
ENGINE_TRIGGER_ENABLED = True
AUTHORIZATION_DELAY = 5
DISPLAY_AUTHORIZATION_TEXT = True
UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"
OTP_LENGTH = 6
OTP_VALID_MINUTES = 5
DEFAULT_TEMP_AUTH_DURATION_HOURS = 24
MIN_TEMP_AUTH_MINUTES = 15  # Minimum 15 minute authorization
MAX_TEMP_AUTH_DAYS = 7      # Maximum 7 days authorization

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_EMAIL = "email"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

last_alert_time = 0
engine_started = False
unauthorized_alarm_active = False

# ==== Setup MySQL Connection ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
        return None

def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql():
    known_encodings = []
    known_names_auth = []
    known_emails = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} 
                            FROM {DATABASE_TABLE_USERS} u 
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
                            ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
            cursor.execute(query)
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                email = row[1]
                encoding_bytes = row[2]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
                known_emails.append(email)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails

class VehicleControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.connected = False
        self.engine_running = False
        self.vehicle_speed = 0  # km/h
        
    def connect(self):
        """Connect to vehicle systems"""
        try:
            if self.simulation_mode:
                print("[SIM] Connected to vehicle systems")
            else:
                pass
            self.connected = True
            return True
        except Exception as e:
            print(f"Connection failed: {str(e)}")
            return False
    
    def stop_engine(self):
        """Graceful engine stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] Stopping engine gracefully")
                if self.vehicle_speed > 0:
                    print("[SIM] First slowing down vehicle...")
                    self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Engine stop failed: {str(e)}")
            return False
    
    def emergency_stop(self):
        """Immediate safety stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] EMERGENCY STOP ACTIVATED")
                print("[SIM] Engaging parking brake")
                self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Emergency stop failed: {str(e)}")
            return False
    
    def get_status(self):
        """Return vehicle status"""
        return {
            'connected': self.connected,
            'engine_running': self.engine_running,
            'speed': self.vehicle_speed,
            'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
        }


class SDVFaceAuthGUI(tk.Tk):
    def __init__(self, simulation_mode=True):
        super().__init__()
        self.title("SDV Continuous Face Authentication")
        self.geometry("1000x800")  # Larger initial window size
        self.resizable(True, True)  # Make window resizable
        self.minsize(800, 600)     # Set minimum window size
        
        # Configure grid weights for resizing
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Create main container frame
        self.main_frame = ttk.Frame(self)
        self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # Create paned window for resizable split
        self.paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.paned_window.grid(row=0, column=0, sticky="nsew")
        
        # Left pane for camera feed
        self.left_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.left_pane, weight=1)
        
        # Right pane for controls
        self.right_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.right_pane, weight=1)
        
        # Initialize gesture recognizer
        try:
            self.gesture_recognizer = GestureRecognizer()
            self.gesture_actions = {
                "volume_up": self.increase_volume,
                "volume_down": self.decrease_volume,
                "zoom_in": self.zoom_in,
                "zoom_out": self.zoom_out
            }
        except Exception as e:
            print(f"Gesture recognizer init failed: {e}")
            self.gesture_recognizer = None
        
        # Voice Engine Initialization
        self.engine = pyttsx3.init()
        self.voices = self.engine.getProperty('voices')
        
        # Set female voice if available
        female_voice_id = None
        for voice in self.voices:
            if hasattr(voice, 'gender') and voice.gender == 'female':
                female_voice_id = voice.id
                break
            elif 'female' in voice.name.lower():
                female_voice_id = voice.id
                break
        
        if female_voice_id:
            self.engine.setProperty('voice', female_voice_id)

        # Face Recognition Initialization
        self.known_encodings, self.known_names, self.known_emails = load_authorized_encodings_from_mysql()
        self.AUTHORIZED_NAMES = set(self.known_names)
        
        # State Variables
        self.authorized_present = False
        self.unauthorized_detected = False
        self.last_unauthorized_check = time.time()
        self.last_no_authorized_check = time.time()
        self.engine_started = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
        self.last_unauthorized_alert_time = 0
        self.ALERT_COOLDOWN = 300
        
        # OTP System Variables
        self.current_otp = None
        self.otp_expiry = None
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        
        # New Vehicle Control Variables
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180  # 3 minutes in seconds
        
        # Initialize Systems
        try:
            if self.simulation_mode:
                print("[SIM] Vehicle control system initialized")
            else:
                pass
            self.vehicle_connected = True
        except Exception as e:
            print(f"Vehicle control init failed: {str(e)}")
            self.vehicle_connected = False

        # Initialize Camera
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Create UI
        self.create_widgets()
        self.create_otp_widgets()
        self.update_frame()

    def create_widgets(self):
        # Camera feed in left pane
        self.camera_frame = ttk.LabelFrame(self.left_pane, text="Camera Feed", padding=10)
        self.camera_frame.pack(fill=tk.BOTH, expand=True)
        
        self.camera_label = ttk.Label(self.camera_frame)
        self.camera_label.pack(fill=tk.BOTH, expand=True)
        
        # Status information in right pane
        self.status_frame = ttk.LabelFrame(self.right_pane, text="System Status", padding=10)
        self.status_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.status_label = ttk.Label(self.status_frame, text="System Initialized. Waiting for authorized person.")
        self.status_label.pack(pady=5, anchor="w")
        
        self.alert_indicator = ttk.Label(self.status_frame, text="", font=("Arial", 16, "bold"))
        self.alert_indicator.pack(pady=5, anchor="w")
        
        # Vehicle status
        self.vehicle_status_label = ttk.Label(self.status_frame, 
                                           text="Vehicle Status: Disconnected", 
                                           font=('Arial', 10))
        self.vehicle_status_label.pack(pady=5, anchor="w")
        
        # Emergency button
        self.emergency_btn = ttk.Button(
            self.status_frame, 
            text="EMERGENCY STOP", 
            command=self.emergency_stop,
            style='Emergency.TButton'
        )
        self.emergency_btn.pack(pady=10, fill=tk.X)
        
        # Configure Button Style
        style = ttk.Style()
        style.configure('Emergency.TButton', foreground='blue', background='red', font=('Arial', 12, 'bold'))

    def create_otp_widgets(self):
        """Create OTP management controls"""
        # OTP Frame
        self.otp_frame = ttk.LabelFrame(self.right_pane, text="Temporary Authorization", padding=10)
        self.otp_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Duration Selection
        self.duration_frame = ttk.Frame(self.otp_frame)
        self.duration_frame.pack(pady=5, fill=tk.X)
        
        self.duration_label = ttk.Label(self.duration_frame, text="Authorization Duration:")
        self.duration_label.pack(side=tk.LEFT)
        
        self.duration_var = tk.StringVar(value=str(DEFAULT_TEMP_AUTH_DURATION_HOURS))
        self.duration_entry = ttk.Entry(self.duration_frame, width=5, textvariable=self.duration_var)
        self.duration_entry.pack(side=tk.LEFT, padx=5)
        
        self.duration_unit = ttk.Label(self.duration_frame, text="hours (0.25-168)")
        self.duration_unit.pack(side=tk.LEFT)
        
        # Generate OTP Button
        self.generate_btn = ttk.Button(
            self.otp_frame,
            text="Generate Temporary Access Code",
            command=self.generate_otp
        )
        self.generate_btn.pack(pady=5, fill=tk.X)
        
        # OTP Entry for temporary users
        self.otp_label = ttk.Label(self.otp_frame, text="Enter Access Code:")
        self.otp_label.pack(pady=5, anchor="w")
        
        self.otp_entry = ttk.Entry(self.otp_frame, width=15)
        self.otp_entry.pack(pady=5, fill=tk.X)
        
        self.verify_btn = ttk.Button(
            self.otp_frame,
            text="Verify Code",
            command=self.verify_otp
        )
        self.verify_btn.pack(pady=5, fill=tk.X)
        
        # OTP Status Display
        self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
        self.otp_status.pack(pady=5, anchor="w")

    def generate_otp(self):
        """Generate and send OTP to owner's email with custom duration"""
        if not self.known_emails:
            messagebox.showerror("Error", "No registered email found for owner")
            return
            
        try:
            duration_hours = float(self.duration_var.get())
            if duration_hours < MIN_TEMP_AUTH_MINUTES/60:
                messagebox.showerror("Error", f"Minimum duration is {MIN_TEMP_AUTH_MINUTES} minutes")
                return
            if duration_hours > MAX_TEMP_AUTH_DAYS*24:
                messagebox.showerror("Error", f"Maximum duration is {MAX_TEMP_AUTH_DAYS} days")
                return
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number for duration")
            return
        
        # Generate random OTP
        self.current_otp = ''.join(random.choices(string.digits, k=OTP_LENGTH))
        duration_minutes = int(duration_hours * 60)
        self.otp_expiry = datetime.now() + timedelta(minutes=duration_minutes)
        
        # Send email
        owner_email = self.known_emails[0]
        subject = "Your SDV Temporary Access Code"
        body = f"""Your temporary access code is: {self.current_otp}
        
This code grants vehicle access for {duration_hours:.1f} hours (until {self.otp_expiry.strftime('%Y-%m-%d %H:%M:%S')}).

Share this code with the person you want to grant temporary access to your vehicle."""
        
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = owner_email

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [owner_email], msg.as_string())
                
            self.otp_status.config(
                text=f"Access code sent to {owner_email}. Valid for {duration_hours:.1f} hours",
                foreground="green"
            )
            messagebox.showinfo("Code Generated", 
                            f"Temporary access code sent to your email. Valid for {duration_hours:.1f} hours.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send email: {e}")
            self.current_otp = None
            self.otp_expiry = None

    def verify_otp(self):
        """Verify entered OTP for temporary access"""
        entered_otp = self.otp_entry.get().strip()
        
        if not entered_otp:
            messagebox.showerror("Error", "Please enter an access code")
            return
            
        if not self.current_otp or datetime.now() > self.otp_expiry:
            messagebox.showerror("Error", "No valid code exists or code has expired")
            self.otp_status.config(text="Code expired", foreground="red")
            return
            
        if entered_otp == self.current_otp:
            # Grant temporary authorization
            self.temp_authorized = True
            remaining_time = self.otp_expiry - datetime.now()
            hours = remaining_time.total_seconds() / 3600
            
            # Update status
            self.otp_status.config(
                text=f"Temporary Access Granted - Valid for {hours:.1f} hours", 
                foreground="green"
            )
            self.status_label.config(text="Temporary Access Authorized! You can now start the car.")
            self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
            # Announce
            self.engine.say(f"Temporary access authorized for {hours:.1f} hours. You can now start the car.")
            self.engine.runAndWait()
            
            # Set expiration timer (convert hours to milliseconds)
            self.after(int(hours * 3600 * 1000), self.revoke_temp_access)
            
            messagebox.showinfo("Success", f"Access granted for {hours:.1f} hours")
        else:
            messagebox.showerror("Error", "Invalid access code")
            self.otp_status.config(text="Invalid code", foreground="red")
            
    def revoke_temp_access(self):
        """Revoke temporary access after expiration"""
        if self.temp_authorized:
            self.temp_authorized = False
            self.AUTHORIZED_NAMES.discard(self.temp_authorized_name)
            self.current_otp = None
            self.otp_expiry = None
            
            self.otp_status.config(text="Temporary access expired", foreground="red")
            
            if not self.authorized_present:
                self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
                self.alert_indicator.config(text="", foreground="")
                
                # Stop engine if running
                if self.engine_started:
                    self.emergency_stop()
                    
                self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
                self.engine.runAndWait()

    def send_alert_email(self, subject, body):
        global last_alert_time
        current_time = time.time()
        
        if not EMAIL_ENABLED:
            return
            
        if current_time - last_alert_time <= ALERT_COOLDOWN:
            return
            
        if not self.known_emails:
            print("No registered emails found for alerts")
            return

        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = self.known_emails[0]  # Send to first registered user

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
            print(f"Alert email sent to {msg['To']}")
            last_alert_time = current_time
        except Exception as e:
            print(f"Error sending email: {e}")
            
    def enable_gesture_control(self):
        """Enable gesture control after authorization"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(True)
            self.gesture_recognizer.enable_zoom_control(True)
            print("Gesture control enabled")

    def disable_gesture_control(self):
        """Disable gesture control"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(False)
            self.gesture_recognizer.enable_zoom_control(False)
            print("Gesture control disabled")

    def increase_volume(self):
        """Handle volume up gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume increased (thumb_up gesture detected)")
            self.status_label.config(text="Volume increased")
            self.engine.say("Volume increased")
            self.engine.runAndWait()

    def decrease_volume(self):
        """Handle volume down gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume decreased (thumb_down gesture detected)")
            self.status_label.config(text="Volume decreased")
            self.engine.say("Volume decreased")
            self.engine.runAndWait() 
    
    def zoom_in(self):
        """Handle zoom in gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom in gesture detected")
            self.status_label.config(text="Zooming in")
            self.engine.say("Zooming in")
            self.engine.runAndWait()

    def zoom_out(self):
        """Handle zoom out gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom out gesture detected")
            self.status_label.config(text="Zooming out")
            self.engine.say("Zooming out")
            self.engine.runAndWait()       

    def trigger_engine_start(self):
        global engine_started
        if ENGINE_TRIGGER_ENABLED and not engine_started:
            if DISPLAY_AUTHORIZATION_TEXT:
                self.status_label.config(text="User Authorized! You can now start the car.")
                self.alert_indicator.config(text="AUTHORIZED", foreground="green")
            
            self.engine.say("User Authorized! You can now start the car.")
            self.engine.runAndWait()
            engine_started = True
            self.engine_started = True
            
            # Enable gesture control
            self.enable_gesture_control()
            
            # Update vehicle status
            if self.simulation_mode:
                print("[SIM] Vehicle engine started")
            else:
                pass

    def play_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if not unauthorized_alarm_active:
            try:
                winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
                unauthorized_alarm_active = True
                threading.Timer(5, self.stop_unauthorized_alarm).start()
            except Exception as e:
                print(f"Error playing sound: {e}")

    def stop_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            unauthorized_alarm_active = False

    def emergency_stop(self):
        """Immediately stop the vehicle"""
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
            self.vehicle_stop_timer = None

        if self.simulation_mode:
            print("[SIM] EMERGENCY STOP ACTIVATED")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()  # Disable gesture control
        self.status_label.config(text="EMERGENCY STOP ACTIVATED!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        self.play_unauthorized_alarm()
        
        self.send_alert_email(
            "SDV Emergency Stop Activated",
            f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def stop_vehicle(self):
        """Stop the vehicle after detection threshold"""
        self.vehicle_stop_timer = None  # Reset the timer identifier

        if self.simulation_mode:
            print("[SIM] Stopping vehicle due to unauthorized access")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()  # Disable gesture control
        self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        
        self.send_alert_email(
            "SDV Vehicle Stopped",
            f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame")
            self.after(30, self.update_frame)
            return

        frame = cv2.flip(frame, 1)
        enhanced_frame = enhance_face(frame)
        
        # Reduce frame size for display (adjust based on window size)
        window_width = self.winfo_width()
        if window_width < 900:
            display_size = (480, 360)  # Smaller size for smaller windows
        else:
            display_size = (640, 480)  # Standard size
        
        display_frame = cv2.resize(enhanced_frame, display_size)
        
        # Gesture recognition and action
        if self.gesture_recognizer:
            try:
                processed_frame, current_gesture = self.gesture_recognizer.process_frame(display_frame)
                if current_gesture and current_gesture in self.gesture_actions:
                    self.gesture_actions[current_gesture]()
            except Exception as e:
                print(f"Gesture recognition error: {e}")
                processed_frame = display_frame
        else:
            processed_frame = display_frame
        
        # Convert to RGB for face recognition
        rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        found_authorized = False
        found_unauthorized = False
        current_authorized_name = None
        current_time = time.time()
        any_face_detected = len(face_locations) > 0

        # Face detection and processing - DRAW ON THE PROCESSED FRAME
        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            if self.known_encodings:
                matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
                face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                best_match_index = np.argmin(face_distances)

                if matches[best_match_index]:
                    distance = face_distances[best_match_index]
                    name = self.known_names[best_match_index]

                    if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
                        found_authorized = True
                        current_authorized_name = name
                        print(f"[INFO] Authorized: {name}")
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                        cv2.putText(processed_frame, f"Authorized: {name}", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                        # Reset unauthorized counter
                        self.unauthorized_detection_count = 0
                        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
                            self.after_cancel(self.vehicle_stop_timer)
                            self.vehicle_stop_timer = None
                            print("[SECURITY] Vehicle stop canceled - authorized user detected")
                    else:
                        # Check if temporary authorized
                        if self.temp_authorized:
                            # Grant access to any face while temp authorized
                            found_authorized = True
                            current_authorized_name = self.temp_authorized_name
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
                            cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
                                       (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
                        else:
                            found_unauthorized = True
                            print("[ALERT] Unauthorized access attempt detected!")
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                            cv2.putText(processed_frame, "Unauthorized", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                else:
                    # Check if temporary authorized
                    if self.temp_authorized:
                        # Grant access to any face while temp authorized
                        found_authorized = True
                        current_authorized_name = self.temp_authorized_name
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
                        cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
                                   (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
                    else:
                        found_unauthorized = True
                        print("[ALERT] Unknown face detected!")
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(processed_frame, "Unknown", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
            else:
                found_unauthorized = True
                print("[WARNING] No authorized users loaded from database.")
                cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                cv2.putText(processed_frame, "No auth users", (left + 6, bottom - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        self.authorized_present = found_authorized

        # Update face detection time for inactivity check
        if any_face_detected:
            self.last_face_detection_time = current_time
        else:
            # Check for 48-hour inactivity
            idle_duration = current_time - self.last_face_detection_time
            if idle_duration > self.IDLE_ALERT_THRESHOLD:
                self.send_alert_email(
                    "SDV Inactivity Alert",
                    f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
                )
                self.last_face_detection_time = current_time

        # Handle authorized user flow
        if found_authorized:
            self.stop_unauthorized_alarm()
            if self.authorization_start_time == 0:
                self.authorization_announced = False
                self.authorization_start_time = current_time
            elif current_time - self.authorization_start_time >= AUTHORIZATION_DELAY:
                if not self.engine_started:
                    self.trigger_engine_start()
                if not self.authorization_announced:
                    self.status_label.config(text="User Authorized! You can now start the car.")
                    self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                    self.authorization_announced = True
            else:
                self.status_label.config(text=f"Authorized: {current_authorized_name}. Verifying...")
                self.alert_indicator.config(text="VERIFYING...", foreground="blue")
        else:
            self.authorization_start_time = 0

        # Handle unauthorized detection
        if found_unauthorized:
            self.unauthorized_detected = True
            self.status_label.config(text="WARNING: Unauthorized person detected!")
            self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
            self.play_unauthorized_alarm()

            # Increment counter and check for threshold
            self.unauthorized_detection_count += 1
            print(f"[ALERT] Unauthorized detection count: {self.unauthorized_detection_count}")

            if THEFT_DETECTION_ENABLED and self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
                # Send alert immediately on 3rd detection
                self.send_alert_email(
                    "SDV Security Alert: Unauthorized Person Detected",
                    f"Unauthorized person detected 3 consecutive times at {time.strftime('%Y-%m-%d %H:%M:%S')}. Vehicle will stop in 3 minutes unless authorized user appears."
                )
                
                # Only schedule stop if not already scheduled
                if self.vehicle_stop_timer is None:
                    self.vehicle_stop_timer = self.after(self.EMERGENCY_STOP_DELAY * 1000, self.stop_vehicle)
                    print("[SECURITY] Vehicle stop scheduled in 3 minutes")
                
                self.unauthorized_detection_count = 0
                self.last_unauthorized_alert_time = current_time
                self.engine_started = False

        elif not found_unauthorized and not found_authorized:
            self.unauthorized_detected = False
            self.status_label.config(text="Waiting for authorized person...")
            self.alert_indicator.config(text="", foreground="")
            self.stop_unauthorized_alarm()

        # Update vehicle status display
        status_text = f"Vehicle Status: {'Connected' if self.vehicle_connected else 'Disconnected'} | "
        status_text += f"Engine: {'Running' if self.engine_started else 'Off'} | "
        status_text += f"Mode: {'SIMULATION' if self.simulation_mode else 'REAL'}"
        self.vehicle_status_label.config(text=status_text)

        # Display the processed frame
        img = Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
        imgtk = ImageTk.PhotoImage(image=img)
        self.camera_label.imgtk = imgtk
        self.camera_label.configure(image=imgtk)

        self.after(30, self.update_frame)

    def on_closing(self):
        """Cleanup when closing the application"""
        self.stop_unauthorized_alarm()
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
        self.cap.release()
        cv2.destroyAllWindows()
        self.destroy()

if __name__ == "__main__":
    app = SDVFaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
    
    
    #---------------------otp verification without face authentication-------------------------------#
    
import os
import cv2
import face_recognition
import numpy as np
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
import threading
import smtplib
from email.mime.text import MIMEText
import pyttsx3
import winsound
import can
from gesture_recognizer import GestureRecognizer
import random
import string
from datetime import datetime, timedelta

# os.environ['TF_CPP_MIN_LOG_LEVEL'] = '0'  # Show all TensorFlow messages

# ==== Configuration ====
AUTHENTICATION_THRESHOLD = 0.3
UNAUTHORIZED_DETECTION_INTERVAL = 5
NO_AUTHORIZED_FACE_INTERVAL = 10
ALERT_COOLDOWN = 60
THEFT_DETECTION_ENABLED = True
ENGINE_TRIGGER_ENABLED = True
AUTHORIZATION_DELAY = 5
DISPLAY_AUTHORIZATION_TEXT = True
UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"
OTP_LENGTH = 6
OTP_VALID_MINUTES = 5
DEFAULT_TEMP_AUTH_DURATION_HOURS = 24
MIN_TEMP_AUTH_MINUTES = 15  # Minimum 15 minute authorization
MAX_TEMP_AUTH_DAYS = 7      # Maximum 7 days authorization

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_EMAIL = "email"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

last_alert_time = 0
engine_started = False
unauthorized_alarm_active = False

# ==== Setup MySQL Connection ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
        return None

def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql():
    known_encodings = []
    known_names_auth = []
    known_emails = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} 
                            FROM {DATABASE_TABLE_USERS} u 
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
                            ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
            cursor.execute(query)
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                email = row[1]
                encoding_bytes = row[2]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
                known_emails.append(email)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails

class VehicleControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.connected = False
        self.engine_running = False
        self.vehicle_speed = 0  # km/h
        
    def connect(self):
        """Connect to vehicle systems"""
        try:
            if self.simulation_mode:
                print("[SIM] Connected to vehicle systems")
            else:
                pass
            self.connected = True
            return True
        except Exception as e:
            print(f"Connection failed: {str(e)}")
            return False
    
    def stop_engine(self):
        """Graceful engine stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] Stopping engine gracefully")
                if self.vehicle_speed > 0:
                    print("[SIM] First slowing down vehicle...")
                    self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Engine stop failed: {str(e)}")
            return False
    
    def emergency_stop(self):
        """Immediate safety stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] EMERGENCY STOP ACTIVATED")
                print("[SIM] Engaging parking brake")
                self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Emergency stop failed: {str(e)}")
            return False
    
    def get_status(self):
        """Return vehicle status"""
        return {
            'connected': self.connected,
            'engine_running': self.engine_running,
            'speed': self.vehicle_speed,
            'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
        }


class SDVFaceAuthGUI(tk.Tk):
    def __init__(self, simulation_mode=True):
        super().__init__()
        self.title("SDV Continuous Face Authentication")
        self.geometry("1000x800")  # Larger initial window size
        self.resizable(True, True)  # Make window resizable
        self.minsize(800, 600)     # Set minimum window size
        
        # Configure grid weights for resizing
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Create main container frame
        self.main_frame = ttk.Frame(self)
        self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # Create paned window for resizable split
        self.paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.paned_window.grid(row=0, column=0, sticky="nsew")
        
        # Left pane for camera feed
        self.left_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.left_pane, weight=1)
        
        # Right pane for controls
        self.right_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.right_pane, weight=1)
        
        # Initialize gesture recognizer
        try:
            self.gesture_recognizer = GestureRecognizer()
            self.gesture_actions = {
                "volume_up": self.increase_volume,
                "volume_down": self.decrease_volume,
                "zoom_in": self.zoom_in,
                "zoom_out": self.zoom_out
            }
        except Exception as e:
            print(f"Gesture recognizer init failed: {e}")
            self.gesture_recognizer = None
        
        # Voice Engine Initialization
        self.engine = pyttsx3.init()
        self.voices = self.engine.getProperty('voices')
        
        # Set female voice if available
        female_voice_id = None
        for voice in self.voices:
            if hasattr(voice, 'gender') and voice.gender == 'female':
                female_voice_id = voice.id
                break
            elif 'female' in voice.name.lower():
                female_voice_id = voice.id
                break
        
        if female_voice_id:
            self.engine.setProperty('voice', female_voice_id)

        # Face Recognition Initialization
        self.known_encodings, self.known_names, self.known_emails = load_authorized_encodings_from_mysql()
        self.AUTHORIZED_NAMES = set(self.known_names)
        
        # State Variables
        self.authorized_present = False
        self.unauthorized_detected = False
        self.last_unauthorized_check = time.time()
        self.last_no_authorized_check = time.time()
        self.engine_started = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
        self.last_unauthorized_alert_time = 0
        self.ALERT_COOLDOWN = 300
        
        # OTP System Variables
        self.current_otp = None
        self.otp_expiry = None
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        
        # New Vehicle Control Variables
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180  # 3 minutes in seconds
        
        # Initialize Systems
        try:
            if self.simulation_mode:
                print("[SIM] Vehicle control system initialized")
            else:
                pass
            self.vehicle_connected = True
        except Exception as e:
            print(f"Vehicle control init failed: {str(e)}")
            self.vehicle_connected = False

        # Initialize Camera
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Create UI
        self.create_widgets()
        self.create_otp_widgets()
        self.update_frame()

    def create_widgets(self):
        # Camera feed in left pane
        self.camera_frame = ttk.LabelFrame(self.left_pane, text="Camera Feed", padding=10)
        self.camera_frame.pack(fill=tk.BOTH, expand=True)
        
        self.camera_label = ttk.Label(self.camera_frame)
        self.camera_label.pack(fill=tk.BOTH, expand=True)
        
        # Status information in right pane
        self.status_frame = ttk.LabelFrame(self.right_pane, text="System Status", padding=10)
        self.status_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.status_label = ttk.Label(self.status_frame, text="System Initialized. Waiting for authorized person.")
        self.status_label.pack(pady=5, anchor="w")
        
        self.alert_indicator = ttk.Label(self.status_frame, text="", font=("Arial", 16, "bold"))
        self.alert_indicator.pack(pady=5, anchor="w")
        
        # Vehicle status
        self.vehicle_status_label = ttk.Label(self.status_frame, 
                                           text="Vehicle Status: Disconnected", 
                                           font=('Arial', 10))
        self.vehicle_status_label.pack(pady=5, anchor="w")
        
        # Emergency button
        self.emergency_btn = ttk.Button(
            self.status_frame, 
            text="EMERGENCY STOP", 
            command=self.emergency_stop,
            style='Emergency.TButton'
        )
        self.emergency_btn.pack(pady=10, fill=tk.X)
        
        # Configure Button Style
        style = ttk.Style()
        style.configure('Emergency.TButton', foreground='blue', background='red', font=('Arial', 12, 'bold'))

    def create_otp_widgets(self):
        """Create OTP management controls"""
        # OTP Frame
        self.otp_frame = ttk.LabelFrame(self.right_pane, text="Temporary Authorization", padding=10)
        self.otp_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Duration Selection
        self.duration_frame = ttk.Frame(self.otp_frame)
        self.duration_frame.pack(pady=5, fill=tk.X)
        
        self.duration_label = ttk.Label(self.duration_frame, text="Authorization Duration:")
        self.duration_label.pack(side=tk.LEFT)
        
        self.duration_var = tk.StringVar(value=str(DEFAULT_TEMP_AUTH_DURATION_HOURS))
        self.duration_entry = ttk.Entry(self.duration_frame, width=5, textvariable=self.duration_var)
        self.duration_entry.pack(side=tk.LEFT, padx=5)
        
        self.duration_unit = ttk.Label(self.duration_frame, text="hours (0.25-168)")
        self.duration_unit.pack(side=tk.LEFT)
        
        # Generate OTP Button
        self.generate_btn = ttk.Button(
            self.otp_frame,
            text="Generate Temporary Access Code",
            command=self.generate_otp
        )
        self.generate_btn.pack(pady=5, fill=tk.X)
        
        # OTP Entry for temporary users
        self.otp_label = ttk.Label(self.otp_frame, text="Enter Access Code:")
        self.otp_label.pack(pady=5, anchor="w")
        
        self.otp_entry = ttk.Entry(self.otp_frame, width=15)
        self.otp_entry.pack(pady=5, fill=tk.X)
        
        self.verify_btn = ttk.Button(
            self.otp_frame,
            text="Verify Code",
            command=self.verify_otp
        )
        self.verify_btn.pack(pady=5, fill=tk.X)
        
        # OTP Status Display
        self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
        self.otp_status.pack(pady=5, anchor="w")

    def generate_otp(self):
        """Generate and send OTP to owner's email with custom duration"""
        if not self.known_emails:
            messagebox.showerror("Error", "No registered email found for owner")
            return
            
        try:
            duration_hours = float(self.duration_var.get())
            if duration_hours < MIN_TEMP_AUTH_MINUTES/60:
                messagebox.showerror("Error", f"Minimum duration is {MIN_TEMP_AUTH_MINUTES} minutes")
                return
            if duration_hours > MAX_TEMP_AUTH_DAYS*24:
                messagebox.showerror("Error", f"Maximum duration is {MAX_TEMP_AUTH_DAYS} days")
                return
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number for duration")
            return
        
        # Generate random OTP
        self.current_otp = ''.join(random.choices(string.digits, k=OTP_LENGTH))
        duration_minutes = int(duration_hours * 60)
        self.otp_expiry = datetime.now() + timedelta(minutes=duration_minutes)
        
        # Send email
        owner_email = self.known_emails[0]
        subject = "Your SDV Temporary Access Code"
        body = f"""Your temporary access code is: {self.current_otp}
        
This code grants vehicle access for {duration_hours:.1f} hours (until {self.otp_expiry.strftime('%Y-%m-%d %H:%M:%S')}).

Share this code with the person you want to grant temporary access to your vehicle."""
        
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = owner_email

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [owner_email], msg.as_string())
                
            self.otp_status.config(
                text=f"Access code sent to {owner_email}. Valid for {duration_hours:.1f} hours",
                foreground="green"
            )
            messagebox.showinfo("Code Generated", 
                            f"Temporary access code sent to your email. Valid for {duration_hours:.1f} hours.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send email: {e}")
            self.current_otp = None
            self.otp_expiry = None

    def verify_otp(self):
        """Verify entered OTP for temporary access"""
        entered_otp = self.otp_entry.get().strip()
        
        if not entered_otp:
            messagebox.showerror("Error", "Please enter an access code")
            return
            
        if not self.current_otp or datetime.now() > self.otp_expiry:
            messagebox.showerror("Error", "No valid code exists or code has expired")
            self.otp_status.config(text="Code expired", foreground="red")
            return
            
        if entered_otp == self.current_otp:
            # Grant temporary authorization
            self.temp_authorized = True
            remaining_time = self.otp_expiry - datetime.now()
            hours = remaining_time.total_seconds() / 3600
            
            # Update status
            self.otp_status.config(
                text=f"Temporary Access Granted - Valid for {hours:.1f} hours", 
                foreground="green"
            )
            self.status_label.config(text="Temporary Access Authorized!")
            self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
            # Immediately trigger engine start and enable controls
            self.trigger_engine_start()
            
            # Announce
            self.engine.say(f"Temporary access authorized for {hours:.1f} hours. Vehicle controls enabled.")
            self.engine.runAndWait()
            
            # Set expiration timer (convert hours to milliseconds)
            self.after(int(hours * 3600 * 1000), self.revoke_temp_access)
            
            messagebox.showinfo("Success", f"Access granted for {hours:.1f} hours")
        else:
            messagebox.showerror("Error", "Invalid access code")
            self.otp_status.config(text="Invalid code", foreground="red")
            
    def revoke_temp_access(self):
        """Revoke temporary access after expiration"""
        if self.temp_authorized:
            self.temp_authorized = False
            self.AUTHORIZED_NAMES.discard(self.temp_authorized_name)
            self.current_otp = None
            self.otp_expiry = None
            
            self.otp_status.config(text="Temporary access expired", foreground="red")
            
            if not self.authorized_present:
                self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
                self.alert_indicator.config(text="", foreground="")
                
                # Stop engine if running
                if self.engine_started:
                    self.emergency_stop()
                    
                self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
                self.engine.runAndWait()

    def send_alert_email(self, subject, body):
        global last_alert_time
        current_time = time.time()
        
        if not EMAIL_ENABLED:
            return
            
        if current_time - last_alert_time <= ALERT_COOLDOWN:
            return
            
        if not self.known_emails:
            print("No registered emails found for alerts")
            return

        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = self.known_emails[0]  # Send to first registered user

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
            print(f"Alert email sent to {msg['To']}")
            last_alert_time = current_time
        except Exception as e:
            print(f"Error sending email: {e}")
            
    def enable_gesture_control(self):
        """Enable gesture control after authorization"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(True)
            # self.gesture_recognizer.enable_zoom_control(True)
            print("Gesture control enabled")

    def disable_gesture_control(self):
        """Disable gesture control"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(False)
            # self.gesture_recognizer.enable_zoom_control(False)
            print("Gesture control disabled")

    def increase_volume(self):
        """Handle volume up gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume increased (thumb_up gesture detected)")
            self.status_label.config(text="Volume increased")
            self.engine.say("Volume increased")
            self.engine.runAndWait()

    def decrease_volume(self):
        """Handle volume down gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume decreased (thumb_down gesture detected)")
            self.status_label.config(text="Volume decreased")
            self.engine.say("Volume decreased")
            self.engine.runAndWait() 
    
    def zoom_in(self):
        """Handle zoom in gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom in gesture detected")
            self.status_label.config(text="Zooming in")
            self.engine.say("Zooming in")
            self.engine.runAndWait()

    def zoom_out(self):
        """Handle zoom out gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom out gesture detected")
            self.status_label.config(text="Zooming out")
            self.engine.say("Zooming out")
            self.engine.runAndWait()       

    def trigger_engine_start(self):
        global engine_started
        if (ENGINE_TRIGGER_ENABLED and not engine_started) and (self.authorized_present or self.temp_authorized):
            if DISPLAY_AUTHORIZATION_TEXT:
                auth_text = "User Authorized!" if self.authorized_present else "Temporary Access Granted!"
                self.status_label.config(text=f"{auth_text} You can now start the car.")
                self.alert_indicator.config(text="AUTHORIZED", foreground="green")
            
            announcement = "User Authorized!" if self.authorized_present else "Temporary Access Granted!"
            self.engine.say(f"{announcement} You can now start the car.")
            self.engine.runAndWait()
            engine_started = True
            self.engine_started = True
            
            # Enable gesture control
            self.enable_gesture_control()
            
            # Update vehicle status
            if self.simulation_mode:
                print("[SIM] Vehicle engine started")
            else:
                pass

    def play_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if not unauthorized_alarm_active:
            try:
                winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
                unauthorized_alarm_active = True
                threading.Timer(5, self.stop_unauthorized_alarm).start()
            except Exception as e:
                print(f"Error playing sound: {e}")

    def stop_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            unauthorized_alarm_active = False

    def emergency_stop(self):
        """Immediately stop the vehicle"""
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
            self.vehicle_stop_timer = None

        if self.simulation_mode:
            print("[SIM] EMERGENCY STOP ACTIVATED")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()
        self.status_label.config(text="EMERGENCY STOP ACTIVATED!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        self.play_unauthorized_alarm()
        
        # Revoke temporary authorization if active
        if self.temp_authorized:
            self.revoke_temp_access()
        
        self.send_alert_email(
            "SDV Emergency Stop Activated",
            f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def stop_vehicle(self):
        """Stop the vehicle after detection threshold"""
        self.vehicle_stop_timer = None  # Reset the timer identifier

        if self.simulation_mode:
            print("[SIM] Stopping vehicle due to unauthorized access")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()  # Disable gesture control
        self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        
        self.send_alert_email(
            "SDV Vehicle Stopped",
            f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame")
            self.after(30, self.update_frame)
            return

        frame = cv2.flip(frame, 1)
        enhanced_frame = enhance_face(frame)
        
        # Reduce frame size for display (adjust based on window size)
        window_width = self.winfo_width()
        if window_width < 900:
            display_size = (480, 360)  # Smaller size for smaller windows
        else:
            display_size = (640, 480)  # Standard size
        
        display_frame = cv2.resize(enhanced_frame, display_size)
        
        # Gesture recognition and action (works for both authorized and temp authorized users)
        if self.gesture_recognizer:
            try:
                processed_frame, current_gesture = self.gesture_recognizer.process_frame(display_frame)
                if current_gesture and current_gesture in self.gesture_actions:
                    self.gesture_actions[current_gesture]()
            except Exception as e:
                print(f"Gesture recognition error: {e}")
                processed_frame = display_frame
        else:
            processed_frame = display_frame
        
        # Skip face recognition if temporarily authorized
        if not self.temp_authorized:
            # Convert to RGB for face recognition
            rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            found_authorized = False
            found_unauthorized = False
            current_authorized_name = None
            current_time = time.time()
            any_face_detected = len(face_locations) > 0

            # Face detection and processing
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                if self.known_encodings:
                    matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
                    face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                    best_match_index = np.argmin(face_distances)

                    if matches[best_match_index]:
                        distance = face_distances[best_match_index]
                        name = self.known_names[best_match_index]

                        if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
                            found_authorized = True
                            current_authorized_name = name
                            print(f"[INFO] Authorized: {name}")
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                            cv2.putText(processed_frame, f"Authorized: {name}", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                            # Reset unauthorized counter
                            self.unauthorized_detection_count = 0
                            if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
                                self.after_cancel(self.vehicle_stop_timer)
                                self.vehicle_stop_timer = None
                                print("[SECURITY] Vehicle stop canceled - authorized user detected")
                        else:
                            found_unauthorized = True
                            print("[ALERT] Unauthorized access attempt detected!")
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                            cv2.putText(processed_frame, "Unauthorized", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                    else:
                        found_unauthorized = True
                        print("[ALERT] Unknown face detected!")
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(processed_frame, "Unknown", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                else:
                    found_unauthorized = True
                    print("[WARNING] No authorized users loaded from database.")
                    cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                    cv2.putText(processed_frame, "No auth users", (left + 6, bottom - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            self.authorized_present = found_authorized

            # Update face detection time for inactivity check
            if any_face_detected:
                self.last_face_detection_time = current_time
            else:
                # Check for 48-hour inactivity
                idle_duration = current_time - self.last_face_detection_time
                if idle_duration > self.IDLE_ALERT_THRESHOLD:
                    self.send_alert_email(
                        "SDV Inactivity Alert",
                        f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
                    )
                    self.last_face_detection_time = current_time

            # Handle authorized user flow
            if found_authorized:
                self.stop_unauthorized_alarm()
                if self.authorization_start_time == 0:
                    self.authorization_announced = False
                    self.authorization_start_time = current_time
                elif current_time - self.authorization_start_time >= AUTHORIZATION_DELAY:
                    if not self.engine_started:
                        self.trigger_engine_start()
                    if not self.authorization_announced:
                        self.status_label.config(text="User Authorized! You can now start the car.")
                        self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                        self.authorization_announced = True
                else:
                    self.status_label.config(text=f"Authorized: {current_authorized_name}. Verifying...")
                    self.alert_indicator.config(text="VERIFYING...", foreground="blue")
            else:
                self.authorization_start_time = 0

            # Handle unauthorized detection
            if found_unauthorized:
                self.unauthorized_detected = True
                self.status_label.config(text="WARNING: Unauthorized person detected!")
                self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
                self.play_unauthorized_alarm()

                # Increment counter and check for threshold
                self.unauthorized_detection_count += 1
                print(f"[ALERT] Unauthorized detection count: {self.unauthorized_detection_count}")

                if THEFT_DETECTION_ENABLED and self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
                    # Send alert immediately on 3rd detection
                    self.send_alert_email(
                        "SDV Security Alert: Unauthorized Person Detected",
                        f"Unauthorized person detected 3 consecutive times at {time.strftime('%Y-%m-%d %H:%M:%S')}. Vehicle will stop in 3 minutes unless authorized user appears."
                    )
                    
                    # Only schedule stop if not already scheduled
                    if self.vehicle_stop_timer is None:
                        self.vehicle_stop_timer = self.after(self.EMERGENCY_STOP_DELAY * 1000, self.stop_vehicle)
                        print("[SECURITY] Vehicle stop scheduled in 3 minutes")
                    
                    self.unauthorized_detection_count = 0
                    self.last_unauthorized_alert_time = current_time
                    self.engine_started = False

            elif not found_unauthorized and not found_authorized:
                self.unauthorized_detected = False
                self.status_label.config(text="Waiting for authorized person...")
                self.alert_indicator.config(text="", foreground="")
                self.stop_unauthorized_alarm()
        else:
            # For temporary authorized users, just show their face with yellow box
            rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)
                cv2.putText(processed_frame, f"Temp Auth: {self.temp_authorized_name}", 
                        (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)

        # Update vehicle status display
        status_text = f"Vehicle Status: {'Connected' if self.vehicle_connected else 'Disconnected'} | "
        status_text += f"Engine: {'Running' if self.engine_started else 'Off'} | "
        status_text += f"Mode: {'SIMULATION' if self.simulation_mode else 'REAL'}"
        if self.temp_authorized:
            remaining_time = self.otp_expiry - datetime.now()
            hours = max(0, remaining_time.total_seconds() / 3600)
            status_text += f" | Temp Access: {hours:.1f}h remaining"
        self.vehicle_status_label.config(text=status_text)

        # Display the processed frame
        img = Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
        imgtk = ImageTk.PhotoImage(image=img)
        self.camera_label.imgtk = imgtk
        self.camera_label.configure(image=imgtk)

        self.after(30, self.update_frame)

    def on_closing(self):
        """Cleanup when closing the application"""
        self.stop_unauthorized_alarm()
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
        self.cap.release()
        cv2.destroyAllWindows()
        self.destroy()

if __name__ == "__main__":
    app = SDVFaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
    
    
    
    #---------------------------both gesture & voice------------------------------#
    
import os
import cv2
import face_recognition
import numpy as np
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
import threading
import smtplib
from email.mime.text import MIMEText
import pyttsx3
import winsound
import can
from gesture_recognizer import GestureRecognizer
from voice_commands import VehicleVoiceControl
import random
import string
from datetime import datetime, timedelta

# os.environ['TF_CPP_MIN_LOG_LEVEL'] = '0'  # Show all TensorFlow messages

# ==== Configuration ====
AUTHENTICATION_THRESHOLD = 0.3
UNAUTHORIZED_DETECTION_INTERVAL = 5
NO_AUTHORIZED_FACE_INTERVAL = 10
ALERT_COOLDOWN = 60
THEFT_DETECTION_ENABLED = True
ENGINE_TRIGGER_ENABLED = True
AUTHORIZATION_DELAY = 5
DISPLAY_AUTHORIZATION_TEXT = True
UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"
OTP_LENGTH = 6
OTP_VALID_MINUTES = 5
DEFAULT_TEMP_AUTH_DURATION_HOURS = 24
MIN_TEMP_AUTH_MINUTES = 15  # Minimum 15 minute authorization
MAX_TEMP_AUTH_DAYS = 7      # Maximum 7 days authorization

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_EMAIL = "email"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

last_alert_time = 0
engine_started = False
unauthorized_alarm_active = False

# ==== Setup MySQL Connection ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
        return None

def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql():
    known_encodings = []
    known_names_auth = []
    known_emails = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} 
                            FROM {DATABASE_TABLE_USERS} u 
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
                            ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
            cursor.execute(query)
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                email = row[1]
                encoding_bytes = row[2]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
                known_emails.append(email)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails

class VehicleControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.connected = False
        self.engine_running = False
        self.vehicle_speed = 0  # km/h
        
    def connect(self):
        """Connect to vehicle systems"""
        try:
            if self.simulation_mode:
                print("[SIM] Connected to vehicle systems")
            else:
                pass
            self.connected = True
            return True
        except Exception as e:
            print(f"Connection failed: {str(e)}")
            return False
    
    def stop_engine(self):
        """Graceful engine stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] Stopping engine gracefully")
                if self.vehicle_speed > 0:
                    print("[SIM] First slowing down vehicle...")
                    self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Engine stop failed: {str(e)}")
            return False
    
    def emergency_stop(self):
        """Immediate safety stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] EMERGENCY STOP ACTIVATED")
                print("[SIM] Engaging parking brake")
                self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Emergency stop failed: {str(e)}")
            return False
    
    def get_status(self):
        """Return vehicle status"""
        return {
            'connected': self.connected,
            'engine_running': self.engine_running,
            'speed': self.vehicle_speed,
            'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
        }


class SDVFaceAuthGUI(tk.Tk):
    def __init__(self, simulation_mode=True):
        super().__init__()
        self.title("SDV Continuous Face Authentication")
        self.geometry("1000x800")  # Larger initial window size
        self.resizable(True, True)  # Make window resizable
        self.minsize(800, 600)     # Set minimum window size
        
        # Configure grid weights for resizing
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Create main container frame
        self.main_frame = ttk.Frame(self)
        self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # Create paned window for resizable split
        self.paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.paned_window.grid(row=0, column=0, sticky="nsew")
        
        # Left pane for camera feed
        self.left_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.left_pane, weight=1)
        
        # Right pane for controls
        self.right_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.right_pane, weight=1)
        
        # Initialize gesture recognizer
        try:
            self.gesture_recognizer = GestureRecognizer()
            self.gesture_actions = {
                "volume_up": self.increase_volume,
                "volume_down": self.decrease_volume,
                "zoom_in": self.zoom_in,
                "zoom_out": self.zoom_out
            }
        except Exception as e:
            print(f"Gesture recognizer init failed: {e}")
            self.gesture_recognizer = None
        
        # Voice Engine Initialization
        self.engine = pyttsx3.init()
        self.voices = self.engine.getProperty('voices')
        
        # Initialize Voice Control System
        self.voice_control = VehicleVoiceControl(simulation_mode)
        self.voice_control_active = False
        
        # Set female voice if available
        female_voice_id = None
        for voice in self.voices:
            if hasattr(voice, 'gender') and voice.gender == 'female':
                female_voice_id = voice.id
                break
            elif 'female' in voice.name.lower():
                female_voice_id = voice.id
                break
        
        if female_voice_id:
            self.engine.setProperty('voice', female_voice_id)

        # Face Recognition Initialization
        self.known_encodings, self.known_names, self.known_emails = load_authorized_encodings_from_mysql()
        self.AUTHORIZED_NAMES = set(self.known_names)
        
        # State Variables
        self.authorized_present = False
        self.unauthorized_detected = False
        self.last_unauthorized_check = time.time()
        self.last_no_authorized_check = time.time()
        self.engine_started = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
        self.last_unauthorized_alert_time = 0
        self.ALERT_COOLDOWN = 300
        
        # OTP System Variables
        self.current_otp = None
        self.otp_expiry = None
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        
        # New Vehicle Control Variables
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180  # 3 minutes in seconds
        
        # Initialize Systems
        try:
            if self.simulation_mode:
                print("[SIM] Vehicle control system initialized")
            else:
                pass
            self.vehicle_connected = True
        except Exception as e:
            print(f"Vehicle control init failed: {str(e)}")
            self.vehicle_connected = False

        # Initialize Camera
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Create UI
        self.create_widgets()
        self.create_otp_widgets()
        self.update_frame()

    def create_widgets(self):
        # Camera feed in left pane
        self.camera_frame = ttk.LabelFrame(self.left_pane, text="Camera Feed", padding=10)
        self.camera_frame.pack(fill=tk.BOTH, expand=True)
        
        self.camera_label = ttk.Label(self.camera_frame)
        self.camera_label.pack(fill=tk.BOTH, expand=True)
        
        # Status information in right pane
        self.status_frame = ttk.LabelFrame(self.right_pane, text="System Status", padding=10)
        self.status_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.status_label = ttk.Label(self.status_frame, text="System Initialized. Waiting for authorized person.")
        self.status_label.pack(pady=5, anchor="w")
        
        self.alert_indicator = ttk.Label(self.status_frame, text="", font=("Arial", 16, "bold"))
        self.alert_indicator.pack(pady=5, anchor="w")
        
        # Vehicle status
        self.vehicle_status_label = ttk.Label(self.status_frame, 
                                           text="Vehicle Status: Disconnected", 
                                           font=('Arial', 10))
        self.vehicle_status_label.pack(pady=5, anchor="w")
        
        # Emergency button
        self.emergency_btn = ttk.Button(
            self.status_frame, 
            text="EMERGENCY STOP", 
            command=self.emergency_stop,
            style='Emergency.TButton'
        )
        self.emergency_btn.pack(pady=10, fill=tk.X)
        
        # Configure Button Style
        style = ttk.Style()
        style.configure('Emergency.TButton', foreground='blue', background='red', font=('Arial', 12, 'bold'))

    def create_otp_widgets(self):
        """Create OTP management controls"""
        # OTP Frame
        self.otp_frame = ttk.LabelFrame(self.right_pane, text="Temporary Authorization", padding=10)
        self.otp_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Duration Selection
        self.duration_frame = ttk.Frame(self.otp_frame)
        self.duration_frame.pack(pady=5, fill=tk.X)
        
        self.duration_label = ttk.Label(self.duration_frame, text="Authorization Duration:")
        self.duration_label.pack(side=tk.LEFT)
        
        self.duration_var = tk.StringVar(value=str(DEFAULT_TEMP_AUTH_DURATION_HOURS))
        self.duration_entry = ttk.Entry(self.duration_frame, width=5, textvariable=self.duration_var)
        self.duration_entry.pack(side=tk.LEFT, padx=5)
        
        self.duration_unit = ttk.Label(self.duration_frame, text="hours (0.25-168)")
        self.duration_unit.pack(side=tk.LEFT)
        
        # Generate OTP Button
        self.generate_btn = ttk.Button(
            self.otp_frame,
            text="Generate Temporary Access Code",
            command=self.generate_otp
        )
        self.generate_btn.pack(pady=5, fill=tk.X)
        
        # OTP Entry for temporary users
        self.otp_label = ttk.Label(self.otp_frame, text="Enter Access Code:")
        self.otp_label.pack(pady=5, anchor="w")
        
        self.otp_entry = ttk.Entry(self.otp_frame, width=15)
        self.otp_entry.pack(pady=5, fill=tk.X)
        
        self.verify_btn = ttk.Button(
            self.otp_frame,
            text="Verify Code",
            command=self.verify_otp
        )
        self.verify_btn.pack(pady=5, fill=tk.X)
        
        # OTP Status Display
        self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
        self.otp_status.pack(pady=5, anchor="w")

    def generate_otp(self):
        """Generate and send OTP to owner's email with custom duration"""
        if not self.known_emails:
            messagebox.showerror("Error", "No registered email found for owner")
            return
            
        try:
            duration_hours = float(self.duration_var.get())
            if duration_hours < MIN_TEMP_AUTH_MINUTES/60:
                messagebox.showerror("Error", f"Minimum duration is {MIN_TEMP_AUTH_MINUTES} minutes")
                return
            if duration_hours > MAX_TEMP_AUTH_DAYS*24:
                messagebox.showerror("Error", f"Maximum duration is {MAX_TEMP_AUTH_DAYS} days")
                return
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number for duration")
            return
        
        # Generate random OTP
        self.current_otp = ''.join(random.choices(string.digits, k=OTP_LENGTH))
        duration_minutes = int(duration_hours * 60)
        self.otp_expiry = datetime.now() + timedelta(minutes=duration_minutes)
        
        # Send email
        owner_email = self.known_emails[0]
        subject = "Your SDV Temporary Access Code"
        body = f"""Your temporary access code is: {self.current_otp}
        
This code grants vehicle access for {duration_hours:.1f} hours (until {self.otp_expiry.strftime('%Y-%m-%d %H:%M:%S')}).

Share this code with the person you want to grant temporary access to your vehicle."""
        
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = owner_email

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [owner_email], msg.as_string())
                
            self.otp_status.config(
                text=f"Access code sent to {owner_email}. Valid for {duration_hours:.1f} hours",
                foreground="green"
            )
            messagebox.showinfo("Code Generated", 
                            f"Temporary access code sent to your email. Valid for {duration_hours:.1f} hours.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send email: {e}")
            self.current_otp = None
            self.otp_expiry = None

    def verify_otp(self):
        """Verify entered OTP for temporary access"""
        entered_otp = self.otp_entry.get().strip()
        
        if not entered_otp:
            messagebox.showerror("Error", "Please enter an access code")
            return
            
        if not self.current_otp or datetime.now() > self.otp_expiry:
            messagebox.showerror("Error", "No valid code exists or code has expired")
            self.otp_status.config(text="Code expired", foreground="red")
            return
            
        if entered_otp == self.current_otp:
            # Grant temporary authorization
            self.temp_authorized = True
            remaining_time = self.otp_expiry - datetime.now()
            hours = remaining_time.total_seconds() / 3600
            
            # Update status
            self.otp_status.config(
                text=f"Temporary Access Granted - Valid for {hours:.1f} hours", 
                foreground="green"
            )
            self.status_label.config(text="Temporary Access Authorized! You can now start the car.")
            self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
            # Announce
            self.engine.say(f"Temporary access authorized for {hours:.1f} hours. You can now start the car.")
            self.engine.runAndWait()
            
            # Set expiration timer (convert hours to milliseconds)
            self.after(int(hours * 3600 * 1000), self.revoke_temp_access)
            
            messagebox.showinfo("Success", f"Access granted for {hours:.1f} hours")
        else:
            messagebox.showerror("Error", "Invalid access code")
            self.otp_status.config(text="Invalid code", foreground="red")
            
    def revoke_temp_access(self):
        """Revoke temporary access after expiration"""
        if self.temp_authorized:
            self.temp_authorized = False
            self.AUTHORIZED_NAMES.discard(self.temp_authorized_name)
            self.current_otp = None
            self.otp_expiry = None
            
            self.otp_status.config(text="Temporary access expired", foreground="red")
            
            if not self.authorized_present:
                self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
                self.alert_indicator.config(text="", foreground="")
                
                # Stop engine if running
                if self.engine_started:
                    self.emergency_stop()
                    
                self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
                self.engine.runAndWait()

    def send_alert_email(self, subject, body):
        global last_alert_time
        current_time = time.time()
        
        if not EMAIL_ENABLED:
            return
            
        if current_time - last_alert_time <= ALERT_COOLDOWN:
            return
            
        if not self.known_emails:
            print("No registered emails found for alerts")
            return

        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = self.known_emails[0]  # Send to first registered user

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
            print(f"Alert email sent to {msg['To']}")
            last_alert_time = current_time
        except Exception as e:
            print(f"Error sending email: {e}")
            
    def enable_gesture_control(self):
        """Enable gesture control after authorization"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(True)
            # self.gesture_recognizer.enable_zoom_control(True)
            print("Gesture control enabled")

    def disable_gesture_control(self):
        """Disable gesture control"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(False)
            # self.gesture_recognizer.enable_zoom_control(False)
            print("Gesture control disabled")

    def increase_volume(self):
        """Handle volume up gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume increased (thumb_up gesture detected)")
            self.status_label.config(text="Volume increased")
            self.engine.say("Volume increased")
            self.engine.runAndWait()

    def decrease_volume(self):
        """Handle volume down gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume decreased (thumb_down gesture detected)")
            self.status_label.config(text="Volume decreased")
            self.engine.say("Volume decreased")
            self.engine.runAndWait() 
    
    def zoom_in(self):
        """Handle zoom in gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom in gesture detected")
            self.status_label.config(text="Zooming in")
            self.engine.say("Zooming in")
            self.engine.runAndWait()

    def zoom_out(self):
        """Handle zoom out gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom out gesture detected")
            self.status_label.config(text="Zooming out")
            self.engine.say("Zooming out")
            self.engine.runAndWait()   
        
    def start_voice_control(self):
        """Start the voice control system in a separate thread"""
        if not self.voice_control_active:
            self.voice_control_active = True
            voice_thread = threading.Thread(target=self.voice_control.activate, daemon=True)
            voice_thread.start()
            print("Voice control system activated")

    def stop_voice_control(self):
        """Stop the voice control system"""
        if self.voice_control_active:
            self.voice_control.deactivate()
            self.voice_control_active = False
            print("Voice control system deactivated")    

    def trigger_engine_start(self):
        global engine_started
        if ENGINE_TRIGGER_ENABLED and not engine_started:
            if DISPLAY_AUTHORIZATION_TEXT:
                self.status_label.config(text="User Authorized! You can now start the car.")
                self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                
            self.engine.say("User Authorized! You can now start the car.")
            self.engine.runAndWait()
            engine_started = True
            self.engine_started = True
                
            # Enable gesture control
            self.enable_gesture_control()
                
            # Start voice control system
            self.start_voice_control()
                
            # Update vehicle status
            if self.simulation_mode:
                print("[SIM] Vehicle engine started")
            else:
                pass

    def play_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if not unauthorized_alarm_active:
            try:
                winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
                unauthorized_alarm_active = True
                threading.Timer(5, self.stop_unauthorized_alarm).start()
            except Exception as e:
                print(f"Error playing sound: {e}")

    def stop_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            unauthorized_alarm_active = False

    def emergency_stop(self):
        """Immediately stop the vehicle"""
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
            self.vehicle_stop_timer = None

        if self.simulation_mode:
            print("[SIM] EMERGENCY STOP ACTIVATED")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()  # Disable gesture control
        self.stop_voice_control()      # Stop voice control
        self.status_label.config(text="EMERGENCY STOP ACTIVATED!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        self.play_unauthorized_alarm()
        
        self.send_alert_email(
            "SDV Emergency Stop Activated",
            f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def stop_vehicle(self):
        """Stop the vehicle after detection threshold"""
        self.vehicle_stop_timer = None  # Reset the timer identifier

        if self.simulation_mode:
            print("[SIM] Stopping vehicle due to unauthorized access")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()  # Disable gesture control
        self.stop_voice_control()      # Stop voice control
        self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        
        self.send_alert_email(
            "SDV Vehicle Stopped",
            f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame")
            self.after(30, self.update_frame)
            return

        frame = cv2.flip(frame, 1)
        enhanced_frame = enhance_face(frame)
        
        # Reduce frame size for display (adjust based on window size)
        window_width = self.winfo_width()
        if window_width < 900:
            display_size = (480, 360)  # Smaller size for smaller windows
        else:
            display_size = (640, 480)  # Standard size
        
        display_frame = cv2.resize(enhanced_frame, display_size)
        
        # Gesture recognition and action
        if self.gesture_recognizer:
            try:
                processed_frame, current_gesture = self.gesture_recognizer.process_frame(display_frame)
                if current_gesture and current_gesture in self.gesture_actions:
                    self.gesture_actions[current_gesture]()
            except Exception as e:
                print(f"Gesture recognition error: {e}")
                processed_frame = display_frame
        else:
            processed_frame = display_frame
        
        # Convert to RGB for face recognition
        rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        found_authorized = False
        found_unauthorized = False
        current_authorized_name = None
        current_time = time.time()
        any_face_detected = len(face_locations) > 0

        # Face detection and processing - DRAW ON THE PROCESSED FRAME
        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            if self.known_encodings:
                matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
                face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                best_match_index = np.argmin(face_distances)

                if matches[best_match_index]:
                    distance = face_distances[best_match_index]
                    name = self.known_names[best_match_index]

                    if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
                        found_authorized = True
                        current_authorized_name = name
                        print(f"[INFO] Authorized: {name}")
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                        cv2.putText(processed_frame, f"Authorized: {name}", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                        # Reset unauthorized counter
                        self.unauthorized_detection_count = 0
                        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
                            self.after_cancel(self.vehicle_stop_timer)
                            self.vehicle_stop_timer = None
                            print("[SECURITY] Vehicle stop canceled - authorized user detected")
                    else:
                        # Check if temporary authorized
                        if self.temp_authorized:
                            # Grant access to any face while temp authorized
                            found_authorized = True
                            current_authorized_name = self.temp_authorized_name
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
                            cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
                                       (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
                        else:
                            found_unauthorized = True
                            print("[ALERT] Unauthorized access attempt detected!")
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                            cv2.putText(processed_frame, "Unauthorized", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                else:
                    # Check if temporary authorized
                    if self.temp_authorized:
                        # Grant access to any face while temp authorized
                        found_authorized = True
                        current_authorized_name = self.temp_authorized_name
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)  # Yellow for temp
                        cv2.putText(processed_frame, f"Temp Auth: {current_authorized_name}", 
                                   (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
                    else:
                        found_unauthorized = True
                        print("[ALERT] Unknown face detected!")
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(processed_frame, "Unknown", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
            else:
                found_unauthorized = True
                print("[WARNING] No authorized users loaded from database.")
                cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                cv2.putText(processed_frame, "No auth users", (left + 6, bottom - 6),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

        self.authorized_present = found_authorized

        # Update face detection time for inactivity check
        if any_face_detected:
            self.last_face_detection_time = current_time
        else:
            # Check for 48-hour inactivity
            idle_duration = current_time - self.last_face_detection_time
            if idle_duration > self.IDLE_ALERT_THRESHOLD:
                self.send_alert_email(
                    "SDV Inactivity Alert",
                    f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
                )
                self.last_face_detection_time = current_time

        # Handle authorized user flow
        if found_authorized:
            self.stop_unauthorized_alarm()
            if self.authorization_start_time == 0:
                self.authorization_announced = False
                self.authorization_start_time = current_time
            elif current_time - self.authorization_start_time >= AUTHORIZATION_DELAY:
                if not self.engine_started:
                    self.trigger_engine_start()
                if not self.authorization_announced:
                    self.status_label.config(text="User Authorized! You can now start the car.")
                    self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                    self.authorization_announced = True
            else:
                self.status_label.config(text=f"Authorized: {current_authorized_name}. Verifying...")
                self.alert_indicator.config(text="VERIFYING...", foreground="blue")
        else:
            self.authorization_start_time = 0

        # Handle unauthorized detection
        if found_unauthorized:
            self.unauthorized_detected = True
            self.status_label.config(text="WARNING: Unauthorized person detected!")
            self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
            self.play_unauthorized_alarm()

            # Increment counter and check for threshold
            self.unauthorized_detection_count += 1
            print(f"[ALERT] Unauthorized detection count: {self.unauthorized_detection_count}")

            if THEFT_DETECTION_ENABLED and self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
                # Send alert immediately on 3rd detection
                self.send_alert_email(
                    "SDV Security Alert: Unauthorized Person Detected",
                    f"Unauthorized person detected 3 consecutive times at {time.strftime('%Y-%m-%d %H:%M:%S')}. Vehicle will stop in 3 minutes unless authorized user appears."
                )
                
                # Only schedule stop if not already scheduled
                if self.vehicle_stop_timer is None:
                    self.vehicle_stop_timer = self.after(self.EMERGENCY_STOP_DELAY * 1000, self.stop_vehicle)
                    print("[SECURITY] Vehicle stop scheduled in 3 minutes")
                
                self.unauthorized_detection_count = 0
                self.last_unauthorized_alert_time = current_time
                self.engine_started = False

        elif not found_unauthorized and not found_authorized:
            self.unauthorized_detected = False
            self.status_label.config(text="Waiting for authorized person...")
            self.alert_indicator.config(text="", foreground="")
            self.stop_unauthorized_alarm()

        # Update vehicle status display
        status_text = f"Vehicle Status: {'Connected' if self.vehicle_connected else 'Disconnected'} | "
        status_text += f"Engine: {'Running' if self.engine_started else 'Off'} | "
        status_text += f"Mode: {'SIMULATION' if self.simulation_mode else 'REAL'}"
        self.vehicle_status_label.config(text=status_text)

        # Display the processed frame
        img = Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
        imgtk = ImageTk.PhotoImage(image=img)
        self.camera_label.imgtk = imgtk
        self.camera_label.configure(image=imgtk)

        self.after(30, self.update_frame)

    def on_closing(self):
        """Cleanup when closing the application"""
        self.stop_unauthorized_alarm()
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
        self.stop_voice_control()  # Ensure voice control is stopped
        self.cap.release()
        cv2.destroyAllWindows()
        self.destroy()

if __name__ == "__main__":
    app = SDVFaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
    
    
    
    #-------------------both gesture & voice without face authentication------------------------------#
    
    import os
import cv2
import face_recognition
import numpy as np
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
import threading
import smtplib
from email.mime.text import MIMEText
import pyttsx3
import winsound
import can
from gesture_recognizer import GestureRecognizer
from voice_commands import VehicleVoiceControl
import random
import string
from datetime import datetime, timedelta
import firebase_admin
from firebase_admin import credentials, db as firebase_db
import requests  # For Firebase REST API

# os.environ['TF_CPP_MIN_LOG_LEVEL'] = '0'  # Show all TensorFlow messages


# ==== Configuration ====
AUTHENTICATION_THRESHOLD = 0.3
UNAUTHORIZED_DETECTION_INTERVAL = 5
NO_AUTHORIZED_FACE_INTERVAL = 10
ALERT_COOLDOWN = 60
THEFT_DETECTION_ENABLED = True
ENGINE_TRIGGER_ENABLED = True
AUTHORIZATION_DELAY = 5
DISPLAY_AUTHORIZATION_TEXT = True
UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"
OTP_LENGTH = 6
OTP_VALID_MINUTES = 5
DEFAULT_TEMP_AUTH_DURATION_HOURS = 24
MIN_TEMP_AUTH_MINUTES = 15  # Minimum 15 minute authorization
MAX_TEMP_AUTH_DAYS = 7      # Maximum 7 days authorization

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_EMAIL = "email"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

last_alert_time = 0
engine_started = False
unauthorized_alarm_active = False

# # ==== Setup MySQL Connection ====
# def connect_to_mysql():
#     try:
#         return mysql.connector.connect(
#             host="localhost",
#             user="root",
#             password="abassakanni",
#             database="face_auth"
#         )
#     except mysql.connector.Error as err:
#         messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
#         return None

# ==== Setup MySQL Connection ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="172.22.70.171",  # IP of Laptop A
            user="koti",           # Remote user
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
        return None


def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql():
    known_encodings = []
    known_names_auth = []
    known_emails = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} 
                            FROM {DATABASE_TABLE_USERS} u 
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
                            ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
            cursor.execute(query)
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                email = row[1]
                encoding_bytes = row[2]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
                known_emails.append(email)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails

class VehicleControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.connected = False
        self.engine_running = False
        self.vehicle_speed = 0  # km/h
        
    def connect(self):
        """Connect to vehicle systems"""
        try:
            if self.simulation_mode:
                print("[SIM] Connected to vehicle systems")
            else:
                pass
            self.connected = True
            return True
        except Exception as e:
            print(f"Connection failed: {str(e)}")
            return False
    
    def stop_engine(self):
        """Graceful engine stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] Stopping engine gracefully")
                if self.vehicle_speed > 0:
                    print("[SIM] First slowing down vehicle...")
                    self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Engine stop failed: {str(e)}")
            return False
    
    def emergency_stop(self):
        """Immediate safety stop"""
        if not self.connected:
            return False
            
        try:
            if self.simulation_mode:
                print("[SIM] EMERGENCY STOP ACTIVATED")
                print("[SIM] Engaging parking brake")
                self.vehicle_speed = 0
            else:
                pass
            
            self.engine_running = False
            return True
        except Exception as e:
            print(f"Emergency stop failed: {str(e)}")
            return False
    
    def get_status(self):
        """Return vehicle status"""
        return {
            'connected': self.connected,
            'engine_running': self.engine_running,
            'speed': self.vehicle_speed,
            'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
        }


class SDVFaceAuthGUI(tk.Tk):
    def __init__(self, simulation_mode=True):
        super().__init__()
        self.title("SDV Continuous Face Authentication")
        self.geometry("1000x800")  # Larger initial window size
        self.resizable(True, True)  # Make window resizable
        self.minsize(800, 600)     # Set minimum window size
        
        # Configure grid weights for resizing
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # Create main container frame
        self.main_frame = ttk.Frame(self)
        self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_rowconfigure(0, weight=1)
        self.main_frame.grid_columnconfigure(0, weight=1)
        
        # Create paned window for resizable split
        self.paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.paned_window.grid(row=0, column=0, sticky="nsew")
        
        # Left pane for camera feed
        self.left_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.left_pane, weight=1)
        
        # Right pane for controls
        self.right_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.right_pane, weight=1)
        
        # Initialize gesture recognizer
        try:
            self.gesture_recognizer = GestureRecognizer()
            self.gesture_actions = {
                "volume_up": self.increase_volume,
                "volume_down": self.decrease_volume,
                "zoom_in": self.zoom_in,
                "zoom_out": self.zoom_out
            }
        except Exception as e:
            print(f"Gesture recognizer init failed: {e}")
            self.gesture_recognizer = None
        
        # Voice Engine Initialization
        self.engine = pyttsx3.init()
        self.voices = self.engine.getProperty('voices')
        
        # Initialize Voice Control System
        self.voice_control = VehicleVoiceControl(simulation_mode)
        self.voice_control_active = False
        
        # Set female voice if available
        female_voice_id = None
        for voice in self.voices:
            if hasattr(voice, 'gender') and voice.gender == 'female':
                female_voice_id = voice.id
                break
            elif 'female' in voice.name.lower():
                female_voice_id = voice.id
                break
        
        if female_voice_id:
            self.engine.setProperty('voice', female_voice_id)

        # Face Recognition Initialization
        self.known_encodings, self.known_names, self.known_emails = load_authorized_encodings_from_mysql()
        self.AUTHORIZED_NAMES = set(self.known_names)
        
        # State Variables
        self.authorized_present = False
        self.unauthorized_detected = False
        self.last_unauthorized_check = time.time()
        self.last_no_authorized_check = time.time()
        self.engine_started = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
        self.last_unauthorized_alert_time = 0
        self.ALERT_COOLDOWN = 300
        
        # OTP System Variables
        self.current_otp = None
        self.otp_expiry = None
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        
        # New Vehicle Control Variables
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180  # 3 minutes in seconds
        
        # Initialize Systems
        try:
            if self.simulation_mode:
                print("[SIM] Vehicle control system initialized")
            else:
                pass
            self.vehicle_connected = True
        except Exception as e:
            print(f"Vehicle control init failed: {str(e)}")
            self.vehicle_connected = False

        # Initialize Camera
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Create UI
        self.create_widgets()
        self.create_otp_widgets()
        self.update_frame()

    def create_widgets(self):
        # Camera feed in left pane
        self.camera_frame = ttk.LabelFrame(self.left_pane, text="Camera Feed", padding=10)
        self.camera_frame.pack(fill=tk.BOTH, expand=True)
        
        self.camera_label = ttk.Label(self.camera_frame)
        self.camera_label.pack(fill=tk.BOTH, expand=True)
        
        # Status information in right pane
        self.status_frame = ttk.LabelFrame(self.right_pane, text="System Status", padding=10)
        self.status_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.status_label = ttk.Label(self.status_frame, text="System Initialized. Waiting for authorized person.")
        self.status_label.pack(pady=5, anchor="w")
        
        self.alert_indicator = ttk.Label(self.status_frame, text="", font=("Arial", 16, "bold"))
        self.alert_indicator.pack(pady=5, anchor="w")
        
        # Vehicle status
        self.vehicle_status_label = ttk.Label(self.status_frame, 
                                           text="Vehicle Status: Disconnected", 
                                           font=('Arial', 10))
        self.vehicle_status_label.pack(pady=5, anchor="w")
        
        # Emergency button
        self.emergency_btn = ttk.Button(
            self.status_frame, 
            text="EMERGENCY STOP", 
            command=self.emergency_stop,
            style='Emergency.TButton'
        )
        self.emergency_btn.pack(pady=10, fill=tk.X)
        
        # Configure Button Style
        style = ttk.Style()
        style.configure('Emergency.TButton', foreground='blue', background='red', font=('Arial', 12, 'bold'))

    def create_otp_widgets(self):
        """Create OTP management controls"""
        # OTP Frame
        self.otp_frame = ttk.LabelFrame(self.right_pane, text="Temporary Authorization", padding=10)
        self.otp_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Duration Selection
        self.duration_frame = ttk.Frame(self.otp_frame)
        self.duration_frame.pack(pady=5, fill=tk.X)
        
        self.duration_label = ttk.Label(self.duration_frame, text="Authorization Duration:")
        self.duration_label.pack(side=tk.LEFT)
        
        self.duration_var = tk.StringVar(value=str(DEFAULT_TEMP_AUTH_DURATION_HOURS))
        self.duration_entry = ttk.Entry(self.duration_frame, width=5, textvariable=self.duration_var)
        self.duration_entry.pack(side=tk.LEFT, padx=5)
        
        self.duration_unit = ttk.Label(self.duration_frame, text="hours (0.25-168)")
        self.duration_unit.pack(side=tk.LEFT)
        
        # Generate OTP Button
        self.generate_btn = ttk.Button(
            self.otp_frame,
            text="Generate Temporary Access Code",
            command=self.generate_otp
        )
        self.generate_btn.pack(pady=5, fill=tk.X)
        
        # OTP Entry for temporary users
        self.otp_label = ttk.Label(self.otp_frame, text="Enter Access Code:")
        self.otp_label.pack(pady=5, anchor="w")
        
        self.otp_entry = ttk.Entry(self.otp_frame, width=15)
        self.otp_entry.pack(pady=5, fill=tk.X)
        
        self.verify_btn = ttk.Button(
            self.otp_frame,
            text="Verify Code",
            command=self.verify_otp
        )
        self.verify_btn.pack(pady=5, fill=tk.X)
        
        # OTP Status Display
        self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
        self.otp_status.pack(pady=5, anchor="w")

    def generate_otp(self):
        """Generate and send OTP to owner's email with custom duration"""
        if not self.known_emails:
            messagebox.showerror("Error", "No registered email found for owner")
            return
            
        try:
            duration_hours = float(self.duration_var.get())
            if duration_hours < MIN_TEMP_AUTH_MINUTES/60:
                messagebox.showerror("Error", f"Minimum duration is {MIN_TEMP_AUTH_MINUTES} minutes")
                return
            if duration_hours > MAX_TEMP_AUTH_DAYS*24:
                messagebox.showerror("Error", f"Maximum duration is {MAX_TEMP_AUTH_DAYS} days")
                return
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number for duration")
            return
        
        # Generate random OTP
        self.current_otp = ''.join(random.choices(string.digits, k=OTP_LENGTH))
        duration_minutes = int(duration_hours * 60)
        self.otp_expiry = datetime.now() + timedelta(minutes=duration_minutes)
        
        # Send email
        owner_email = self.known_emails[0]
        subject = "Your SDV Temporary Access Code"
        body = f"""Your temporary access code is: {self.current_otp}
        
This code grants vehicle access for {duration_hours:.1f} hours (until {self.otp_expiry.strftime('%Y-%m-%d %H:%M:%S')}).

Share this code with the person you want to grant temporary access to your vehicle."""
        
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = owner_email

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [owner_email], msg.as_string())
                
            self.otp_status.config(
                text=f"Access code sent to {owner_email}. Valid for {duration_hours:.1f} hours",
                foreground="green"
            )
            messagebox.showinfo("Code Generated", 
                            f"Temporary access code sent to your email. Valid for {duration_hours:.1f} hours.")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to send email: {e}")
            self.current_otp = None
            self.otp_expiry = None

    def verify_otp(self):
        """Verify entered OTP for temporary access"""
        entered_otp = self.otp_entry.get().strip()
        
        if not entered_otp:
            messagebox.showerror("Error", "Please enter an access code")
            return
            
        if not self.current_otp or datetime.now() > self.otp_expiry:
            messagebox.showerror("Error", "No valid code exists or code has expired")
            self.otp_status.config(text="Code expired", foreground="red")
            return
            
        if entered_otp == self.current_otp:
            # Grant temporary authorization
            self.temp_authorized = True
            remaining_time = self.otp_expiry - datetime.now()
            hours = remaining_time.total_seconds() / 3600
            
            # Update status
            self.otp_status.config(
                text=f"Temporary Access Granted - Valid for {hours:.1f} hours", 
                foreground="green"
            )
            self.status_label.config(text="Temporary Access Authorized!")
            self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
            # Immediately trigger engine start and enable controls
            self.trigger_engine_start()
            
            # Announce
            self.engine.say(f"Temporary access authorized for {hours:.1f} hours. Vehicle controls enabled.")
            self.engine.runAndWait()
            
            # Set expiration timer (convert hours to milliseconds)
            self.after(int(hours * 3600 * 1000), self.revoke_temp_access)
            
            messagebox.showinfo("Success", f"Access granted for {hours:.1f} hours")
        else:
            messagebox.showerror("Error", "Invalid access code")
            self.otp_status.config(text="Invalid code", foreground="red")
                
    def revoke_temp_access(self):
        """Revoke temporary access after expiration"""
        if self.temp_authorized:
            self.temp_authorized = False
            self.AUTHORIZED_NAMES.discard(self.temp_authorized_name)
            self.current_otp = None
            self.otp_expiry = None
            
            self.otp_status.config(text="Temporary access expired", foreground="red")
            
            if not self.authorized_present:
                self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
                self.alert_indicator.config(text="", foreground="")
                
                # Stop engine if running
                if self.engine_started:
                    self.emergency_stop()
                    
                self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
                self.engine.runAndWait()

    def send_alert_email(self, subject, body):
        global last_alert_time
        current_time = time.time()
        
        if not EMAIL_ENABLED:
            return
            
        if current_time - last_alert_time <= ALERT_COOLDOWN:
            return
            
        if not self.known_emails:
            print("No registered emails found for alerts")
            return

        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = self.known_emails[0]  # Send to first registered user

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
            print(f"Alert email sent to {msg['To']}")
            last_alert_time = current_time
        except Exception as e:
            print(f"Error sending email: {e}")
            
    def enable_gesture_control(self):
        """Enable gesture control after authorization"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(True)
            # self.gesture_recognizer.enable_zoom_control(True)
            print("Gesture control enabled")

    def disable_gesture_control(self):
        """Disable gesture control"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(False)
            # self.gesture_recognizer.enable_zoom_control(False)
            print("Gesture control disabled")

    def increase_volume(self):
        """Handle volume up gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume increased (thumb_up gesture detected)")
            self.status_label.config(text="Volume increased")
            self.engine.say("Volume increased")
            self.engine.runAndWait()

    def decrease_volume(self):
        """Handle volume down gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Volume decreased (thumb_down gesture detected)")
            self.status_label.config(text="Volume decreased")
            self.engine.say("Volume decreased")
            self.engine.runAndWait() 
    
    def zoom_in(self):
        """Handle zoom in gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom in gesture detected")
            self.status_label.config(text="Zooming in")
            self.engine.say("Zooming in")
            self.engine.runAndWait()

    def zoom_out(self):
        """Handle zoom out gesture"""
        if self.engine_started and self.gesture_recognizer:
            print("Zoom out gesture detected")
            self.status_label.config(text="Zooming out")
            self.engine.say("Zooming out")
            self.engine.runAndWait()   
        
    def start_voice_control(self):
        """Start the voice control system in a separate thread"""
        if not self.voice_control_active and self.engine_started:
            try:
                self.voice_control_active = True
                voice_thread = threading.Thread(target=self.voice_control.activate, daemon=True)
                voice_thread.start()
                print("Voice control system activated")
            except Exception as e:
                print(f"Error starting voice control: {e}")
                self.voice_control_active = False

    def stop_voice_control(self):
        """Stop the voice control system"""
        if self.voice_control_active:
            self.voice_control.deactivate()
            self.voice_control_active = False
            print("Voice control system deactivated")    

    def trigger_engine_start(self):
        global engine_started
        if (ENGINE_TRIGGER_ENABLED and not engine_started) and (self.authorized_present or self.temp_authorized):
            if DISPLAY_AUTHORIZATION_TEXT:
                auth_text = "User Authorized!" if self.authorized_present else "Temporary Access Granted!"
                self.status_label.config(text=f"{auth_text} You can now start the car.")
                self.alert_indicator.config(text="AUTHORIZED", foreground="green")
            
            announcement = "User Authorized!" if self.authorized_present else "Temporary Access Granted!"
            self.engine.say(f"{announcement} You can now start the car.")
            self.engine.runAndWait()
            engine_started = True
            self.engine_started = True
            
            # Enable gesture control
            self.enable_gesture_control()
            
            # Start voice control system
            self.start_voice_control()
            print("Voice control activated")  # Add this for debugging
            
            # Update vehicle status
            if self.simulation_mode:
                print("[SIM] Vehicle engine started")
            else:
                pass

    def play_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if not unauthorized_alarm_active:
            try:
                winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
                unauthorized_alarm_active = True
                threading.Timer(5, self.stop_unauthorized_alarm).start()
            except Exception as e:
                print(f"Error playing sound: {e}")

    def stop_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            unauthorized_alarm_active = False

    def emergency_stop(self):
        """Immediately stop the vehicle"""
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
            self.vehicle_stop_timer = None

        if self.simulation_mode:
            print("[SIM] EMERGENCY STOP ACTIVATED")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()
        self.status_label.config(text="EMERGENCY STOP ACTIVATED!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        self.play_unauthorized_alarm()
        
        # Revoke temporary authorization if active
        if self.temp_authorized:
            self.revoke_temp_access()
        
        self.send_alert_email(
            "SDV Emergency Stop Activated",
            f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def stop_vehicle(self):
        """Stop the vehicle after detection threshold"""
        self.vehicle_stop_timer = None  # Reset the timer identifier

        if self.simulation_mode:
            print("[SIM] Stopping vehicle due to unauthorized access")
        else:
            pass
            
        self.engine_started = False
        self.disable_gesture_control()  # Disable gesture control
        self.stop_voice_control()      # Stop voice control
        self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        
        self.send_alert_email(
            "SDV Vehicle Stopped",
            f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            print("[ERROR] Failed to grab frame")
            self.after(30, self.update_frame)
            return

        frame = cv2.flip(frame, 1)
        enhanced_frame = enhance_face(frame)
        
        # Reduce frame size for display
        window_width = self.winfo_width()
        if window_width < 900:
            display_size = (480, 360)
        else:
            display_size = (640, 480)
        
        display_frame = cv2.resize(enhanced_frame, display_size)
        
        # Gesture recognition and action (works for both authorized and temp authorized users)
        if self.gesture_recognizer:
            try:
                processed_frame, current_gesture = self.gesture_recognizer.process_frame(display_frame)
                if current_gesture and current_gesture in self.gesture_actions and self.engine_started:
                    self.gesture_actions[current_gesture]()
            except Exception as e:
                print(f"Gesture recognition error: {e}")
                processed_frame = display_frame
        else:
            processed_frame = display_frame
        
        current_time = time.time()
        
        # Handle temporary authorization differently
        if self.temp_authorized:
            # Skip face recognition for temporary users
            rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            # Show all faces as temporarily authorized
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 255), 2)
                cv2.putText(processed_frame, f"Temp Auth: {self.temp_authorized_name}", 
                        (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
            
            # Ensure engine and controls are enabled
            if not self.engine_started:
                self.trigger_engine_start()
                
            # Update status
            self.status_label.config(text="Temporary Access Active - All controls enabled")
            self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
        else:
            # Normal face authentication flow for non-temporary users
            rgb_frame = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            found_authorized = False
            found_unauthorized = False
            current_authorized_name = None
            any_face_detected = len(face_locations) > 0

            # Face detection and processing
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                if self.known_encodings:
                    matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
                    face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                    best_match_index = np.argmin(face_distances)

                    if matches[best_match_index]:
                        distance = face_distances[best_match_index]
                        name = self.known_names[best_match_index]

                        if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
                            found_authorized = True
                            current_authorized_name = name
                            print(f"[INFO] Authorized: {name}")
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                            cv2.putText(processed_frame, f"Authorized: {name}", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                            # Reset unauthorized counter
                            self.unauthorized_detection_count = 0
                            if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
                                self.after_cancel(self.vehicle_stop_timer)
                                self.vehicle_stop_timer = None
                                print("[SECURITY] Vehicle stop canceled - authorized user detected")
                        else:
                            found_unauthorized = True
                            print("[ALERT] Unauthorized access attempt detected!")
                            cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                            cv2.putText(processed_frame, "Unauthorized", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                    else:
                        found_unauthorized = True
                        print("[ALERT] Unknown face detected!")
                        cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(processed_frame, "Unknown", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                else:
                    found_unauthorized = True
                    print("[WARNING] No authorized users loaded from database.")
                    cv2.rectangle(processed_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                    cv2.putText(processed_frame, "No auth users", (left + 6, bottom - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            self.authorized_present = found_authorized

            # Update face detection time for inactivity check
            if any_face_detected:
                self.last_face_detection_time = current_time
            else:
                # Check for 48-hour inactivity
                idle_duration = current_time - self.last_face_detection_time
                if idle_duration > self.IDLE_ALERT_THRESHOLD:
                    self.send_alert_email(
                        "SDV Inactivity Alert",
                        f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
                    )
                    self.last_face_detection_time = current_time

            # Handle authorized user flow
            if found_authorized:
                self.stop_unauthorized_alarm()
                if self.authorization_start_time == 0:
                    self.authorization_announced = False
                    self.authorization_start_time = current_time
                elif current_time - self.authorization_start_time >= AUTHORIZATION_DELAY:
                    if not self.engine_started:
                        self.trigger_engine_start()
                    if not self.authorization_announced:
                        self.status_label.config(text="User Authorized! You can now start the car.")
                        self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                        self.authorization_announced = True
                else:
                    self.status_label.config(text=f"Authorized: {current_authorized_name}. Verifying...")
                    self.alert_indicator.config(text="VERIFYING...", foreground="blue")
            else:
                self.authorization_start_time = 0

            # Handle unauthorized detection
            if found_unauthorized:
                self.unauthorized_detected = True
                self.status_label.config(text="WARNING: Unauthorized person detected!")
                self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
                self.play_unauthorized_alarm()

                # Increment counter and check for threshold
                self.unauthorized_detection_count += 1
                print(f"[ALERT] Unauthorized detection count: {self.unauthorized_detection_count}")

                if THEFT_DETECTION_ENABLED and self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
                    # Send alert immediately on 3rd detection
                    self.send_alert_email(
                        "SDV Security Alert: Unauthorized Person Detected",
                        f"Unauthorized person detected 3 consecutive times at {time.strftime('%Y-%m-%d %H:%M:%S')}. Vehicle will stop in 3 minutes unless authorized user appears."
                    )
                    
                    # Only schedule stop if not already scheduled
                    if self.vehicle_stop_timer is None:
                        self.vehicle_stop_timer = self.after(self.EMERGENCY_STOP_DELAY * 1000, self.stop_vehicle)
                        print("[SECURITY] Vehicle stop scheduled in 3 minutes")
                    
                    self.unauthorized_detection_count = 0
                    self.last_unauthorized_alert_time = current_time
                    self.engine_started = False

            elif not found_unauthorized and not found_authorized:
                self.unauthorized_detected = False
                self.status_label.config(text="Waiting for authorized person...")
                self.alert_indicator.config(text="", foreground="")
                self.stop_unauthorized_alarm()

        # Update vehicle status display
        status_text = f"Vehicle Status: {'Connected' if self.vehicle_connected else 'Disconnected'} | "
        status_text += f"Engine: {'Running' if self.engine_started else 'Off'} | "
        status_text += f"Mode: {'SIMULATION' if self.simulation_mode else 'REAL'}"
        if self.temp_authorized:
            remaining_time = self.otp_expiry - datetime.now()
            hours = max(0, remaining_time.total_seconds() / 3600)
            status_text += f" | Temp Access: {hours:.1f}h remaining"
        self.vehicle_status_label.config(text=status_text)

        # Display the processed frame
        img = Image.fromarray(cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB))
        imgtk = ImageTk.PhotoImage(image=img)
        self.camera_label.imgtk = imgtk
        self.camera_label.configure(image=imgtk)

        self.after(30, self.update_frame)

    def on_closing(self):
        """Cleanup when closing the application"""
        self.stop_unauthorized_alarm()
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
        self.stop_voice_control()  # Ensure voice control is stopped
        self.cap.release()
        cv2.destroyAllWindows()
        self.destroy()

if __name__ == "__main__":
    app = SDVFaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
    
    
    