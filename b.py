from flask import Flask, render_template, Response, session, redirect, url_for, request, jsonify, flash
from flask_socketio import SocketIO, emit
import av
import io
from flask_wtf import FlaskForm, CSRFProtect
from wtforms import StringField, PasswordField
from wtforms.validators import DataRequired, Email, EqualTo
from forms import LoginForm
import threading
import cv2
import time
import os
import face_recognition
import numpy as np
import pickle
from datetime import datetime, timedelta
from gesture_recognizer import GestureRecognizer
from voice_commands import VehicleVoiceControl
import pyttsx3
import winsound
import smtplib
from email.mime.text import MIMEText
import bcrypt
import mysql.connector
import random
import string
from forms import ForgotPasswordForm, ResetPasswordForm
from aiortc import RTCPeerConnection, RTCSessionDescription, VideoStreamTrack
from aiortc.contrib.media import MediaBlackhole, MediaPlayer, MediaRecorder, MediaRelay
import json
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Initialize Flask app
app = Flask(__name__)
socketio = SocketIO(app, async_mode='threading')
app.secret_key = 'your-secret-key-here'  # Change this to a secure random key in production
csrf = CSRFProtect(app)

# ==== WebRTC Configuration ====
pcs = set()
relay = MediaRelay()
executor = ThreadPoolExecutor(max_workers=4)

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
MIN_TEMP_AUTH_MINUTES = 15
MAX_TEMP_AUTH_DAYS = 7
PASSWORD_RESET_OTP_LENGTH = 8
PASSWORD_RESET_OTP_VALID_MINUTES = 15
REMEMBER_ME_DURATION_DAYS = 30
SESSION_FILE = "user_session.dat"

# ==== Email Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Configuration ====
DATABASE_TABLE_USERS = "users"
DATABASE_TABLE_FACE_SAMPLES = "face_samples"
DATABASE_TABLE_OTPS = "vehicle_otps"
DATABASE_TABLE_PASSWORD_RESETS = "password_resets"
DATABASE_TABLE_REMEMBER_ME = "remember_me_tokens"
COLUMN_USERS_ID = "id"
COLUMN_USERS_NAME = "name"
COLUMN_USERS_EMAIL = "email"
COLUMN_USERS_VEHICLE_REG = "vehicle_registration_number"
COLUMN_USERS_PHONE = "phone"
COLUMN_USERS_PASSWORD = "password"
COLUMN_SAMPLES_USER_ID = "user_id"
COLUMN_SAMPLES_FACE_ENCODING = "face_encoding"

# ==== WebRTC Video Stream Track ====
class WebRTCVideoStreamTrack(VideoStreamTrack):
    def __init__(self, auth_system):
        super().__init__()
        self.auth_system = auth_system
        self.frame = None
        self.lock = threading.Lock()

    async def recv(self):
        pts, time_base = await self.next_timestamp()
        
        with self.lock:
            frame = self.auth_system.get_latest_frame()
            if frame is None:
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "No Camera Feed", (50, 240), 
                          cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            # Convert to video frame
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            video_frame = av.VideoFrame.from_ndarray(frame, format='rgb24')
            video_frame.pts = pts
            video_frame.time_base = time_base
            
            return video_frame

    def update_frame(self, frame):
        with self.lock:
            self.frame = frame

# ==== Helper Functions ====
def validate_password(password, confirm_password):
    if password != confirm_password:
        return False, "Passwords do not match"
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    if not any(char.isdigit() for char in password):
        return False, "Password must contain at least one number"
    if not any(char.isupper() for char in password):
        return False, "Password must contain at least one uppercase letter"
    if not any(char.islower() for char in password):
        return False, "Password must contain at least one lowercase letter"
    return True, "Password is valid"

def connect_to_mysql():
    return mysql.connector.connect(
        host="172.22.200.70",
        user="kot",
        password="abassakanni",
        database="face_auth"
    )

def save_session(user_id, token):
    session_data = {
        'user_id': user_id,
        'token': token,
        'expiry': (datetime.now() + timedelta(days=REMEMBER_ME_DURATION_DAYS)).isoformat()
    }
    try:
        with open(SESSION_FILE, 'wb') as f:
            pickle.dump(session_data, f)
    except Exception as e:
        print(f"Error saving session: {e}")

def load_session():
    try:
        if os.path.exists(SESSION_FILE):
            with open(SESSION_FILE, 'rb') as f:
                session_data = pickle.load(f)
                if datetime.fromisoformat(session_data['expiry']) > datetime.now():
                    return session_data
                else:
                    os.remove(SESSION_FILE)
    except Exception as e:
        print(f"Error loading session: {e}")
    return None

