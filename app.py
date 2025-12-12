from flask import Flask, render_template, Response, session, redirect, url_for, request, jsonify, flash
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
REMEMBER_ME_DURATION_DAYS = 30  # 1 month duration
SESSION_FILE = "user_session.dat"

# ==== Email Alert Configuration ====
EMAIL_ENABLED = True
SENDER_EMAIL = "medcare903@gmail.com"
SENDER_PASSWORD = "qbauposkdhzojmcu"

# ==== Database Settings ====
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

# Initialize Flask app
app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# ==== Helper Functions ====
def validate_password(password, confirm_password):
    """Validate password meets requirements"""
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
    """Establish MySQL connection"""
    return mysql.connector.connect(
        host="172.22.204.189",
        user="kot",
        password="abassakanni",
        database="face_auth"
    )

def save_session(user_id, token):
    """Save remember me session to file"""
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
    """Load remember me session from file"""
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
    """Delete remember me session"""
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
    except Exception as e:
        print(f"Error deleting session: {e}")

def validate_remember_me_token(user_id, token):
    """Validate remember me token against database"""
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
    """Create and store a new remember me token"""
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
    """Enhance face image for better detection"""
    img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    img_yuv[:, :, 0] = clahe.apply(img_yuv[:, :, 0])
    enhanced_frame = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)
    return enhanced_frame

