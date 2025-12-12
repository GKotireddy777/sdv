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
from c import VehicleVoiceControl
import random
import string
from datetime import datetime, timedelta
# import firebase_admin
# from firebase_admin import credentials, db as firebase_db
import bcrypt
import pickle
import json
from tts_system import get_tts, stop_tts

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
TEMP_FACE_CAPTURE_DURATION = 10  # Seconds to capture temporary user's face
UNAUTHORIZED_ALARM_THRESHOLD = 5  # Sound alarm after 3 detections
UNAUTHORIZED_EMAIL_THRESHOLD = 7  # Send email after 5 detections
MAX_ALARM_DURATION = 5  # Maximum alarm duration in seconds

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

last_alert_time = 0
engine_started = False
unauthorized_alarm_active = False
alarm_start_time = 0

# ==== Password Validation ====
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

# ==== MySQL Connection ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="172.22.193.98",
            user="kot",
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")                                                                                                                
        return None

# def connect_to_mysql():
#     try:
#         return mysql.connector.connect(
#             host="localhost",
#             user="root",
#             password="koti",
#             database="face_auth"
#         )
#     except mysql.connector.Error as err:
#         messagebox.showerror("Database Error", f"Failed to connect to MySQL: {err}")                                                                                                                
#         return None

# ==== Session Management ====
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
                    # Session expired, delete file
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
        # Delete any existing tokens for this user
        cursor.execute(f"""
            DELETE FROM {DATABASE_TABLE_REMEMBER_ME} 
            WHERE user_id = %s
        """, (user_id,))
        
        # Insert new token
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
            messagebox.showerror("Database Error", f"Failed to load encodings: {err}")
        finally:
            cursor.close()
            connection.close()
    return known_encodings, known_names_auth, known_emails, known_vehicle_regs, known_phones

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

