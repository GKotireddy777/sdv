import cv2
import face_recognition
import numpy as np
import os
import mysql.connector
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import time
import threading  # For timing auto-stop of alarm
import smtplib
from email.mime.text import MIMEText
import pyttsx3  # For text-to-speech
import winsound  # For playing sound on Windows

# ==== Configuration ====
AUTHENTICATION_THRESHOLD = 0.3  # Adjusted threshold - experiment with values between 0.4 and 0.6
UNAUTHORIZED_DETECTION_INTERVAL = 5  # Check for unauthorized every N seconds
NO_AUTHORIZED_FACE_INTERVAL = 10  # Check for no authorized face every N seconds
ALERT_COOLDOWN = 60  # Prevent repeated alerts within N seconds
THEFT_DETECTION_ENABLED = True  # Enable/disable theft detection logic
ENGINE_TRIGGER_ENABLED = True  # Enable/disable engine trigger message
AUTHORIZATION_DELAY = 5  # Capture frames for 5 seconds before authorizing
DISPLAY_AUTHORIZATION_TEXT = True # Control whether to display text on screen
UNAUTHORIZED_SOUND_FILE = "sounds/siren.wav"  # Replace with the path to your alarm sound file

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"  # Replace with your email
SENDER_PASSWORD = "qbauposkdhzojmcu"  # Replace with your email password
RECEIVER_EMAIL = "herberzs70@gmail.com"  # Replace with the owner's email

last_alert_time = 0
engine_started = False  # Flag to track if the engine start message was triggered
unauthorized_alarm_active = False # Flag to prevent continuous alarm

# ==== Database Table Definition ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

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

# ==== Initialize Webcam (Assuming Internal Car Camera - Adjust Index if Needed) ====
video_capture = cv2.VideoCapture(0)
if not video_capture.isOpened():
    messagebox.showerror("Camera Error", "Could not open internal camera.")
    exit()

# ==== Function for Low Illumination Handling ====
def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

# ==== Function to Send Email Alert ====
def send_alert_email(subject, body):
    global last_alert_time
    current_time = time.time()
    if EMAIL_ENABLED and (current_time - last_alert_time > ALERT_COOLDOWN):
        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = RECEIVER_EMAIL

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [RECEIVER_EMAIL], msg.as_string())
            print("Alert email sent successfully!")
            last_alert_time = current_time
        except Exception as e:
            print(f"Error sending email alert: {e}")
    elif not EMAIL_ENABLED:
        print("Email alerts are disabled.")
    elif (current_time - last_alert_time <= ALERT_COOLDOWN):
        print("Alert cooldown active. Not sending email.")

# ==== Function to Load Authorized Encodings from MySQL ====
def load_authorized_encodings_from_mysql():
    known_encodings = []
    known_names_auth = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            # Join the users table with the face_samples table to get the name and encoding
            query = f"SELECT u.{COLUMN_USERS_NAME}, fs.{COLUMN_SAMPLES_FACE_ENCODING} FROM {DATABASE_TABLE_USERS} u JOIN {DATABASE_TABLE_FACE_SAMPLES} fs ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"
            cursor.execute(query)
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                encoding_bytes = row[1]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to load encodings from MySQL: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth

# ==== GUI Class for Continuous Authentication ====
class SDVFaceAuthGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SDV Continuous Face Authentication")
        self.geometry("600x480")
        self.resizable(False, False)

        self.engine = pyttsx3.init()  # Initialize TTS engine
        self.voices = self.engine.getProperty('voices') # Get available voices

        female_voice_id = None
        for voice in self.voices:
            if hasattr(voice, 'gender') and voice.gender == 'female':
                female_voice_id = voice.id
                break
            elif 'female' in voice.name.lower(): # Try name-based identification as a fallback
                female_voice_id = voice.id
                break

        if female_voice_id:
            self.engine.setProperty('voice', female_voice_id)
            print(f"Female voice set to: {self.engine.getProperty('voice')}")
        else:
            print("No female voice found. Using default voice.")

        self.AUTHORIZED_NAMES = set()  # Initialize as an instance attribute
        self.authorized_present = False
        self.unauthorized_detected = False
        self.last_unauthorized_check = time.time()
        self.last_no_authorized_check = time.time()
        self.known_encodings = []
        self.known_names = []
        self.engine_started = False  # Local flag for engine start message
        self.authorization_start_time = 0  # Time when authorized face is first detected
        self.load_auth_data()
        self.unauthorized_alarm_active = False # Instance attribute for alarm state

        self.camera_label = ttk.Label(self)
        self.camera_label.pack(pady=10)

        self.status_label = ttk.Label(self, text="System Initialized. Waiting for authorized person.")
        self.status_label.pack(pady=10)

        # Default label for alert (no custom styles)
        self.alert_indicator = ttk.Label(self, text="", font=("Arial", 16, "bold"))
        self.alert_indicator.pack(pady=10)

        self.update_frame()

    def load_auth_data(self):
        encodings, names = load_authorized_encodings_from_mysql()
        self.known_encodings = encodings
        self.known_names = names
        self.AUTHORIZED_NAMES.update(names) # Populate authorized names from the database

    def trigger_engine_start(self):
        global engine_started
        if ENGINE_TRIGGER_ENABLED and not engine_started:
            if DISPLAY_AUTHORIZATION_TEXT:
                self.status_label.config(text="User Authorized! You can now start the car.")
                self.alert_indicator.config(text="AUTHORIZED", foreground="green")
            print("User Authorized! You can now start the car.")
            self.engine.say("User Authorized! You can now start the car.")
            self.engine.runAndWait()
            engine_started = True
            self.engine_started = True # Set local flag as well

    def play_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if not unauthorized_alarm_active:
            try:
                winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
                unauthorized_alarm_active = True
                print("Unauthorized alarm sounded!")
                # Stop automatically after 5 seconds
                threading.Timer(5, self.stop_unauthorized_alarm).start()
            except Exception as e:
                print(f"Error playing sound: {e}. Make sure '{UNAUTHORIZED_SOUND_FILE}' exists.")


    def stop_unauthorized_alarm(self):
        global unauthorized_alarm_active
        if unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            unauthorized_alarm_active = False
            print("Unauthorized alarm stopped.")

    def update_frame(self):
        ret, frame = video_capture.read()
        if ret:
            frame = cv2.flip(frame, 1)
            enhanced_frame = enhance_face(frame)
            rgb_enhanced_frame = cv2.cvtColor(enhanced_frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_enhanced_frame)
            face_encodings = face_recognition.face_encodings(rgb_enhanced_frame, face_locations)

            found_authorized = False
            found_unauthorized = False
            current_authorized_name = None
            current_time = time.time()  # Define current_time here

            for i, face_encoding in enumerate(face_encodings):
                top, right, bottom, left = face_locations[i]

                if self.known_encodings:
                    matches = face_recognition.compare_faces(self.known_encodings, face_encoding, tolerance=AUTHENTICATION_THRESHOLD)
                    face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                    best_match_index = np.argmin(face_distances)

                    name = "Unknown"
                    if matches[best_match_index]:
                        distance = face_distances[best_match_index]
                        if distance < AUTHENTICATION_THRESHOLD:
                            name = self.known_names[best_match_index]
                            if name in self.AUTHORIZED_NAMES:
                                found_authorized = True
                                current_authorized_name = name
                                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                                cv2.putText(frame, f"Authorized: {name} ({distance:.2f})", (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                            else:
                                found_unauthorized = True
                                cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                                cv2.putText(frame, f"Unauthorized: {name} ({distance:.2f})", (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                        else:
                            found_unauthorized = True
                            cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                            cv2.putText(frame, f"Unknown Face ({distance:.2f})", (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                    else:
                        found_unauthorized = True
                        cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(frame, "Unknown Face", (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                elif face_encodings: # If database is empty but a face is detected
                    found_unauthorized = True
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                    cv2.putText(frame, "No authorized users in database", (left + 6, bottom - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            self.authorized_present = found_authorized

            if found_authorized:
                self.stop_unauthorized_alarm() # Stop alarm if authorized person is present
                if self.authorization_start_time == 0:  # First time an authorized face is detected
                    self.authorization_start_time = current_time
                elif (current_time - self.authorization_start_time) >= AUTHORIZATION_DELAY:  # Check if 5 seconds have passed
                    if not self.engine_started:
                        self.trigger_engine_start()
                    if DISPLAY_AUTHORIZATION_TEXT:
                        self.status_label.config(text="User Authorized! You can now start the car.")
                        self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                else:
                    if DISPLAY_AUTHORIZATION_TEXT:
                        self.status_label.config(text=f"Authorized: {current_authorized_name}. Waiting for authorization...")
                        self.alert_indicator.config(text="AUTHORIZING...", foreground="blue")  # Or another color
            else:
                self.authorization_start_time = 0  # Reset timer if no authorized face
                if found_unauthorized and (current_time - self.last_unauthorized_check > UNAUTHORIZED_DETECTION_INTERVAL):
                    self.unauthorized_detected = True
                    self.status_label.config(text="WARNING: Unauthorized person detected!")
                    self.alert_indicator.config(text="UNAUTHORIZED!", foreground="red")
                    self.play_unauthorized_alarm() # Start the alarm
                    if THEFT_DETECTION_ENABLED:
                        send_alert_email("SDV Security Alert: Unauthorized Person Detected", f"An unauthorized person has been detected inside your vehicle at {time.strftime('%Y-%m-%d %H:%M:%S')}. Please check immediately.")
                    self.last_unauthorized_check = current_time
                    self.engine_started = False # Reset engine start flag if unauthorized is detected
                elif not found_unauthorized:
                    self.unauthorized_detected = False
                    self.status_label.config(text="Waiting for authorized person...")
                    self.alert_indicator.config(text="", foreground="")
                    self.stop_unauthorized_alarm() # Stop alarm if no unauthorized person
                    self.engine_started = False # Reset engine start flag if no unauthorized person
            if THEFT_DETECTION_ENABLED and not self.authorized_present and (current_time - self.last_no_authorized_check > NO_AUTHORIZED_FACE_INTERVAL):
                self.status_label.config(text="CRITICAL ALERT: No authorized person detected!")
                self.alert_indicator.config(text="NO AUTHORIZED DRIVER!", foreground="orange")
                send_alert_email("SDV Security Alert: Potential Theft!", f"No authorized driver has been detected in your vehicle for a while at {time.strftime('%Y-%m-%d %H:%M:%S')}. This could indicate a theft. Please check immediately.")
                self.last_no_authorized_check = current_time
                self.engine_started = False # Reset engine start flag
            elif self.authorized_present:
                self.last_no_authorized_check = current_time # Reset timer when authorized person is present

            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            imgtk = ImageTk.PhotoImage(image=img)
            self.camera_label.imgtk = imgtk
            self.camera_label.configure(image=imgtk)

        self.after(30, self.update_frame) # Adjust update interval as needed

    def on_closing(self):
        self.stop_unauthorized_alarm() # Ensure alarm stops on closing
        video_capture.release()
        cv2.destroyAllWindows()
        self.destroy()

if __name__ == "__main__":
    app = SDVFaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()