def load_authorized_encodings_from_mysql(user_id=None):
    """Load face encodings from MySQL database"""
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
    """Handles vehicle control operations"""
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
    """Main face authentication system"""
    def __init__(self, simulation_mode=True):
        # Authentication state
        self.logged_in = False
        self.logged_in_user_id = None
        self.logged_in_user_email = None
        self.logged_in_user_name = None
        self.remember_me = False
        
        # Face recognition data
        self.known_encodings = []
        self.known_names = []
        self.known_emails = []
        self.known_vehicle_regs = []
        self.known_phones = []
        self.AUTHORIZED_NAMES = set()
        
        # Temporary authorization
        self.temp_face_encodings = []
        self.temp_face_expiry = None
        self.capturing_temp_face = False
        self.temp_face_capture_start = 0
        self.temp_face_captured = False
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        self.current_otp = None
        self.otp_expiry = None
        self.TEMP_FACE_CAPTURE_DURATION = 30  # seconds
        
        # System state
        self.engine_started = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = 3
        self.authorized_present = False
        self.unauthorized_detected = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60  # 48 hours
        self.last_unauthorized_alert_time = 0
        
        # Control systems
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180  # 3 minutes
        self.initialize_controls()
        
        # Camera - Initialize as None, will be started after login
        self.cap = None
        self.camera_active = False

    def initialize_controls(self):
        """Initialize gesture and voice control systems"""
        # Gesture control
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
        
        # Voice control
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

    def start_camera(self):
        """Initialize and start the camera"""
        if self.cap is None:
            self.cap = cv2.VideoCapture(0)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            if not self.cap.isOpened():
                raise RuntimeError("Could not open camera")
        self.camera_active = True

    def stop_camera(self):
        """Stop the camera"""
        if self.cap:
            self.cap.release()
            self.cap = None
        self.camera_active = False

    def process_frames(self):
        """Main frame processing loop"""
        while True:
            if not self.camera_active:
                time.sleep(0.1)
                continue
                
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.03)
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

    def process_authentication(self, frame):
        """Handle face authentication"""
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
        """Authenticate temporary users"""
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
        """Process gesture recognition"""
        try:
            processed_frame, gesture = self.gesture_recognizer.process_frame(frame)
            if gesture and gesture in self.gesture_actions:
                self.gesture_actions[gesture]()
            return processed_frame
        except Exception as e:
            print(f"Gesture processing error: {e}")
            return frame

    def process_temp_face_capture(self, frame):
        """Capture temporary user's face"""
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
        """Save temporary face data"""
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
        """Load temporary face data if valid"""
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
        """Clear temporary face data"""
        self.temp_face_encodings = []
        self.temp_face_captured = False
        try:
            os.remove("temp_face.dat")
        except Exception as e:
            print(f"Error clearing temp face: {e}")

    def start_temp_authorization(self, otp, expiry, duration_hours):
        """Begin temporary authorization process"""
        self.current_otp = otp
        self.otp_expiry = expiry
        self.temp_authorized = True
        self.start_temp_face_capture()
        
        remaining = (expiry - datetime.now()).total_seconds()
        threading.Timer(remaining, self.revoke_temp_access).start()

    def start_temp_face_capture(self):
        """Begin capturing temporary user's face"""
        self.capturing_temp_face = True
        self.temp_face_capture_start = time.time()
        self.temp_face_encodings = []
        self.speak("Please look at the camera for face registration")

    def revoke_temp_access(self):
        """End temporary authorization"""
        if self.temp_authorized:
            self.temp_authorized = False
            self.clear_temp_face()
            if not self.authorized_present and self.engine_started:
                self.emergency_stop()
            self.speak("Temporary access has expired")

    def handle_authorized(self, name=None):
        """Handle authorized user state"""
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
        """Handle unauthorized detection"""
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
        """Handle when no faces are detected"""
        current_time = time.time()
        idle_duration = current_time - self.last_face_detection_time
        
        if idle_duration > self.IDLE_ALERT_THRESHOLD:
            self.send_alert_email(
                "SDV Inactivity Alert",
                f"Your vehicle has been inactive (no driver detected) for more than 48 hours."
            )
            self.last_face_detection_time = current_time

    def enable_controls(self):
        """Enable gesture and voice controls"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable(True)
            self.gesture_control_active = True
            
        if self.voice_control and not self.voice_control_active:
            self.voice_control_active = True
            threading.Thread(target=self.voice_control.activate, daemon=True).start()

    def disable_controls(self):
        """Disable gesture and voice controls"""
        if self.gesture_recognizer and self.gesture_control_active:
            self.gesture_recognizer.enable(False)
            self.gesture_control_active = False
            
        if self.voice_control and self.voice_control_active:
            self.voice_control.deactivate()
            self.voice_control_active = False

    def trigger_engine_start(self):
        """Start vehicle systems"""
        if not self.engine_started:
            self.engine_started = True
            self.enable_controls()
            self.speak("Systems activated. You may now proceed.")

    def emergency_stop(self):
        """Immediately stop all systems"""
        self.engine_started = False
        self.disable_controls()
        self.play_alarm()
        self.speak("Emergency stop activated!")
        
        self.send_alert_email(
            "SDV Emergency Stop Activated",
            f"Vehicle was emergency stopped at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def schedule_vehicle_stop(self):
        """Schedule vehicle shutdown"""
        if self.vehicle_stop_timer is None:
            self.vehicle_stop_timer = threading.Timer(self.EMERGENCY_STOP_DELAY, self.stop_vehicle)
            self.vehicle_stop_timer.start()
        self.speak("Warning: Vehicle will stop in 3 minutes")

    def stop_vehicle(self):
        """Stop the vehicle after detection threshold"""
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
        """Stop unauthorized access alarm"""
        if self.unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            self.unauthorized_alarm_active = False

    def send_alert(self, message):
        print(f"ALERT: {message}")
        if EMAIL_ENABLED:
            self.send_alert_email("SDV Security Alert", message)

    def send_alert_email(self, subject, body):
        """Send alert email to the logged in user"""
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
        """Improve face detection quality"""
        img_yuv = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV)
        img_yuv[:,:,0] = cv2.equalizeHist(img_yuv[:,:,0])
        return cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)

    def cleanup(self):
        """Clean up resources"""
        if self.cap:
            self.cap.release()
        self.disable_controls()
        cv2.destroyAllWindows()
        
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer:
            self.vehicle_stop_timer.cancel()

# Initialize authentication system
auth_system = SDVFaceAuthSystem(simulation_mode=True)

# ==== Flask Routes ====
def frame_generator():
    """Generate video frames for streaming"""
    for frame in auth_system.process_frames():
        ret, buffer = cv2.imencode('.jpg', frame)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

@app.route('/')
def index():
    """Main entry point"""
    if 'logged_in' in session and session['logged_in']:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login"""
    if request.method == 'POST':
        identifier = request.form.get('identifier')
        password = request.form.get('password')
        remember_me = request.form.get('remember_me') == 'on'
        
        # Validate inputs
        if not identifier or not password:
            flash("Please fill in all fields", "error")
            return render_template('login.html')
            
        connection = connect_to_mysql()
        if not connection:
            flash("Database connection failed", "error")
            return render_template('login.html')
            
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Check if identifier is email or vehicle registration
            query = f"""
                SELECT * FROM {DATABASE_TABLE_USERS} 
                WHERE {COLUMN_USERS_EMAIL} = %s OR {COLUMN_USERS_VEHICLE_REG} = %s
            """
            cursor.execute(query, (identifier, identifier.upper()))
            user = cursor.fetchone()
            
            if not user:
                flash("Invalid credentials", "error")
                return render_template('login.html')
                
            if not bcrypt.checkpw(password.encode('utf-8'), user[COLUMN_USERS_PASSWORD].encode('utf-8')):
                flash("Invalid credentials", "error")
                return render_template('login.html')
                
            # Successful login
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
            
            # Load user's face encodings and start camera
            (auth_system.known_encodings, 
             auth_system.known_names, 
             auth_system.known_emails, 
             auth_system.known_vehicle_regs, 
             auth_system.known_phones) = load_authorized_encodings_from_mysql(user[COLUMN_USERS_ID])
             
            auth_system.AUTHORIZED_NAMES = set(auth_system.known_names)
            auth_system.start_camera()
            
            return redirect(url_for('dashboard'))
            
        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "error")
            return render_template('login.html')
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()
            
    return render_template('login.html')

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    """Handle password reset requests"""
    if request.method == 'POST':
        email = request.form.get('email')
        
        if not email:
            flash("Please enter your email", "error")
            return render_template('forgot_password.html')
            
        connection = connect_to_mysql()
        if not connection:
            flash("Database connection failed", "error")
            return render_template('forgot_password.html')
            
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(f"""
                SELECT * FROM {DATABASE_TABLE_USERS} 
                WHERE {COLUMN_USERS_EMAIL} = %s
            """, (email,))
            user = cursor.fetchone()
            
            if not user:
                flash("If this email is registered, you'll receive a password reset link", "info")
                return render_template('forgot_password.html')
                
            # Generate password reset OTP
            reset_otp = ''.join(random.choices(string.digits, k=PASSWORD_RESET_OTP_LENGTH))
            expiry = datetime.now() + timedelta(minutes=PASSWORD_RESET_OTP_VALID_MINUTES)
            
            # Store in database
            cursor.execute(f"""
                INSERT INTO {DATABASE_TABLE_PASSWORD_RESETS} 
                (user_id, otp_code, expiry_time) 
                VALUES (%s, %s, %s)
            """, (user[COLUMN_USERS_ID], reset_otp, expiry))
            connection.commit()
            
            # Send email with reset link
            reset_link = url_for('reset_password', token=reset_otp, _external=True)
            email_body = f"""
                You requested a password reset. Please click the following link to reset your password:
                {reset_link}
                
                This link will expire in {PASSWORD_RESET_OTP_VALID_MINUTES} minutes.
            """
            
            msg = MIMEText(email_body)
            msg['Subject'] = 'Password Reset Request'
            msg['From'] = SENDER_EMAIL
            msg['To'] = email
            
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(SENDER_EMAIL, SENDER_PASSWORD)
                server.sendmail(SENDER_EMAIL, [email], msg.as_string())
                
            flash("If this email is registered, you'll receive a password reset link", "info")
            return redirect(url_for('login'))
            
        except mysql.connector.Error as err:
            flash(f"Database error: {err}", "error")
            return render_template('forgot_password.html')
        except Exception as e:
            flash(f"Error sending email: {e}", "error")
            return render_template('forgot_password.html')
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()
            
    return render_template('forgot_password.html')