def delete_session():
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
    except Exception as e:
        print(f"Error deleting session: {e}")

def validate_remember_me_token(user_id, token):
    connection = connect_to_mysql()
    if not connection:
        return False
        
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT * FROM {DATABASE_TABLE_REMEMBER_ME} 
            WHERE user_id = %s AND token = %s AND expiry > NOW()
        """, (user_id, token))
        token_data = cursor.fetchone()
        return token_data is not None
    except mysql.connector.Error as err:
        print(f"Database error validating token: {err}")
        return False
    finally:
        if 'cursor' in locals():
            cursor.close()
        connection.close()

def create_remember_me_token(user_id):
    token = ''.join(random.choices(string.ascii_letters + string.digits, k=64))
    expiry = datetime.now() + timedelta(days=REMEMBER_ME_DURATION_DAYS)
    
    connection = connect_to_mysql()
    if not connection:
        return None
        
    try:
        cursor = connection.cursor()
        cursor.execute(f"""
            DELETE FROM {DATABASE_TABLE_REMEMBER_ME} 
            WHERE user_id = %s
        """, (user_id,))
        
        cursor.execute(f"""
            INSERT INTO {DATABASE_TABLE_REMEMBER_ME} 
            (user_id, token, expiry) 
            VALUES (%s, %s, %s)
        """, (user_id, token, expiry))
        connection.commit()
        return token
    except mysql.connector.Error as err:
        print(f"Database error creating token: {err}")
        connection.rollback()
        return None
    finally:
        if 'cursor' in locals():
            cursor.close()
        connection.close()

def enhance_face(frame):
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql(user_id=None):
    known_encodings = []
    known_names_auth = []
    known_emails = []
    known_vehicle_regs = []
    known_phones = []
    connection = connect_to_mysql()
    if connection:
        cursor = connection.cursor()
        try:
            base_query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, 
                            u.{COLUMN_USERS_VEHICLE_REG}, u.{COLUMN_USERS_PHONE},
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} 
                            FROM {DATABASE_TABLE_USERS} u 
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs 
                            ON u.{COLUMN_USERS_ID} = fs.{COLUMN_SAMPLES_USER_ID}"""
            
            if user_id:
                query = base_query + f" WHERE u.{COLUMN_USERS_ID} = %s"
                cursor.execute(query, (user_id,))
            else:
                query = base_query
                cursor.execute(query)
                
            results = cursor.fetchall()
            for row in results:
                name = row[0]
                email = row[1]
                vehicle_reg = row[2]
                phone = row[3]
                encoding_bytes = row[4]
                encoding = np.frombuffer(encoding_bytes, dtype=np.float64)
                known_encodings.append(encoding)
                known_names_auth.append(name)
                known_emails.append(email)
                known_vehicle_regs.append(vehicle_reg)
                known_phones.append(phone)
        except mysql.connector.Error as err:
            print(f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails, known_vehicle_regs, known_phones

# ==== Core Classes ====
class VehicleControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.connected = False
        self.engine_running = False
        self.vehicle_speed = 0
        
    def connect(self):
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
        return {
            'connected': self.connected,
            'engine_running': self.engine_running,
            'speed': self.vehicle_speed,
            'mode': 'SIMULATION' if self.simulation_mode else 'REAL'
        }

class SDVFaceAuthSystem:
    def __init__(self, simulation_mode=True):
        self.logged_in = False
        self.logged_in_user_id = None
        self.logged_in_user_email = None
        self.logged_in_user_name = None
        self.remember_me = False
        
        self.camera_lock = threading.Lock()
        self.last_frame = None
        self.frame_available = threading.Event()
        self.frame_buffer = None
        self.frame_timestamp = 0
        self.streaming_active = False
        self.capture_thread = None
        
        self.known_encodings = []
        self.known_names = []
        self.known_emails = []
        self.known_vehicle_regs = []
        self.known_phones = []
        self.AUTHORIZED_NAMES = set()
        
        self.temp_face_encodings = []
        self.temp_face_expiry = None
        self.capturing_temp_face = False
        self.temp_face_capture_start = 0
        self.temp_face_captured = False
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        self.current_otp = None
        self.otp_expiry = None
        self.TEMP_FACE_CAPTURE_DURATION = 30
        
        self.engine_started = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
        self.authorized_present = False
        self.unauthorized_detected = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
        self.last_unauthorized_alert_time = 0
        
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180
        self.initialize_controls()
        
        self.cap = None
        self.camera_active = False
        self.webrtc_track = WebRTCVideoStreamTrack(self)

    def initialize_controls(self):
        try:
            self.gesture_recognizer = GestureRecognizer()
            self.gesture_actions = {
                "volume_up": self.increase_volume,
                "volume_down": self.decrease_volume,
                "zoom_in": self.zoom_in,
                "zoom_out": self.zoom_out
            }
            self.gesture_control_active = False
        except Exception as e:
            print(f"Gesture recognizer init failed: {e}")
            self.gesture_recognizer = None
        
        try:
            self.voice_control = VehicleVoiceControl(self.simulation_mode)
            self.voice_control_active = False
            self.engine = pyttsx3.init()
            voices = self.engine.getProperty('voices')
            female_voice = next((v for v in voices if 'female' in v.name.lower()), voices[0])
            self.engine.setProperty('voice', female_voice.id)
        except Exception as e:
            print(f"Voice control init failed: {e}")
            self.voice_control = None
            self.engine = None
         
    def get_h264_frame(self):
        """Capture and return frame encoded as H.264"""
        with self.camera_lock:
            if not self.camera_active or not self.cap or not self.cap.isOpened():
                return None
                
            ret, frame = self.cap.read()
            if not ret:
                return None
                
            frame = cv2.flip(frame, 1)
            
            # Convert to H.264 using PyAV
            container = av.open('memory:', format='mp4', mode='w')
            stream = container.add_stream('h264', rate=30)
            stream.width = 640
            stream.height = 480
            stream.pix_fmt = 'yuv420p'
            
            frame_av = av.VideoFrame.from_ndarray(frame, format='bgr24')
            for packet in stream.encode(frame_av):
                container.mux(packet)
                
            container.close()
            return container        

    def start_camera(self):
        with self.camera_lock:
            if self.cap and self.cap.isOpened():
                return True

            # Try different backends and indices
            backends = [
                cv2.CAP_DSHOW,  # DirectShow (Windows)
                cv2.CAP_MSMF,   # Microsoft Media Foundation
                cv2.CAP_ANY     # Auto-detect
            ]
            
            for backend in backends:
                for i in [1, 2]:
                    self.cap = cv2.VideoCapture(i, backend)
                    if self.cap.isOpened():
                        print(f"Camera opened with backend {backend} index {i}")
                        # Optimized camera settings
                        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                        self.cap.set(cv2.CAP_PROP_FPS, 30)
                        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimal buffer
                        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)    # Disable autofocus
                        self.cap.set(cv2.CAP_PROP_HW_ACCELERATION, 1)
                        self.streaming_active = True
                        
                        # Start dedicated capture thread
                        self.capture_thread = threading.Thread(
                            target=self._capture_frames, 
                            daemon=True
                        )
                        self.capture_thread.start()
                        return True
                    elif self.cap:
                        self.cap.release()
                        self.cap = None
            
            print("Error: Could not open any camera")
            return False

    def _capture_frames(self):
        while self.streaming_active:
            with self.camera_lock:
                if not self.cap or not self.cap.isOpened():
                    time.sleep(0.1)
                    continue
                    
                ret, frame = self.cap.read()
                if not ret:
                    print("Frame capture failed")
                    time.sleep(0.1)
                    continue
                
                # Minimal processing in capture thread
                frame = cv2.flip(frame, 1)
                self.frame_buffer = frame
                self.frame_timestamp = time.time()
                self.webrtc_track.update_frame(frame)

    def get_latest_frame(self):
        with self.camera_lock:
            if self.frame_buffer is None:
                # Return blank frame if no camera feed
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "No Camera Feed", (50, 240), 
                          cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                return frame
            return self.frame_buffer

    def get_frame(self):
        with self.camera_lock:
            if not self.camera_active or not self.cap or not self.cap.isOpened():
                if not self.start_camera():
                    return None
                    
            ret, frame = self.cap.read()
            if not ret:
                print("Failed to read frame, reinitializing camera...")
                self.stop_camera()
                if not self.start_camera():
                    return None
                ret, frame = self.cap.read()
                if not ret:
                    return None
            
            frame = cv2.flip(frame, 1)
            self.last_frame = frame
            self.frame_available.set()
            return frame

    def stop_camera(self):
        self.streaming_active = False
        if self.capture_thread:
            self.capture_thread.join(timeout=1)
            
        with self.camera_lock:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.frame_buffer = None

    def process_frames(self):
        while True:
            if not self.camera_active:
                time.sleep(0.1)
                continue
                
            try:
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to grab frame, reinitializing camera...")
                    self.stop_camera()
                    self.start_camera()
                    time.sleep(1)  # Wait before retrying
                    continue

                frame = cv2.flip(frame, 1)
                enhanced_frame = self.enhance_face(frame)
                
                if self.capturing_temp_face:
                    processed_frame = self.process_temp_face_capture(enhanced_frame)
                else:
                    processed_frame = self.process_authentication(enhanced_frame)
                    
                    if (self.authorized_present or self.temp_authorized) and self.gesture_recognizer:
                        processed_frame = self.process_gestures(processed_frame)
                
                yield processed_frame
            except Exception as e:
                print(f"Error processing frame: {e}")
                time.sleep(0.1)

    def process_authentication(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
        current_time = time.time()

        if self.temp_authorized and self.temp_face_captured:
            return self.process_temp_user_auth(frame, face_locations, face_encodings)
        
        found_authorized = False
        found_unauthorized = False
        current_authorized_name = None
        
        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            if self.known_encodings:
                matches = face_recognition.compare_faces(self.known_encodings, face_encoding, AUTHENTICATION_THRESHOLD)
                face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                best_match_idx = np.argmin(face_distances)

                if matches[best_match_idx]:
                    distance = face_distances[best_match_idx]
                    name = self.known_names[best_match_idx]

                    if name in self.AUTHORIZED_NAMES and distance < AUTHENTICATION_THRESHOLD:
                        found_authorized = True
                        current_authorized_name = name
                        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                        cv2.putText(frame, f"Authorized: {name}", (left+6, bottom-6), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                        self.unauthorized_detection_count = 0
                    else:
                        found_unauthorized = True
                        cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(frame, "Unauthorized", (left+6, bottom-6),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                else:
                    found_unauthorized = True
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 0, 255), 2)
                    cv2.putText(frame, "Unknown", (left+6, bottom-6),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)

        self.authorized_present = found_authorized
        self.unauthorized_detected = found_unauthorized

        if found_authorized:
            self.handle_authorized(current_authorized_name)
        elif found_unauthorized:
            self.handle_unauthorized()
        else:
            self.handle_no_face_detected()
            
        return frame

    def process_temp_user_auth(self, frame, face_locations, face_encodings):
        found_temp = False
        for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
            if self.temp_face_encodings:
                matches = face_recognition.compare_faces(self.temp_face_encodings, face_encoding, 0.6)
                if any(matches):
                    found_temp = True
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 255), 2)
                    cv2.putText(frame, "Temp Authorized", (left+6, bottom-6),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)

        if found_temp:
            self.handle_authorized(self.temp_authorized_name)
        else:
            self.handle_unauthorized()
            
        return frame

    def process_gestures(self, frame):
        try:
            processed_frame, gesture = self.gesture_recognizer.process_frame(frame)
            if gesture and gesture in self.gesture_actions:
                self.gesture_actions[gesture]()
            return processed_frame
        except Exception as e:
            print(f"Gesture processing error: {e}")
            return frame

    def process_temp_face_capture(self, frame):
        elapsed = time.time() - self.temp_face_capture_start
        if elapsed > self.TEMP_FACE_CAPTURE_DURATION:
            self.capturing_temp_face = False
            if self.temp_face_encodings:
                self.save_temp_face()
                self.speak("Face registration complete. You now have temporary access.")
            else:
                self.speak("Failed to capture your face. Please try again.")
            return frame

        rgb_frame = frame[:, :, ::-1]
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        for face_encoding in face_encodings:
            self.temp_face_encodings.append(face_encoding)

        progress = int((elapsed / self.TEMP_FACE_CAPTURE_DURATION) * 100)
        cv2.putText(frame, f"Registering: {progress}%", (20, 40), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
        
        for (top, right, bottom, left) in face_locations:
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 255), 2)

        return frame

    def save_temp_face(self):
        self.temp_face_captured = True
        try:
            with open("temp_face.dat", "wb") as f:
                pickle.dump({
                    'encodings': self.temp_face_encodings,
                    'expiry': self.temp_face_expiry
                }, f)
        except Exception as e:
            print(f"Error saving temp face: {e}")

    def load_temp_face(self):
        try:
            with open("temp_face.dat", "rb") as f:
                data = pickle.load(f)
                if data['expiry'] > datetime.now():
                    self.temp_face_encodings = data['encodings']
                    self.temp_face_expiry = data['expiry']
                    self.temp_face_captured = True
                    return True
        except Exception as e:
            print(f"Error loading temp face: {e}")
        return False

    def clear_temp_face(self):
        self.temp_face_encodings = []
        self.temp_face_captured = False
        try:
            os.remove("temp_face.dat")
        except Exception as e:
            print(f"Error clearing temp face: {e}")

    def start_temp_authorization(self, otp, expiry, duration_hours):
        self.current_otp = otp
        self.otp_expiry = expiry
        self.temp_authorized = True
        self.start_temp_face_capture()
        
        remaining = (expiry - datetime.now()).total_seconds()
        threading.Timer(remaining, self.revoke_temp_access).start()

    def start_temp_face_capture(self):
        self.capturing_temp_face = True
        self.temp_face_capture_start = time.time()
        self.temp_face_encodings = []
        self.speak("Please look at the camera for face registration")

    def revoke_temp_access(self):
        if self.temp_authorized:
            self.temp_authorized = False
            self.clear_temp_face()
            if not self.authorized_present and self.engine_started:
                self.emergency_stop()
            self.speak("Temporary access has expired")

    def handle_authorized(self, name=None):
        current_time = time.time()
        
        if not self.authorized_present:
            self.authorized_present = True
            self.unauthorized_detection_count = 0
            self.enable_controls()
            
        if self.authorization_start_time == 0:
            self.authorization_announced = False
            self.authorization_start_time = current_time
        elif current_time - self.authorization_start_time >= 3:
            if not self.engine_started:
                self.trigger_engine_start()
            if not self.authorization_announced:
                self.speak(f"User {name} authorized! You can now start the car.")
                self.authorization_announced = True

    def handle_unauthorized(self):
        current_time = time.time()
        self.authorized_present = False
        self.unauthorized_detection_count += 1
        
        if self.unauthorized_detection_count >= self.UNAUTHORIZED_DETECTION_THRESHOLD:
            self.send_alert("Unauthorized access detected!")
            if self.engine_started:
                self.schedule_vehicle_stop()
                
            self.unauthorized_detection_count = 0
            self.last_unauthorized_alert_time = current_time

    def handle_no_face_detected(self):
        current_time = time.time()
        idle_duration = current_time - self.last_face_detection_time
        
        if idle_duration > self.IDLE_ALERT_THRESHOLD:
            self.send_alert_email(
                "SDV Inactivity Alert",
                f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
            )
            self.last_face_detection_time = current_time

    def enable_controls(self):
        if self.gesture_recognizer:
            self.gesture_recognizer.enable(True)
            self.gesture_control_active = True
            
        if self.voice_control and not self.voice_control_active:
            self.voice_control_active = True
            threading.Thread(target=self.voice_control.activate, daemon=True).start()

    def disable_controls(self):
        if self.gesture_recognizer and self.gesture_control_active:
            self.gesture_recognizer.enable(False)
            self.gesture_control_active = False
            
        if self.voice_control and self.voice_control_active:
            self.voice_control.deactivate()
            self.voice_control_active = False

    def trigger_engine_start(self):
        if not self.engine_started:
            self.engine_started = True
            self.enable_controls()
            self.speak("Systems activated. You may now proceed.")

    def emergency_stop(self):
        self.engine_started = False
        self.disable_controls()
        self.play_alarm()
        self.speak("Emergency stop activated!")
        
        self.send_alert_email(
            "SDV Emergency Stop Activated",
            f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def schedule_vehicle_stop(self):
        if self.vehicle_stop_timer is None:
            self.vehicle_stop_timer = threading.Timer(self.EMERGENCY_STOP_DELAY, self.stop_vehicle)
            self.vehicle_stop_timer.start()
        self.speak("Warning: Vehicle will stop in 3 minutes")

    def stop_vehicle(self):
        self.engine_started = False
        self.disable_controls()
        self.play_alarm()
        self.speak("Vehicle stopped due to unauthorized access!")
        
        self.send_alert_email(
            "SDV Vehicle Stopped",
            f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def increase_volume(self):
        if self.engine_started:
            self.speak("Volume increased")

    def decrease_volume(self):
        if self.engine_started:
            self.speak("Volume decreased")

    def zoom_in(self):
        if self.engine_started:
            self.speak("Zooming in")

    def zoom_out(self):
        if self.engine_started:
            self.speak("Zooming out")

    def speak(self, text):
        if self.engine:
            self.engine.say(text)
            self.engine.runAndWait()

    def play_alarm(self):
        try:
            winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC)
            self.unauthorized_alarm_active = True
            threading.Timer(5, self.stop_alarm).start()
        except Exception as e:
            print(f"Error playing alarm: {e}")

    def stop_alarm(self):
        if self.unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            self.unauthorized_alarm_active = False

    def send_alert(self, message):
        print(f"ALERT: {message}")
        if EMAIL_ENABLED:
            self.send_alert_email("SDV Security Alert", message)

    def send_alert_email(self, subject, body):
        current_time = time.time()
        
        if current_time - self.last_unauthorized_alert_time <= ALERT_COOLDOWN:
            return
            
        if not self.logged_in_user_email:
            print("No logged in user email found for alerts")
            return

        try:
            msg = MIMEText(body)
            msg['Subject'] = subject
            msg['From'] = SENDER_EMAIL
            msg['To'] = self.logged_in_user_email

            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                
            print(f"Alert email sent to {msg['To']}")
            self.last_unauthorized_alert_time = current_time
        except Exception as e:
            print(f"Error sending email: {e}")

    def enhance_face(self, frame):
        img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
        img_yuv[:,:,0] = cv2.equalizeHist(img_yuv[:,:,0])
        return cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)

    def cleanup(self):
        with self.camera_lock:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.camera_active = False
            self.last_frame = None
            
        self.disable_controls()
        cv2.destroyAllWindows()
        
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer:
            self.vehicle_stop_timer.cancel()

