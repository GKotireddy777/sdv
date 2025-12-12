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
import bcrypt
import re
from datetime import datetime

# ==== Create Directories for Storage ====
if not os.path.exists('images'):
    os.makedirs('images')

# ==== Database Settings ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_VEHICLE_REG = "vehicle_registration_number"
COLUMN_USERS_EMAIL = "email"
COLUMN_USERS_PHONE = "phone"
COLUMN_USERS_PASSWORD = "password"
COLUMN_SAMPLES_ID = "id"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_NO = "sample_no"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"
COLUMN_SAMPLES_IMAGE_PATH = "image_path"

# ==== Setup MySQL Connection ====
# def connect_to_mysql():
#     try:
#         return mysql.connector.connect(
#             host="172.22.204.189",
#             user="kot",
#             password="abassakanni",
#             database="face_auth"
#         )
#     except mysql.connector.Error as err:
#         messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")
#         return None

def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="koti",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")                                                                                                                
        return None
    
    

# ==== Validation Functions ====
def validate_password(password, confirm_password):
    if password != confirm_password:
        return False, "Passwords do not match"
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one digit"
    return True, ""

def validate_phone(phone):
    return re.match(r'^\+?[0-9]{10,15}$', phone) is not None

# ==== Save User Details ====
def save_user_details_to_mysql(user_name, vehicle_reg, email, phone, password):
    connection = connect_to_mysql()
    user_id = None
    if connection:
        cursor = connection.cursor()
        try:
            hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            query = f"""INSERT INTO {DATABASE_TABLE_USERS} 
                      ({COLUMN_USERS_NAME}, {COLUMN_USERS_VEHICLE_REG}, 
                      {COLUMN_USERS_EMAIL}, {COLUMN_USERS_PHONE}, 
                      {COLUMN_USERS_PASSWORD}) 
                      VALUES (%s, %s, %s, %s, %s)"""
            cursor.execute(query, (user_name, vehicle_reg, email, phone, hashed_pw))
            connection.commit()
            user_id = cursor.lastrowid
            print(f"""User registered successfully:
                  Name: {user_name}
                  Vehicle: {vehicle_reg}
                  Email: {email}
                  Phone: {phone}""")
        except mysql.connector.IntegrityError as err:
            if "unique_phone" in str(err):
                messagebox.showerror("Registration Error", "Phone number already registered")
            elif "unique_email" in str(err):
                messagebox.showerror("Registration Error", "Email already registered")
            elif "unique_vehicle_reg" in str(err):
                messagebox.showerror("Registration Error", "Vehicle already registered")
            else:
                messagebox.showerror("Database Error", f"Registration failed: {err}")
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to save user details: {err}")
        finally:
            cursor.close()
            connection.close()
    return user_id

class FaceAuthGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Vehicle Owner Registration")
        self.geometry("1000x800")
        self.resizable(True, True)
        
        self.registering_name = ""
        self.registering_vehicle_reg = ""
        self.registering_email = ""
        self.registering_phone = ""
        self.current_user_id = None
        self.captured_count = 0
        self.capturing_faces = False
        self.capture_target = 100
        self.frame_counter = 0
        
        self.create_widgets()
        self.init_camera()
        self.update_frame()

    def create_widgets(self):
        # Main container with scrollbar
        main_frame = ttk.Frame(self)
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Create a canvas and scrollbar
        canvas = tk.Canvas(main_frame)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        # Configure the canvas
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Create window in canvas for scrollable frame
        canvas.create_window((0, 0), window=scrollable_frame, anchor="center")
        
        # Bind the configure event to update scroll region
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )
        
        # Bind mousewheel to scroll
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        # Centered container for all content
        center_container = ttk.Frame(scrollable_frame)
        center_container.pack(expand=True)
        
        # Camera view with fixed size
        self.camera_frame = ttk.Frame(center_container, width=640, height=480)
        self.camera_frame.pack(pady=10)
        self.camera_frame.pack_propagate(False)
        self.camera_label = ttk.Label(self.camera_frame)
        self.camera_label.pack(fill='both', expand=True)
        
        # Registration form - centered
        form_frame = ttk.LabelFrame(center_container, text="Registration Form", padding=15)
        form_frame.pack(pady=10)
        
        # Form fields
        fields = [
            ("Full Name:", "name_entry"),
            ("Vehicle Registration Number:", "vehicle_reg_entry"),
            ("Email Address:", "email_entry"),
            ("Phone Number:", "phone_entry"),
            ("Password:", "password_entry", True),
            ("Confirm Password:", "confirm_password_entry", True)
        ]
        
        for i, (label, attr, *options) in enumerate(fields):
            ttk.Label(form_frame, text=label).grid(row=i, column=0, padx=5, pady=5, sticky="e")
            entry = ttk.Entry(form_frame, show="•" if options else "", width=30)
            entry.grid(row=i, column=1, padx=5, pady=5, sticky="ew")
            setattr(self, attr, entry)
        
        form_frame.columnconfigure(1, weight=1)
        
        ttk.Label(form_frame, text="Face Samples:").grid(row=6, column=0, padx=5, pady=5, sticky="e")
        self.capture_target_var = tk.StringVar(value="100")
        self.capture_options = ttk.Combobox(
            form_frame, 
            textvariable=self.capture_target_var, 
            values=["100", "150", "200"], 
            state="readonly",
            width=27
        )
        self.capture_options.grid(row=6, column=1, padx=5, pady=5, sticky="w")
        
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=7, column=0, columnspan=2, pady=15)
        
        self.capture_button = ttk.Button(
            button_frame, 
            text="Start Registration", 
            command=self.start_capture,
            style="Accent.TButton"
        )
        self.capture_button.pack(side="left", padx=5)
        
        self.train_button = ttk.Button(
            button_frame, 
            text="Train Model", 
            command=self.train_model
        )
        self.train_button.pack(side="left", padx=5)
        
        status_frame = ttk.Frame(center_container)
        status_frame.pack(pady=10)
        
        self.capture_count_label = ttk.Label(
            status_frame, 
            text=f"Captured: 0/{self.capture_target}",
            font=('Helvetica', 10)
        )
        self.capture_count_label.pack()
        
        self.status_label = ttk.Label(
            status_frame, 
            text="",
            foreground="red",
            font=('Helvetica', 10, 'bold')
        )
        self.status_label.pack()
        
        self.style = ttk.Style()
        self.style.configure("Accent.TButton", foreground="green", background="#4CAF50")

    def init_camera(self):
        self.video_capture = cv2.VideoCapture(0)
        self.video_capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.video_capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if not self.video_capture.isOpened():
            messagebox.showerror("Error", "Could not access camera")
            self.destroy()

    def start_capture(self):
        name = self.name_entry.get().strip()
        vehicle_reg = self.vehicle_reg_entry.get().strip().upper()
        email = self.email_entry.get().strip().lower()
        phone = self.phone_entry.get().strip()
        password = self.password_entry.get()
        confirm_password = self.confirm_password_entry.get()
        
        if not all([name, vehicle_reg, email, phone, password, confirm_password]):
            self.status_label.config(text="All fields are required")
            return
            
        if not validate_phone(phone):
            self.status_label.config(text="Invalid phone number format")
            return
            
        valid, message = validate_password(password, confirm_password)
        if not valid:
            self.status_label.config(text=message)
            return
            
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            self.status_label.config(text="Invalid email format")
            return
            
        if len(vehicle_reg) < 6:
            self.status_label.config(text="Vehicle registration must be 6+ characters")
            return
            
        self.capture_target = int(self.capture_target_var.get())
        self.registering_name = name
        self.registering_vehicle_reg = vehicle_reg
        self.registering_email = email
        self.registering_phone = phone
        self.captured_count = 0
        
        self.current_user_id = save_user_details_to_mysql(name, vehicle_reg, email, phone, password)
        
        if self.current_user_id:
            self.capturing_faces = True
            self.update_capture_count()
            self.status_label.config(text=f"Registration started for {name}", foreground="green")
        else:
            self.status_label.config(text="Failed to register user", foreground="red")

    def update_capture_count(self):
        self.capture_count_label.config(text=f"Captured: {self.captured_count}/{self.capture_target}")

    def update_frame(self):
        ret, frame = self.video_capture.read()
        self.frame_counter += 1
        
        if self.frame_counter % 2 == 0:
            self.after(10, self.update_frame)
            return
            
        if ret:
            frame = cv2.flip(frame, 1)
            frame = cv2.resize(frame, (640, 480))
            
            if self.capturing_faces:
                small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
                rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                
                face_locations = face_recognition.face_locations(rgb_small_frame)
                face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
                
                for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                    top *= 2; right *= 2; bottom *= 2; left *= 2
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    
                    if self.captured_count < self.capture_target:
                        img_name = f"{self.current_user_id}_{self.captured_count + 1}.jpg"
                        img_path = os.path.join("images", img_name)
                        cv2.imwrite(img_path, frame[top:bottom, left:right])
                        
                        self.save_face_data_to_mysql(
                            self.current_user_id,
                            face_encoding,
                            img_path,
                            self.captured_count + 1
                        )
                        
                        self.captured_count += 1
                        self.update_capture_count()
                        
                        if self.captured_count >= self.capture_target:
                            self.capturing_faces = False
                            self.status_label.config(
                                text=f"Completed {self.capture_target} face samples",
                                foreground="green"
                            )
                            break
            
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            imgtk = ImageTk.PhotoImage(image=img)
            self.camera_label.imgtk = imgtk
            self.camera_label.configure(image=imgtk)
        
        self.after(10, self.update_frame)

    def save_face_data_to_mysql(self, user_id, encoding, image_path, sample_no):
        connection = connect_to_mysql()
        if connection:
            cursor = connection.cursor()
            try:
                encoding_bytes = np.array(encoding, dtype=np.float64).tobytes()
                query = f"""INSERT INTO {DATABASE_TABLE_FACE_SAMPLES} 
                          ({COLUMN_SAMPLES_USER_ID}, {COLUMN_SAMPLES_NO}, 
                          {COLUMN_SAMPLES_FACE_ENCODING}, {COLUMN_SAMPLES_IMAGE_PATH}) 
                          VALUES (%s, %s, %s, %s)"""
                cursor.execute(query, (user_id, sample_no, encoding_bytes, image_path))
                connection.commit()
                return True
            except mysql.connector.Error as err:
                messagebox.showerror("Database Error", f"Failed to save face data: {err}")
                return False
            finally:
                cursor.close()
                connection.close()
        return False

    def train_model(self):
        connection = connect_to_mysql()
        if connection:
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute(f"""
                    SELECT s.{COLUMN_SAMPLES_FACE_ENCODING}, u.{COLUMN_USERS_ID}
                    FROM {DATABASE_TABLE_FACE_SAMPLES} s
                    JOIN {DATABASE_TABLE_USERS} u ON s.{COLUMN_SAMPLES_USER_ID} = u.{COLUMN_USERS_ID}
                """)
                samples = cursor.fetchall()
                
                if not samples:
                    messagebox.showwarning("Training", "No face samples available")
                    return
                
                X = []
                y = []
                for sample in samples:
                    encoding = np.frombuffer(sample[COLUMN_SAMPLES_FACE_ENCODING], dtype=np.float64)
                    X.append(encoding)
                    y.append(sample[COLUMN_USERS_ID])
                
                clf = SVC(kernel='linear', probability=True)
                clf.fit(X, y)
                
                with open("face_model.pkl", "wb") as f:
                    pickle.dump(clf, f)
                
                messagebox.showinfo("Success", "Model trained successfully")
                
            except Exception as e:
                messagebox.showerror("Error", f"Training failed: {str(e)}")
            finally:
                cursor.close()
                connection.close()

    def on_closing(self):
        if messagebox.askokcancel("Quit", "Do you want to exit the application?"):
            if hasattr(self, 'video_capture') and self.video_capture.isOpened():
                self.video_capture.release()
            cv2.destroyAllWindows()
            self.destroy()

if __name__ == "__main__":
    app = FaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()