@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Handle password reset"""
    connection = connect_to_mysql()
    if not connection:
        flash("Database connection failed", "error")
        return redirect(url_for('forgot_password'))
        
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(f"""
            SELECT * FROM {DATABASE_TABLE_PASSWORD_RESETS} 
            WHERE otp_code = %s 
            AND expiry_time > NOW()
            AND is_used = FALSE
        """, (token,))
        reset_data = cursor.fetchone()
        
        if not reset_data:
            flash("Invalid or expired reset link", "error")
            return redirect(url_for('forgot_password'))
            
        if request.method == 'POST':
            password = request.form.get('password')
            confirm_password = request.form.get('confirm_password')
            
            valid, message = validate_password(password, confirm_password)
            if not valid:
                flash(message, "error")
                return render_template('reset_password.html', token=token)
                
            # Update password
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_USERS} 
                SET {COLUMN_USERS_PASSWORD} = %s 
                WHERE {COLUMN_USERS_ID} = %s
            """, (hashed_password, reset_data['user_id']))
            
            # Mark token as used
            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_PASSWORD_RESETS} 
                SET is_used = TRUE 
                WHERE otp_code = %s
            """, (token,))
            
            connection.commit()
            flash("Password updated successfully", "success")
            return redirect(url_for('login'))
            
        return render_template('reset_password.html', token=token)
        
    except mysql.connector.Error as err:
        flash(f"Database error: {err}", "error")
        return redirect(url_for('forgot_password'))
    finally:
        if 'cursor' in locals():
            cursor.close()
        connection.close()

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
    """Video streaming route"""
    return Response(frame_generator(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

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
    app.run(host='0.0.0.0', port=5000, threaded=True)