def frame_generator():
    # Use JPEG compression with optimized quality
    jpeg_params = [int(cv2.IMWRITE_JPEG_QUALITY), 80]  # 80% quality
    
    while True:
        try:
            # Get the most recent frame
            frame = auth_system.get_latest_frame()
            
            # Process frame (in generator thread)
            processed_frame = auth_system.process_authentication(frame)
            
            # Encode as JPEG with optimized settings
            ret, buffer = cv2.imencode('.jpg', processed_frame, jpeg_params)
            if not ret:
                continue
                
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
            # Adaptive sleep based on frame processing time
            time.sleep(0.03)  # Target ~30fps
            
        except Exception as e:
            print(f"Stream error: {e}")
            time.sleep(1)            

# Initialize authentication system
auth_system = SDVFaceAuthSystem(simulation_mode=True)

# ==== WebRTC Routes ====
@app.route('/webrtc')
def webrtc():
    return render_template('webrtc.html')

@app.route('/offer', methods=['POST'])
def offer():
    params = request.json
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        result = loop.run_until_complete(create_offer(params))
        return jsonify(result)
    finally:
        loop.close()

async def create_offer(params):
    offer = RTCSessionDescription(sdp=params["sdp"], type=params["type"])

    pc = RTCPeerConnection()
    pc_id = "PeerConnection(%s)" % uuid.uuid4()
    pcs.add(pc)

    def log_info(msg, *args):
        print(pc_id + " " + msg, *args)

    log_info("Created for %s", request.remote)

    # Prepare local media
    video_track = auth_system.webrtc_track

    @pc.on("connectionstatechange")
    async def on_connectionstatechange():
        log_info("Connection state is %s", pc.connectionState)
        if pc.connectionState == "failed":
            await pc.close()
            pcs.discard(pc)

    @pc.on("track")
    def on_track(track):
        log_info("Track %s received", track.kind)

        if track.kind == "video":
            pc.addTrack(video_track)

        @track.on("ended")
        async def on_ended():
            log_info("Track %s ended", track.kind)

    # Handle offer
    await pc.setRemoteDescription(offer)
    log_info("Offer from %s", request.remote)

    # Send answer
    answer = await pc.createAnswer()
    await pc.setLocalDescription(answer)

    return {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}

