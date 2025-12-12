import cv2
import face_recognition
import numpy as np
import os
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
from sklearn.svm import SVC
import pickle

# ==== Create Directories for Storage ====
if not os.path.exists('images'):
    os.makedirs('images')

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_NATIONAL_ID = "national_id"
COLUMN_USERS_EMAIL = "email"
COLUMN_SAMPLES_ID = "id"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_NO = "sample_no"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"
COLUMN_SAMPLES_IMAGE_PATH = "image_path"

# ==== Setup MySQL Connection ====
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


# ==== Enhance frame for low illumination ====
def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

# ==== Save user details to MySQL and get ID ====
def save_user_details_to_mysql(user_name, national_id):
    connection = connect_to_mysql()
    user_id = None
    if connection:
        cursor = connection.cursor()
        try:
            query = f"INSERT INTO {DATABASE_TABLE_USERS} ({COLUMN_USERS_NAME}, {COLUMN_USERS_NATIONAL_ID}) VALUES (%s, %s)"
            cursor.execute(query, (user_name, national_id))
            connection.commit()
            user_id = cursor.lastrowid  # Get the auto-generated ID
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to save user details: {err}")
        finally:
            cursor.close()
            connection.close()
    return user_id

# ==== GUI Class ====
class FaceAuthGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Face Registration (Capture Switch Mode)")
        self.geometry("650x600")
        self.resizable(False, False)

        self.registration_mode = True
        self.registering_name = ""
        self.registering_national_id = ""
        self.current_user_id = None
        self.captured_count = 0
        self.capturing_faces = False
        self.capture_target = 100  # default 100

        self.create_widgets()
        self.init_camera()
        self.update_frame()

    def create_widgets(self):
        self.camera_label = ttk.Label(self)
        self.camera_label.pack(pady=5)

        self.registration_frame = ttk.LabelFrame(self, text="User Registration")
        self.registration_frame.pack(pady=5, padx=10, fill="x")

        ttk.Label(self.registration_frame, text="Enter Name:").grid(row=0, column=0, padx=5, pady=5)
        self.name_entry = ttk.Entry(self.registration_frame)
        self.name_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(self.registration_frame, text="Enter National ID:").grid(row=1, column=0, padx=5, pady=5)
        self.national_id_entry = ttk.Entry(self.registration_frame)
        self.national_id_entry.grid(row=1, column=1, padx=5, pady=5)

        ttk.Label(self.registration_frame, text="Select Images to Capture:").grid(row=2, column=0, padx=5, pady=5)
        self.capture_target_var = tk.StringVar(value="100")
        self.capture_options = ttk.Combobox(self.registration_frame, textvariable=self.capture_target_var, state="readonly")
        self.capture_options['values'] = ("100", "200", "300", "500", "Custom")
        self.capture_options.grid(row=2, column=1, padx=5, pady=5)
        self.capture_options.bind("<<ComboboxSelected>>", self.capture_option_selected)

        self.custom_capture_entry = ttk.Entry(self.registration_frame, state="disabled")
        self.custom_capture_entry.grid(row=3, column=1, padx=5, pady=5)

        self.capture_button = ttk.Button(self.registration_frame, text="Start Face Capture", command=self.start_capture)
        self.capture_button.grid(row=4, column=0, columnspan=2, pady=5)

        self.train_button = ttk.Button(self, text="Train", command=self.train_model)
        self.train_button.pack(pady=5)

        self.capture_count_label = ttk.Label(self, text=f"Captured Images: 0 / {self.capture_target}")
        self.capture_count_label.pack(pady=5)

        self.quit_button = ttk.Button(self, text="Quit", command=self.on_closing)
        self.quit_button.pack(pady=5)

    def capture_option_selected(self, event=None):
        selected = self.capture_target_var.get()
        if selected == "Custom":
            self.custom_capture_entry.config(state="normal")
        else:
            self.custom_capture_entry.config(state="disabled")

    def init_camera(self):
        self.video_capture = cv2.VideoCapture(0)
        if not self.video_capture.isOpened():
            messagebox.showerror("Camera Error", "Could not open webcam.")
            self.destroy()

    def start_capture(self):
        name = self.name_entry.get().strip()
        national_id = self.national_id_entry.get().strip()
        if name and national_id:
            selected = self.capture_target_var.get()
            if selected == "Custom":
                try:
                    self.capture_target = int(self.custom_capture_entry.get())
                    if self.capture_target <= 0:
                        raise ValueError
                except ValueError:
                    messagebox.showerror("Input Error", "Please enter a valid positive integer for custom capture target.")
                    return
            else:
                self.capture_target = int(selected)

            self.registration_mode = True
            self.registering_name = name
            self.registering_national_id = national_id
            self.captured_count = 0
            self.update_capture_count()
            self.current_user_id = save_user_details_to_mysql(name, national_id)
            if self.current_user_id:
                self.capturing_faces = True
                messagebox.showinfo("Registration", f"Capturing started for '{name}' (ID: {national_id}).")
            else:
                messagebox.showerror("Database Error", "Failed to get User ID. Aborting registration.")
        else:
            messagebox.showerror("Input Error", "Please enter both Name and National ID.")

    def update_capture_count(self):
        self.capture_count_label.config(text=f"Captured Images: {self.captured_count} / {self.capture_target}")

    def save_face_data_to_mysql(self, user_id, encoding, image_path):
        connection = connect_to_mysql()
        if connection:
            cursor = connection.cursor()
            encoding_bytes = np.array(encoding, dtype=np.float64).tobytes()
            sample_no = self.captured_count + 1
            try:
                query = f"INSERT INTO {DATABASE_TABLE_FACE_SAMPLES} ({COLUMN_SAMPLES_USER_ID}, {COLUMN_SAMPLES_NO}, {COLUMN_SAMPLES_FACE_ENCODING}, {COLUMN_SAMPLES_IMAGE_PATH}) VALUES (%s, %s, %s, %s)"
                cursor.execute(query, (user_id, sample_no, encoding_bytes, image_path))
                connection.commit()
                return True
            except mysql.connector.Error as err:
                messagebox.showerror("Database Error", f"Failed to save face data to MySQL: {err}")
                return False
            finally:
                cursor.close()
                connection.close()
        return False

    def update_frame(self):
        ret, frame = self.video_capture.read()
        if not ret:
            self.after(10, self.update_frame)
            return

        frame = cv2.flip(frame, 1)
        small_frame = cv2.resize(frame, (320, 240))  # Smaller frame for faster processing
        enhanced_frame = enhance_face(small_frame)
        rgb_small_frame = cv2.cvtColor(enhanced_frame, cv2.COLOR_BGR2RGB)

        if self.capturing_faces:
            face_locations = face_recognition.face_locations(rgb_small_frame)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)

            for (top, right, bottom, left), encoding in zip(face_locations, face_encodings):
                top *= 2
                right *= 2
                bottom *= 2
                left *= 2

                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

                image_filename = f"{self.current_user_id}_{self.registering_name.replace(' ', '_')}_{self.captured_count + 1}.jpg"
                image_path = os.path.join("images", image_filename)

                face_crop = frame[top:bottom, left:right]

                try:
                    cv2.imwrite(image_path, face_crop)
                    self.save_face_data_to_mysql(self.current_user_id, encoding, image_path)
                    self.captured_count += 1
                    self.update_capture_count()
                    time.sleep(0.05)  # small pause to avoid camera overload
                except Exception as e:
                    print(f"Error saving image or DB: {e}")

                if self.captured_count >= self.capture_target:
                    self.capturing_faces = False
                    messagebox.showinfo("Done", f"Captured {self.capture_target} face samples successfully.")
                    break

        img = Image.fromarray(rgb_small_frame)
        imgtk = ImageTk.PhotoImage(image=img)
        self.camera_label.imgtk = imgtk
        self.camera_label.configure(image=imgtk)

        self.after(10, self.update_frame)

    def train_model(self):
        # Load face samples from database for training
        connection = connect_to_mysql()
        if connection:
            cursor = connection.cursor()
            try:
                query = f"SELECT {COLUMN_SAMPLES_USER_ID}, {COLUMN_SAMPLES_FACE_ENCODING} FROM {DATABASE_TABLE_FACE_SAMPLES}"
                cursor.execute(query)
                rows = cursor.fetchall()
                
                if not rows:
                    messagebox.showerror("Training Error", "No face samples found to train the model.")
                    return

                X_train = []  # List to store face encodings
                y_train = []  # List to store corresponding user IDs

                for row in rows:
                    user_id, encoding_bytes = row
                    encoding = np.frombuffer(encoding_bytes, dtype=np.float64)  # Convert bytes back to np array
                    X_train.append(encoding)
                    y_train.append(user_id)

                # Convert lists to numpy arrays
                X_train = np.array(X_train)
                y_train = np.array(y_train)

                # Train a Support Vector Classifier (SVC) on the face encodings
                clf = SVC(kernel='linear', probability=True)
                clf.fit(X_train, y_train)

                # Save the trained model to a file using pickle
                with open("face_recognition_model.pkl", "wb") as model_file:
                    pickle.dump(clf, model_file)

                messagebox.showinfo("Training Success", "Model trained successfully!")

            except mysql.connector.Error as err:
                messagebox.showerror("Database Error", f"Failed to load face samples: {err}")
            except Exception as e:
                messagebox.showerror("Training Error", f"An error occurred during training: {e}")
            finally:
                cursor.close()
                connection.close()
            
    def on_closing(self):
        if messagebox.askokcancel("Quit", "Do you want to quit?"):
            if self.video_capture.isOpened():
                self.video_capture.release()
            cv2.destroyAllWindows()
            self.destroy()

if __name__ == "__main__":
    app = FaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()