class SDVFaceAuthGUI(tk.Tk):
    def __init__(self, simulation_mode=True):
        super().__init__()
        self.title("SDV Authentication System")
        self.geometry("1000x800")
        self.resizable(True, True)
        self.minsize(800, 600)
        
        # Initialize variables
        self.logged_in = False
        self.logged_in_user_id = None
        self.logged_in_user_email = None
        self.logged_in_user_name = None
        self.remember_me = False
        
        # Initialize face recognition data - using properties now
        self._known_encodings = []
        self._known_names = []
        self._known_emails = []
        self._known_vehicle_regs = []
        self._known_phones = []
        self._authorized_names = set()
        
        # Initialize authentication state
        self.authorized_present = False
        self.unauthorized_detected = False
        self.last_unauthorized_check = time.time()
        self.last_no_authorized_check = time.time()
        self.engine_started = False
        self.authorization_start_time = 0
        self.unauthorized_alarm_active = False
        self.authorization_announced = False
        self.unauthorized_detection_count = 0
        self.UNAUTHORIZED_DETECTION_THRESHOLD = UNAUTHORIZED_EMAIL_THRESHOLD  # For email
        self.last_face_detection_time = time.time()
        self.IDLE_ALERT_THRESHOLD = 48 * 60 * 60
        self.last_unauthorized_alert_time = 0
        self.ALERT_COOLDOWN = 300
        
        # Initialize temporary authorization
        self.current_otp = None
        self.otp_expiry = None
        self.temp_authorized = False
        self.temp_authorized_name = "Temporary Driver"
        self.temp_face_encoding = None
        self.capturing_temp_face = False
        self.temp_face_capture_start = 0
        self.temp_face_capture_complete = False
        self.temp_face_encodings = []  # Store temporary face encodings during capture
        
        # Initialize vehicle control
        self.simulation_mode = simulation_mode
        self.vehicle_connected = False
        self.vehicle_stop_timer = None
        self.EMERGENCY_STOP_DELAY = 180
        
        # Initialize voice and gesture control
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
        
        self.engine = pyttsx3.init()
        self.voices = self.engine.getProperty('voices')
        self.voice_control = None
        self.voice_control_active = False
        self.tts = get_tts()  # Initialize TTS system
        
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

        # Create main container
        self.main_frame = ttk.Frame(self)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Check for existing session
        self.check_remember_me_session()
        
        # Connect to vehicle systems
        try:
            if self.simulation_mode:
                print("[SIM] Vehicle control system initialized")
            else:
                pass
            self.vehicle_connected = True
        except Exception as e:
            print(f"Vehicle control init failed: {str(e)}")
            self.vehicle_connected = False

        self.debug_mode = False  # Add debug mode flag
        
    @property
    def known_encodings(self):
        if not self._known_encodings and self.logged_in_user_id:
            self.load_face_data()
        return self._known_encodings

    @property
    def known_names(self):
        if not self._known_names and self.logged_in_user_id:
            self.load_face_data()
        return self._known_names

    @property
    def known_emails(self):
        if not self._known_emails and self.logged_in_user_id:
            self.load_face_data()
        return self._known_emails

    @property
    def known_vehicle_regs(self):
        if not self._known_vehicle_regs and self.logged_in_user_id:
            self.load_face_data()
        return self._known_vehicle_regs

    @property
    def known_phones(self):
        if not self._known_phones and self.logged_in_user_id:
            self.load_face_data()
        return self._known_phones

    @property
    def AUTHORIZED_NAMES(self):
        if not self._authorized_names and self.logged_in_user_id:
            self.load_face_data()
        return self._authorized_names

    def load_face_data(self):
        """Load face recognition data from database"""
        if self.logged_in_user_id:
            (self._known_encodings, 
             self._known_names, 
             self._known_emails, 
             self._known_vehicle_regs, 
             self._known_phones) = load_authorized_encodings_from_mysql(self.logged_in_user_id)
            self._authorized_names = set(self._known_names)

    def check_remember_me_session(self):
        """Check for and validate remember me session"""
        session = load_session()
        if session:
            if validate_remember_me_token(session['user_id'], session['token']):
                # Session is valid, log in automatically
                self.auto_login(session['user_id'])
            else:
                # Invalid session, delete it
                delete_session()
        
        # Show login screen if no valid session
        if not self.logged_in:
            self.show_login_screen()

    def auto_login(self, user_id):
        """Log in user automatically using remember me token"""
        connection = connect_to_mysql()
        if not connection:
            self.show_login_screen()
            return
            
        try:
            cursor = connection.cursor(dictionary=True)
            cursor.execute(f"""
                SELECT * FROM {DATABASE_TABLE_USERS} 
                WHERE {COLUMN_USERS_ID} = %s
            """, (user_id,))
            user = cursor.fetchone()
            
            if user:
                # Authentication successful
                self.logged_in = True
                self.logged_in_user_id = user[COLUMN_USERS_ID]
                self.logged_in_user_email = user[COLUMN_USERS_EMAIL]
                self.logged_in_user_name = user[COLUMN_USERS_NAME]
                
                # Load user's face encodings through property access
                _ = self.known_encodings  # This will trigger load_face_data()
                
                # Switch to authentication screen
                self.show_auth_screen()
            else:
                self.show_login_screen()
                
        except mysql.connector.Error as err:
            self.show_login_screen()
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()

    def show_login_screen(self):
        """Display the login form"""
        # Clear existing widgets
        for widget in self.main_frame.winfo_children():
            widget.destroy()
            
        # Login form
        login_frame = ttk.Frame(self.main_frame, padding=20)
        login_frame.pack(expand=True)
        
        ttk.Label(login_frame, text="Login", font=('Arial', 16)).pack(pady=10)
        
        # Email/Vehicle Reg
        ttk.Label(login_frame, text="Email or Vehicle Reg:").pack()
        self.user_identifier_entry = ttk.Entry(login_frame, width=30)
        self.user_identifier_entry.pack(pady=5)
        
        # Password
        ttk.Label(login_frame, text="Password:").pack()
        self.password_entry = ttk.Entry(login_frame, width=30, show="*")
        self.password_entry.pack(pady=5)
        
        # Remember Me checkbox
        self.remember_me_var = tk.BooleanVar()
        self.remember_me_check = ttk.Checkbutton(
            login_frame, 
            text="Remember me for 30 days",
            variable=self.remember_me_var
        )
        self.remember_me_check.pack(pady=5)
        
        # Buttons
        button_frame = ttk.Frame(login_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(
            button_frame,
            text="Login",
            command=self.authenticate_user
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Forgot Password?",
            command=self.show_forgot_password
        ).pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.login_status_label = ttk.Label(login_frame, text="", foreground="red")
        self.login_status_label.pack()
        
    def show_forgot_password(self):
        """Display the forgot password form"""
        # Clear existing widgets
        for widget in self.main_frame.winfo_children():
            widget.destroy()
            
        # Forgot password form
        forgot_frame = ttk.Frame(self.main_frame, padding=20)
        forgot_frame.pack(expand=True)
        
        ttk.Label(forgot_frame, text="Password Recovery", font=('Arial', 16)).pack(pady=10)
        
        # Email/Vehicle Reg
        ttk.Label(forgot_frame, text="Email or Vehicle Reg:").pack()
        self.recovery_identifier_entry = ttk.Entry(forgot_frame, width=30)
        self.recovery_identifier_entry.pack(pady=5)
        
        # Buttons
        button_frame = ttk.Frame(forgot_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(
            button_frame,
            text="Send Reset Code",
            command=self.send_reset_otp
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Back to Login",
            command=self.show_login_screen
        ).pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.recovery_status_label = ttk.Label(forgot_frame, text="", foreground="red")
        self.recovery_status_label.pack()
        
    def show_reset_password_form(self, user_id):
        """Display the password reset form"""
        # Clear existing widgets
        for widget in self.main_frame.winfo_children():
            widget.destroy()
            
        self.reset_user_id = user_id
        
        # Reset password form
        reset_frame = ttk.Frame(self.main_frame, padding=20)
        reset_frame.pack(expand=True)
        
        ttk.Label(reset_frame, text="Reset Password", font=('Arial', 16)).pack(pady=10)
        
        # OTP
        ttk.Label(reset_frame, text="Reset Code:").pack()
        self.reset_otp_entry = ttk.Entry(reset_frame, width=30)
        self.reset_otp_entry.pack(pady=5)
        
        # New Password
        ttk.Label(reset_frame, text="New Password:").pack()
        self.new_password_entry = ttk.Entry(reset_frame, width=30, show="*")
        self.new_password_entry.pack(pady=5)
        
        # Confirm Password
        ttk.Label(reset_frame, text="Confirm Password:").pack()
        self.confirm_password_entry = ttk.Entry(reset_frame, width=30, show="*")
        self.confirm_password_entry.pack(pady=5)
        
        # Buttons
        button_frame = ttk.Frame(reset_frame)
        button_frame.pack(pady=10)
        
        ttk.Button(
            button_frame,
            text="Reset Password",
            command=self.reset_password
        ).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(
            button_frame,
            text="Back to Login",
            command=self.show_login_screen
        ).pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.reset_status_label = ttk.Label(reset_frame, text="", foreground="red")
        self.reset_status_label.pack()
        
    def show_auth_screen(self):
        """Display the authentication screen after successful login"""
        # Clear existing widgets
        for widget in self.main_frame.winfo_children():
            widget.destroy()
            
        # Create main authentication interface
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        self.paned_window = ttk.PanedWindow(self.main_frame, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True)
        
        # Left pane - Camera feed
        self.left_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.left_pane, weight=1)
        
        self.camera_frame = ttk.LabelFrame(self.left_pane, text="Camera Feed", padding=10)
        self.camera_frame.pack(fill=tk.BOTH, expand=True)
        
        self.camera_label = ttk.Label(self.camera_frame)
        self.camera_label.pack(fill=tk.BOTH, expand=True)
        
        # Right pane - Controls and status
        self.right_pane = ttk.Frame(self.paned_window, padding=10)
        self.paned_window.add(self.right_pane, weight=1)
        
        # Status frame
        self.status_frame = ttk.LabelFrame(self.right_pane, text="System Status", padding=10)
        self.status_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.status_label = ttk.Label(self.status_frame, text=f"Welcome {self.logged_in_user_name}!")
        self.status_label.pack(pady=5, anchor="w")
        
        self.alert_indicator = ttk.Label(self.status_frame, text="", font=("Arial", 16, "bold"))
        self.alert_indicator.pack(pady=5, anchor="w")
        
        self.vehicle_status_label = ttk.Label(self.status_frame,
                                           text="Vehicle Status: Disconnected",
                                           font=('Arial', 10))
        self.vehicle_status_label.pack(pady=5, anchor="w")
        
        # Buttons
        button_frame = ttk.Frame(self.status_frame)
        button_frame.pack(pady=10, fill=tk.X)
        
        self.emergency_btn = ttk.Button(
            button_frame,
            text="EMERGENCY STOP",
            command=self.emergency_stop,
            style='Emergency.TButton'
        )
        self.emergency_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.logout_btn = ttk.Button(
            button_frame,
            text="Logout",
            command=self.logout,
            style='Logout.TButton'
        )
        self.logout_btn.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # OTP frame
        self.otp_frame = ttk.LabelFrame(self.right_pane, text="Temporary Authorization", padding=10)
        self.otp_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.otp_label = ttk.Label(self.otp_frame, text="Enter Mobile App Access Code:")
        self.otp_label.pack(pady=5, anchor="w")
        
        self.otp_entry = ttk.Entry(self.otp_frame, width=15)
        self.otp_entry.pack(pady=5, fill=tk.X)
        
        self.verify_btn = ttk.Button(
            self.otp_frame,
            text="Verify Code",
            command=self.verify_otp
        )
        self.verify_btn.pack(pady=5, fill=tk.X)
        
        # Progress bar for face capture
        self.capture_progress_frame = ttk.Frame(self.otp_frame)
        self.capture_progress_frame.pack(fill=tk.X, pady=5)
        
        self.capture_progress_label = ttk.Label(self.capture_progress_frame, text="")
        self.capture_progress_label.pack(side=tk.LEFT, padx=5)
        
        self.capture_progress = ttk.Progressbar(
            self.capture_progress_frame, 
            orient=tk.HORIZONTAL, 
            length=200, 
            mode='determinate'
        )
        self.capture_progress.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.capture_progress_frame.pack_forget()  # Hide initially
        
        self.otp_status = ttk.Label(self.otp_frame, text="No active temporary access", foreground="gray")
        self.otp_status.pack(pady=5, anchor="w")
        
        # Initialize camera and start authentication
        self.init_camera()
        self.update_frame()
        
    def init_camera(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Could not access camera")
            self.destroy()

    def logout(self):
        """Handle logout and cleanup"""
        try:
            # Stop voice control
            if self.voice_control_active:
                self.stop_voice_control()
            
            # Stop gesture control
            if hasattr(self, 'gesture_control_active') and self.gesture_control_active:
                self.disable_gesture_control()
            
            # Stop vehicle
            if hasattr(self, 'vehicle_control') and self.vehicle_control:
                self.vehicle_control.stop_engine()
            
            # Clear session
            delete_session()
            
            # Reset state
            self.current_user = None
            self.current_user_id = None
            self.voice_control_active = False
            self.voice_control = None
            
            # Show login screen
            self.show_login_screen()
        except Exception as e:
            print(f"Error during logout: {e}")
            self.show_login_screen()

    def authenticate_user(self):
        """Authenticate user credentials"""
        user_identifier = self.user_identifier_entry.get().strip()
        password = self.password_entry.get()
        self.remember_me = self.remember_me_var.get()
        
        if not user_identifier or not password:
            self.login_status_label.config(text="Please enter both identifier and password")
            return
            
        connection = connect_to_mysql()
        if not connection:
            self.login_status_label.config(text="Database connection failed")
            return
            
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Check if identifier is email or vehicle registration
            if '@' in user_identifier:
                cursor.execute(f"""
                    SELECT * FROM {DATABASE_TABLE_USERS} 
                    WHERE {COLUMN_USERS_EMAIL} = %s
                """, (user_identifier,))
            else:
                cursor.execute(f"""
                    SELECT * FROM {DATABASE_TABLE_USERS} 
                    WHERE {COLUMN_USERS_VEHICLE_REG} = %s
                """, (user_identifier.upper(),))
                
            user = cursor.fetchone()
            
            if not user:
                self.login_status_label.config(text="Invalid credentials")
                return
                
            if not bcrypt.checkpw(password.encode('utf-8'), user[COLUMN_USERS_PASSWORD].encode('utf-8')):
                self.login_status_label.config(text="Invalid credentials")
                return
                
            # Authentication successful
            self.logged_in = True
            self.logged_in_user_id = user[COLUMN_USERS_ID]
            self.logged_in_user_email = user[COLUMN_USERS_EMAIL]
            self.logged_in_user_name = user[COLUMN_USERS_NAME]
            
            # Handle remember me functionality
            if self.remember_me:
                token = create_remember_me_token(self.logged_in_user_id)
                if token:
                    save_session(self.logged_in_user_id, token)
            
            # Force reload face data by clearing existing data first
            self._known_encodings = []
            self._known_names = []
            self._known_emails = []
            self._known_vehicle_regs = []
            self._known_phones = []
            self._authorized_names = set()
            
            # This will trigger fresh load of face data
            _ = self.known_encodings
            
            # Switch to authentication screen
            self.show_auth_screen()
            
        except mysql.connector.Error as err:
            self.login_status_label.config(text=f"Database error: {err}")
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()
    
    def send_reset_otp(self):
        """Send password reset OTP to user"""
        user_identifier = self.recovery_identifier_entry.get().strip()
        
        if not user_identifier:
            self.recovery_status_label.config(text="Please enter your email or vehicle registration")
            return
            
        connection = connect_to_mysql()
        if not connection:
            self.recovery_status_label.config(text="Database connection failed")
            return
            
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Check if identifier is email or vehicle registration
            if '@' in user_identifier:
                cursor.execute(f"""
                    SELECT * FROM {DATABASE_TABLE_USERS} 
                    WHERE {COLUMN_USERS_EMAIL} = %s
                """, (user_identifier,))
            else:
                cursor.execute(f"""
                    SELECT * FROM {DATABASE_TABLE_USERS} 
                    WHERE {COLUMN_USERS_VEHICLE_REG} = %s
                """, (user_identifier.upper(),))
                
            user = cursor.fetchone()
            
            if not user:
                self.recovery_status_label.config(text="No account found with that email or registration")
                return
                
            # Generate OTP
            otp = ''.join(random.choices(string.ascii_uppercase + string.digits, k=PASSWORD_RESET_OTP_LENGTH))
            expiry_time = datetime.now() + timedelta(minutes=PASSWORD_RESET_OTP_VALID_MINUTES)
            
            # Store OTP in database
            cursor.execute(f"""
                INSERT INTO {DATABASE_TABLE_PASSWORD_RESETS} 
                (user_id, otp_code, expiry_time) 
                VALUES (%s, %s, %s)
            """, (user[COLUMN_USERS_ID], otp, expiry_time))
            connection.commit()
            
            # Send email with OTP
            try:
                msg = MIMEText(f"Your password reset code is: {otp}\n\nThis code will expire in {PASSWORD_RESET_OTP_VALID_MINUTES} minutes.")
                msg['Subject'] = "Password Reset Code"
                msg['From'] = SENDER_EMAIL
                msg['To'] = user[COLUMN_USERS_EMAIL]

                with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                    server.login(SENDER_EMAIL, SENDER_PASSWORD)
                    server.sendmail(SENDER_EMAIL, [msg['To']], msg.as_string())
                    
                self.recovery_status_label.config(text=f"Reset code sent to {user[COLUMN_USERS_EMAIL]}", foreground="green")
                
                # Show password reset form
                self.show_reset_password_form(user[COLUMN_USERS_ID])
                
            except Exception as e:
                self.recovery_status_label.config(text=f"Failed to send email: {e}")
                
        except mysql.connector.Error as err:
            self.recovery_status_label.config(text=f"Database error: {err}")
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()
    
    def reset_password(self):
        """Reset user password with OTP verification"""
        otp = self.reset_otp_entry.get().strip()
        new_password = self.new_password_entry.get()
        confirm_password = self.confirm_password_entry.get()
        
        if not otp or not new_password or not confirm_password:
            self.reset_status_label.config(text="All fields are required")
            return
            
        if new_password != confirm_password:
            self.reset_status_label.config(text="Passwords do not match")
            return
            
        valid, message = validate_password(new_password, confirm_password)
        if not valid:
            self.reset_status_label.config(text=message)
            return
            
        connection = connect_to_mysql()
        if not connection:
            self.reset_status_label.config(text="Database connection failed")
            return
            
        try:
            cursor = connection.cursor(dictionary=True)
            
            # Verify OTP
            cursor.execute(f"""
                SELECT * FROM {DATABASE_TABLE_PASSWORD_RESETS} 
                WHERE user_id = %s 
                AND otp_code = %s 
                AND expiry_time > NOW()
                AND used = FALSE
            """, (self.reset_user_id, otp))
            
            reset_record = cursor.fetchone()
            
            if not reset_record:
                self.reset_status_label.config(text="Invalid or expired reset code")
                return
                
            # Update password
            hashed_pw = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_USERS} 
                SET {COLUMN_USERS_PASSWORD} = %s 
                WHERE {COLUMN_USERS_ID} = %s
            """, (hashed_pw, self.reset_user_id))
            
            # Mark OTP as used
            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_PASSWORD_RESETS} 
                SET used = TRUE 
                WHERE id = %s
            """, (reset_record['id'],))
            
            connection.commit()
            
            self.reset_status_label.config(text="Password reset successfully!", foreground="green")
            self.after(2000, self.show_login_screen)
            
        except mysql.connector.Error as err:
            self.reset_status_label.config(text=f"Database error: {err}")
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()
    
    def verify_otp(self):
        """Verify temporary access OTP"""
        entered_otp = self.otp_entry.get().strip()
       
        if not entered_otp:
            messagebox.showerror("Error", "Please enter an access code")
            return
            
        connection = connect_to_mysql()
        if not connection:
            messagebox.showerror("Error", "Cannot connect to database")
            return
            
        cursor = connection.cursor(dictionary=True)
    
        try:
            # Check OTP against the logged-in user
            cursor.execute(f"""
                SELECT * FROM {DATABASE_TABLE_OTPS} 
                WHERE otp_code = %s 
                AND user_id = %s
                AND is_used = FALSE 
                AND expiry_time > NOW()
            """, (entered_otp, self.logged_in_user_id))
            
            otp_data = cursor.fetchone()
            
            if not otp_data:
                messagebox.showerror("Error", "Invalid or expired access code")
                self.otp_status.config(text="Invalid code", foreground="red")
                return
                
            cursor.execute(f"""
                UPDATE {DATABASE_TABLE_OTPS} SET is_used = TRUE 
                WHERE otp_code = %s
            """, (entered_otp,))
            connection.commit()
            
            expiry_time = otp_data['expiry_time']
            remaining_time = expiry_time - datetime.now()
            hours = remaining_time.total_seconds() / 3600
            
            self.temp_authorized = True
            self.otp_expiry = expiry_time
            self.temp_face_capture_complete = False
            
            self.otp_status.config(
                text=f"Temporary Access Granted - Valid for {hours:.1f} hours",
                foreground="green"
            )
            self.status_label.config(text="Temporary Access Authorized!")
            self.alert_indicator.config(text="TEMPORARY ACCESS", foreground="blue")
            
            # Notify user about face capture
            self.engine.say("Please look at the camera for face capture. You have 10 seconds.")
            self.engine.runAndWait()
            
            # Start temporary face capture using main camera feed
            self.capturing_temp_face = True
            self.temp_face_capture_start = time.time()
            self.temp_face_encodings = []  # Initialize list to store encodings
            
            # Show progress bar
            self.capture_progress_frame.pack(fill=tk.X, pady=5)
            self.capture_progress['value'] = 0
            
        except mysql.connector.Error as err:
            messagebox.showerror("Database Error", f"Failed to verify OTP: {err}")
        finally:
            cursor.close()
            connection.close()

    def revoke_temp_access(self):
        """Revoke temporary access when expired"""
        if self.temp_authorized:
            self.temp_authorized = False
            self.temp_face_encoding = None
            self.temp_face_capture_complete = False
            self._authorized_names.discard(self.temp_authorized_name)
            self.current_otp = None
            self.otp_expiry = None
           
            self.otp_status.config(text="Temporary access expired", foreground="red")
            self.capture_progress_frame.pack_forget()  # Hide progress bar
           
            if not self.authorized_present:
                self.status_label.config(text="Temporary access expired. Waiting for authorized person.")
                self.alert_indicator.config(text="", foreground="")
               
                if self.engine_started:
                    self.emergency_stop()
                   
                self.engine.say("Temporary access has expired. Vehicle operation requires owner authorization.")
                self.engine.runAndWait()

    def send_alert_email(self, subject, body):
        """Send alert email to the logged in user"""
        global last_alert_time
        current_time = time.time()
        
        if not EMAIL_ENABLED:
            return
            
        if current_time - last_alert_time <= ALERT_COOLDOWN:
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
            last_alert_time = current_time
        except Exception as e:
            print(f"Error sending email: {e}")
            
    def enable_gesture_control(self):
        """Enable gesture control after authorization"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(True)
            print("Gesture control enabled")

    def disable_gesture_control(self):
        """Disable gesture control"""
        if self.gesture_recognizer:
            self.gesture_recognizer.enable_volume_control(False)
            print("Gesture control disabled")

    def increase_volume(self):
        """Handle volume up gesture"""
        if self.engine_started and self.gesture_recognizer and \
        (self.authorized_present or self.temp_authorized):
            print("Volume increased (thumb_up gesture detected)")
            self.status_label.config(text="Volume increased")
            self.engine.say("Volume increased")
            self.engine.runAndWait()

    def decrease_volume(self):
        """Handle volume down gesture"""
        if self.engine_started and self.gesture_recognizer and \
        (self.authorized_present or self.temp_authorized):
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
            try:
                if self.voice_control is None:
                    self.voice_control = VehicleVoiceControl(simulation_mode=self.simulation_mode)
                self.voice_control.activate()
                self.voice_control_active = True
                self._debug_print("Voice control system started")
            except Exception as e:
                self._debug_print(f"Error starting voice control: {e}")
                self.voice_control_active = False
                if self.voice_control:
                    self.voice_control.stop()
                    self.voice_control = None

    def stop_voice_control(self):
        """Stop the voice control system cleanly"""
        if self.voice_control_active and self.voice_control:
            try:
                self.voice_control.stop()
                self.voice_control_active = False
                self._debug_print("Voice control system stopped")
            except Exception as e:
                self._debug_print(f"Error stopping voice control: {e}")
            finally:
                self.voice_control = None

    def trigger_engine_start(self):
        """Trigger engine start when authorized"""
        if (ENGINE_TRIGGER_ENABLED and not self.engine_started) and \
        (self.authorized_present or (self.temp_authorized and self.temp_face_capture_complete)):
            
            # Only enable controls if properly authorized
            if self.authorized_present or self.temp_authorized:
                if DISPLAY_AUTHORIZATION_TEXT:
                    auth_text = "User Authorized!" if self.authorized_present else "Temporary Access Granted!"
                    self.status_label.config(text=f"{auth_text} You can now start the car.")
                    self.alert_indicator.config(text="AUTHORIZED", foreground="green")
                
                announcement = "User Authorized!" if self.authorized_present else "Temporary Access Granted!"
                self.engine.say(f"{announcement} You can now start the car.")
                self.engine.runAndWait()
                self.engine_started = True
                
                # Enable gesture control only if authorized
                self.enable_gesture_control()
                
                # Start voice control system only if authorized
                self.start_voice_control()
                print("Voice control activated")
                
                # Update vehicle status
                if self.simulation_mode:
                    print("[SIM] Vehicle engine started")

    def play_unauthorized_alarm(self):
        """Play unauthorized access alarm sound for maximum 10 seconds"""
        global unauthorized_alarm_active, alarm_start_time
        
        if not unauthorized_alarm_active:
            try:
                winsound.PlaySound(UNAUTHORIZED_SOUND_FILE, winsound.SND_ASYNC | winsound.SND_LOOP)
                unauthorized_alarm_active = True
                alarm_start_time = time.time()
                print("Alarm started")
            except Exception as e:
                print(f"Error playing sound: {e}")

    def stop_unauthorized_alarm(self):
        """Stop unauthorized access alarm"""
        global unauthorized_alarm_active
        
        if unauthorized_alarm_active:
            winsound.PlaySound(None, winsound.SND_PURGE)
            unauthorized_alarm_active = False
            # print("Alarm stopped")

    def emergency_stop(self):
        """Immediately stop the vehicle"""
        if hasattr(self, 'vehicle_stop_timer') and self.vehicle_stop_timer is not None:
            self.after_cancel(self.vehicle_stop_timer)
            self.vehicle_stop_timer = None

        if self.simulation_mode:
            print("[SIM] EMERGENCY STOP ACTIVATED")
            
        self.engine_started = False
        # Disable controls
        self.disable_gesture_control()
        self.stop_voice_control()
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
        self.disable_gesture_control()
        self.stop_voice_control()
        self.status_label.config(text="VEHICLE STOPPED: Unauthorized access!")
        self.alert_indicator.config(text="STOPPED", foreground="red")
        
        self.send_alert_email(
            "SDV Vehicle Stopped",
            f"Vehicle was automatically stopped due to unauthorized access at {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def _debug_print(self, message):
        """Print debug messages only when debug mode is enabled"""
        if self.debug_mode:
            print(message)
    
    def update_frame(self):
        """Update frame with face recognition and gesture control"""
        if not hasattr(self, 'cap') or self.cap is None:
            return
            
        try:
            ret, frame = self.cap.read()
            if not ret:
                self._debug_print("Failed to grab frame")
                return
                
            # Convert frame to RGB for face recognition
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Face detection and recognition
            face_locations = face_recognition.face_locations(rgb_frame)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
            
            # Process faces
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                # Face recognition logic
                matches = face_recognition.compare_faces(self.known_encodings, face_encoding)
                name = "Unknown"
                
                if True in matches:
                    first_match_index = matches.index(True)
                    name = self.known_names[first_match_index]
                    
                    if name in self.AUTHORIZED_NAMES:
                        if not self.authorized_present:
                            self.authorized_present = True
                            self.unauthorized_detected = False
                            self.unauthorized_detection_count = 0
                            self.authorization_start_time = time.time()
                            self.authorization_announced = False
                            self._debug_print(f"Authorized user detected: {name}")
                    else:
                        if not self.unauthorized_detected:
                            self.unauthorized_detected = True
                            self.unauthorized_detection_count += 1
                            self._debug_print(f"Unauthorized user detected: {name}")
                
                # Draw face box
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.putText(frame, name, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
            
            # Gesture control (only if authorized)
            if self.authorized_present and hasattr(self, 'gesture_control_active') and self.gesture_control_active:
                # Process gestures without printing
                self._process_gestures(frame)
            
            # Update display
            self._update_display(frame)
            
        except Exception as e:
            self._debug_print(f"Error in update_frame: {e}")
        
        # Schedule next update
        self.after(10, self.update_frame)
    
    def _process_gestures(self, frame):
        """Process gestures without printing status"""
        try:
            # Your existing gesture processing code here
            # Remove or comment out print statements
            pass
        except Exception as e:
            self._debug_print(f"Error in gesture processing: {e}")
    
    def _update_display(self, frame):
        """Update display without printing status"""
        try:
            # Convert frame for display
            display_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(display_frame)
            imgtk = ImageTk.PhotoImage(image=img)
            
            # Update display
            if hasattr(self, 'video_label'):
                self.video_label.imgtk = imgtk
                self.video_label.configure(image=imgtk)
        except Exception as e:
            self._debug_print(f"Error updating display: {e}")
    
    def start_voice_control(self):
        """Start voice control without printing status"""
        if not self.voice_control_active:
            try:
                if self.voice_control is None:
                    self.voice_control = VehicleVoiceControl(simulation_mode=self.simulation_mode)
                self.voice_control.activate()
                self.voice_control_active = True
                self._debug_print("Voice control system started")
            except Exception as e:
                self._debug_print(f"Error starting voice control: {e}")
                self.voice_control_active = False
                if self.voice_control:
                    self.voice_control.stop()
                    self.voice_control = None
    
    def stop_voice_control(self):
        """Stop voice control without printing status"""
        if self.voice_control_active and self.voice_control:
            try:
                self.voice_control.stop()
                self.voice_control_active = False
                self._debug_print("Voice control system stopped")
            except Exception as e:
                self._debug_print(f"Error stopping voice control: {e}")
            finally:
                self.voice_control = None

    def on_closing(self):
        """Clean up resources before closing"""
        try:
            # Stop voice control if active
            if self.voice_control_active:
                self.stop_voice_control()
            
            # Stop gesture control if active
            if hasattr(self, 'gesture_control_active') and self.gesture_control_active:
                self.disable_gesture_control()
            
            # Stop camera
            if hasattr(self, 'cap') and self.cap is not None:
                self.cap.release()
            
            # Stop vehicle control
            if hasattr(self, 'vehicle_control') and self.vehicle_control:
                self.vehicle_control.stop_engine()
            
            # Stop TTS system
            stop_tts()
            
            # Destroy the window
            self.destroy()
        except Exception as e:
            print(f"Error during cleanup: {e}")
            self.destroy()

if __name__ == "__main__":
    app = SDVFaceAuthGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()