# ==== Flask Routes ====
@app.route('/')
def index():
    if 'logged_in' in session and session['logged_in']:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        identifier = form.identifier.data
        password = form.password.data
        remember_me = form.remember_me.data

        if not identifier or not password:
            flash('Please fill in all fields', 'error')
            return render_template('login.html', form=form)

        connection = connect_to_mysql()
        if not connection:
            flash('Database connection failed', 'error')
            return render_template('login.html', form=form)

        try:
            cursor = connection.cursor(dictionary=True)

            if '@' in identifier:
                cursor.execute(f"""
                    SELECT * FROM {DATABASE_TABLE_USERS}
                    WHERE {COLUMN_USERS_EMAIL} = %s
                """, (identifier,))
            else:
                cursor.execute(f"""
                    SELECT * FROM {DATABASE_TABLE_USERS}
                    WHERE {COLUMN_USERS_VEHICLE_REG} = %s
                """, (identifier.upper(),))

            user = cursor.fetchone()

            if not user:
                flash('Invalid credentials', 'error')
                return render_template('login.html', form=form)

            if not bcrypt.checkpw(password.encode('utf-8'), user[COLUMN_USERS_PASSWORD].encode('utf-8')):
                flash('Invalid credentials', 'error')
                return render_template('login.html', form=form)

            session['logged_in'] = True
            session['user_id'] = user[COLUMN_USERS_ID]
            session['user_email'] = user[COLUMN_USERS_EMAIL]
            session['user_name'] = user[COLUMN_USERS_NAME]

            auth_system.logged_in = True
            auth_system.logged_in_user_id = user[COLUMN_USERS_ID]
            auth_system.logged_in_user_email = user[COLUMN_USERS_EMAIL]
            auth_system.logged_in_user_name = user[COLUMN_USERS_NAME]

            if remember_me:
                token = create_remember_me_token(user[COLUMN_USERS_ID])
                if token:
                    save_session(user[COLUMN_USERS_ID], token)

            (auth_system.known_encodings,
             auth_system.known_names,
             auth_system.known_emails,
             auth_system.known_vehicle_regs,
             auth_system.known_phones) = load_authorized_encodings_from_mysql(user[COLUMN_USERS_ID])

            auth_system.AUTHORIZED_NAMES = set(auth_system.known_names)
            auth_system.start_camera()

            return redirect(url_for('dashboard'))

        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'error')
            return render_template('login.html', form=form)
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()

    return render_template('login.html', form=form)

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.strip()

        connection = connect_to_mysql()
        if not connection:
            flash('Database connection failed', 'danger')
            return render_template('forgot_password.html', form=form)

        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(f"SELECT * FROM {DATABASE_TABLE_USERS} WHERE {COLUMN_USERS_EMAIL} = %s", (email,))
            user = cursor.fetchone()

            flash('If this email is registered, you will receive a reset code.', 'info')

            if user:
                reset_otp = ''.join(random.choices(string.digits, k=PASSWORD_RESET_OTP_LENGTH))
                expiry = datetime.now() + timedelta(minutes=PASSWORD_RESET_OTP_VALID_MINUTES)

                cursor.execute(f"""
                    INSERT INTO {DATABASE_TABLE_PASSWORD_RESETS} (user_id, otp_code, expiry_time, used)
                    VALUES (%s, %s, %s, FALSE)
                """, (user[COLUMN_USERS_ID], reset_otp, expiry))
                connection.commit()

                reset_link = url_for('reset_password', token=reset_otp, _external=True)
                email_body = f"""
                You requested a password reset. Use the following code: {reset_otp}

                Or click this link: {reset_link}

                This code will expire in {PASSWORD_RESET_OTP_VALID_MINUTES} minutes.
                """
                msg = MIMEText(email_body)
                msg['Subject'] = 'Password Reset Request'
                msg['From'] = SENDER_EMAIL
                msg['To'] = email

                with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                    server.login(SENDER_EMAIL, SENDER_PASSWORD)
                    server.sendmail(SENDER_EMAIL, [email], msg.as_string())

            return redirect(url_for('reset_password', token=reset_otp))

        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        except Exception as e:
            flash(f'Error sending email: {e}', 'danger')
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()

    return render_template('forgot_password.html', form=form)


@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    form = ResetPasswordForm()
    if form.validate_on_submit():
        otp = form.otp.data
        new_password = form.new_password.data
        confirm_password = form.confirm_password.data

        if new_password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('reset_password.html', form=form, token=token)

        connection = connect_to_mysql()
        if not connection:
            flash('Database connection failed', 'danger')
            return redirect(url_for('forgot_password'))

        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(f"""
                SELECT * FROM {DATABASE_TABLE_PASSWORD_RESETS}
                WHERE otp_code = %s AND expiry_time > NOW() AND used = FALSE
            """, (otp,))
            reset_data = cursor.fetchone()

            if not reset_data:
                flash('Invalid or expired reset code.', 'danger')
                return render_template('reset_password.html', form=form, token=token)

            hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())

            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_USERS}
                SET {COLUMN_USERS_PASSWORD} = %s
                WHERE id = %s
            """, (hashed_password, reset_data['user_id']))

            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_PASSWORD_RESETS}
                SET used = TRUE
                WHERE otp_code = %s
            """, (otp,))

            connection.commit()
            flash('Password has been reset successfully. Please log in.', 'success')
            return redirect(url_for('forgot_password'))

        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "danger")
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()

    return render_template('reset_password.html', form=form, token=token)


@app.route('/logout')
def logout():
    """Handle user logout"""
    auth_system.stop_camera()
    session.clear()
    auth_system.logged_in = False
    auth_system.logged_in_user_id = None
    auth_system.logged_in_user_email = None
    auth_system.logged_in_user_name = None
    auth_system.known_encodings = []
    auth_system.known_names = []
    auth_system.AUTHORIZED_NAMES = set()
    delete_session()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    """Main dashboard page"""
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/video_feed')
def video_feed():
    """Optimized video streaming route"""
    # Set immediate flush for better streaming
    response = Response(
        frame_generator(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/camera_status')
def camera_status():
    return jsonify({
        'active': auth_system.camera_active,
        'error': not auth_system.cap.isOpened() if auth_system.cap else True
    })
    
@app.route('/camera_debug')
def camera_debug():
    status = {
        'initialized': auth_system.cap is not None,
        'opened': auth_system.cap.isOpened() if auth_system.cap else False,
        'active': auth_system.camera_active,
        'frame_width': auth_system.cap.get(cv2.CAP_PROP_FRAME_WIDTH) if auth_system.cap else 0,
        'frame_height': auth_system.cap.get(cv2.CAP_PROP_FRAME_HEIGHT) if auth_system.cap else 0,
        'fps': auth_system.cap.get(cv2.CAP_PROP_FPS) if auth_system.cap else 0
    }
    return jsonify(status)

@app.route('/restart_camera', methods=['POST'])
def restart_camera():
    try:
        auth_system.stop_camera()
        time.sleep(1)  # Give time for cleanup
        success = auth_system.start_camera()
        return jsonify({
            'success': success,
            'message': 'Camera restarted' if success else 'Failed to restart camera'
        })
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})
    
@app.route('/h264_feed')
def h264_feed():
    """H.264 encoded video feed"""
    def generate():
        while True:
            container = auth_system.get_h264_frame()
            if container:
                yield container.read()
            time.sleep(0.033)
    
    return Response(generate(), mimetype='video/mp4')

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    emit('camera_status', {'status': auth_system.camera_active})

@socketio.on('request_frame')
def handle_frame_request():
    while True:
        frame = auth_system.get_latest_frame()
        if frame is not None:
            ret, buffer = cv2.imencode('.jpg', frame, 
                                     [int(cv2.IMWRITE_JPEG_QUALITY), 70])
            if ret:
                emit('video_frame', {
                    'image': buffer.tobytes(),
                    'timestamp': time.time()
                })
        time.sleep(0.033)

@app.route('/verify_otp', methods=['POST'])
def verify_otp():
    """Verify OTP for temporary access"""
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    otp = request.form.get('otp')
    if not otp:
        return jsonify({'success': False, 'message': 'No OTP provided'})
    
    connection = connect_to_mysql()
    if not connection:
        return jsonify({'success': False, 'message': 'Database connection failed'})
        
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT * FROM {DATABASE_TABLE_OTPS} 
            WHERE otp_code = %s 
            AND user_id = %s
            AND is_used = FALSE 
            AND expiry_time > NOW()
        """, (otp, session['user_id']))
        
        otp_data = cursor.fetchone()
        
        if not otp_data:
            return jsonify({'success': False, 'message': 'Invalid or expired OTP'})
            
        # Mark OTP as used
        cursor.execute(f"""
            UPDATE {DATABASE_TABLE_OTPS} SET is_used = TRUE 
            WHERE otp_code = %s
        """, (otp,))
        connection.commit()
        
        expiry_time = otp_data['expiry_time']
        duration_hours = otp_data['duration_hours']
        auth_system.start_temp_authorization(otp, expiry_time, duration_hours)
        
        return jsonify({
            'success': True, 
            'message': f'Temporary access granted for {duration_hours} hours'
        })
        
    except mysql.connector.Error as err:
        return jsonify({'success': False, 'message': f'Database error: {err}'})
    finally:
        if 'cursor' in locals():
            cursor.close()
        connection.close()

@app.route('/control/<action>', methods=['POST'])
def control_action(action):
    """Handle control actions"""
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    if not auth_system.engine_started:
        return jsonify({'success': False, 'message': 'Engine not started'})
    
    actions = {
        'volume_up': auth_system.increase_volume,
        'volume_down': auth_system.decrease_volume,
        'zoom_in': auth_system.zoom_in,
        'zoom_out': auth_system.zoom_out
    }
    
    if action in actions:
        actions[action]()
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Invalid action'})

@app.route('/emergency_stop', methods=['POST'])
def emergency_stop():
    """Emergency stop route"""
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    auth_system.emergency_stop()
    return jsonify({'success': True})

@app.route('/status')
def status():
    """System status endpoint"""
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    return jsonify({
        'engine_started': auth_system.engine_started,
        'temp_authorized': auth_system.temp_authorized,
        'temp_remaining': (auth_system.otp_expiry - datetime.now()).total_seconds() if auth_system.otp_expiry else 0,
        'authorized_present': auth_system.authorized_present,
        'unauthorized_detected': auth_system.unauthorized_detected
    })

def run_camera():
    """Camera processing thread"""
    for _ in auth_system.process_frames():
        time.sleep(0.03)

if __name__ == '__main__':
    # Start camera thread
    threading.Thread(target=run_camera, daemon=True).start()
    # socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
    app.run(host='0.0.0.0', port=5000, threaded=True)