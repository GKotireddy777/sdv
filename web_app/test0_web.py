import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import cv2
import face_recognition
import numpy as np
import mysql.connector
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
import bcrypt
import pickle
import json
from google_map_control import GoogleMapController
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, Response
from flask_session import Session
from web_app.forms import LoginForm
import threading
import atexit
import time

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# ==== Configuration (copy from test0.py) ====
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

# ==== Utility and DB functions (copy from test0.py) ====
def connect_to_mysql():
    try:
        return mysql.connector.connect(
            host="172.22.196.74",
            user="kot",
            password="abassakanni",
            database="face_auth"
        )
    except mysql.connector.Error as err:
        print(f"Failed to connect to MySQL: {err}")
        return None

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
            base_query = f"""SELECT u.{COLUMN_USERS_NAME}, u.{COLUMN_USERS_EMAIL}, \
                            u.{COLUMN_USERS_VEHICLE_REG}, u.{COLUMN_USERS_PHONE},\
                            fs.{COLUMN_SAMPLES_FACE_ENCODING} \
                            FROM {DATABASE_TABLE_USERS} u \
                            JOIN {DATABASE_TABLE_FACE_SAMPLES} fs \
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

# ==== Flask Routes ====
def is_logged_in():
    return 'user_id' in session

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_logged_in():
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user_identifier = form.identifier.data.strip()
        password = form.password.data
        remember_me = form.remember_me.data
        
        connection = connect_to_mysql()
        if not connection:
            flash('Database connection failed', 'error')
            return render_template('login.html', form=form)
        try:
            cursor = connection.cursor(dictionary=True)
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
            if not user or not bcrypt.checkpw(password.encode('utf-8'), user[COLUMN_USERS_PASSWORD].encode('utf-8')):
                flash('Invalid credentials', 'error')
                return render_template('login.html', form=form)
            # Success: store user info in session
            session['user_id'] = user[COLUMN_USERS_ID]
            session['user_email'] = user[COLUMN_USERS_EMAIL]
            session['user_name'] = user[COLUMN_USERS_NAME]
            session['remember_me'] = remember_me
            return redirect(url_for('dashboard'))
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'error')
            return render_template('login.html', form=form)
        finally:
            if 'cursor' in locals():
                cursor.close()
            connection.close()
    return render_template('login.html', form=form)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    # Render forgot password form and handle POST
    pass

@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    # Render reset password form and handle POST
    pass

@app.route('/dashboard')
@login_required
def dashboard():
    user_name = session.get('user_name', 'User')
    return render_template('dashboard.html', user_name=user_name)

# Global camera object and lock for thread safety
camera_lock = threading.Lock()
camera = None

def get_camera():
    global camera
    with camera_lock:
        if camera is None:
            camera = cv2.VideoCapture(0)
        if not camera.isOpened():
            camera.open(0)
        return camera

# Global variable to track authentication status
last_auth_status = {'authorized': False, 'name': None}

# Dual-buffer globals for smooth streaming
latest_raw_frame = None
latest_overlay_frame = None
frame_lock = threading.Lock()

# Background thread for grabbing frames and running face recognition
class CameraProcessor(threading.Thread):
    def __init__(self, user_id):
        super().__init__(daemon=True)
        self.user_id = user_id
        self.running = True
        self.cam = get_camera()
        self.frame_count = 0
        self.known_encodings, self.known_names, _, _, _ = (load_authorized_encodings_from_mysql(user_id)
                                                          if user_id else ([], [], [], [], []))
        print(f'Loaded {len(self.known_encodings)} known encodings for user_id={user_id}')
        self.AUTHENTICATION_THRESHOLD = 0.45
        global last_auth_status

    def run(self):
        global latest_raw_frame, latest_overlay_frame, last_auth_status
        while self.running:
            success, frame = self.cam.read()
            if not success:
                continue
            # Always update the latest raw frame for streaming
            with frame_lock:
                latest_raw_frame = frame.copy()
            # Only run face recognition every 10th frame
            if self.frame_count % 10 == 0:
                display_frame = frame.copy()
                small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
                rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                face_locations = face_recognition.face_locations(rgb_small_frame)
                face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
                authorized_found = False
                name = None
                for i, (top, right, bottom, left) in enumerate(face_locations):
                    top *= 2
                    right *= 2
                    bottom *= 2
                    left *= 2
                    if self.known_encodings and i < len(face_encodings):
                        face_encoding = face_encodings[i]
                        matches = face_recognition.compare_faces(self.known_encodings, face_encoding, self.AUTHENTICATION_THRESHOLD)
                        face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                        best_match_index = int(np.argmin(face_distances))
                        if matches[best_match_index]:
                            name = self.known_names[best_match_index]
                            authorized_found = True
                            cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                            cv2.putText(display_frame, f"Authorized: {name}", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
                        else:
                            cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                            cv2.putText(display_frame, "Unauthorized", (left + 6, bottom - 6),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
                    else:
                        cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 0, 255), 2)
                        cv2.putText(display_frame, "No auth users", (left + 6, bottom - 6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                last_auth_status['authorized'] = authorized_found
                last_auth_status['name'] = name if authorized_found else None
                # Update the global overlay frame
                with frame_lock:
                    latest_overlay_frame = display_frame.copy()
            self.frame_count += 1

# Start the camera processor thread for the current user
camera_threads = {}
def start_camera_processor(user_id):
    global camera_threads
    if user_id not in camera_threads or not camera_threads[user_id].is_alive():
        camera_threads[user_id] = CameraProcessor(user_id)
        camera_threads[user_id].start()

def gen_frames(user_id):
    start_camera_processor(user_id)
    while True:
        with frame_lock:
            frame = latest_overlay_frame.copy() if latest_overlay_frame is not None else (
                latest_raw_frame.copy() if latest_raw_frame is not None else None)
        if frame is not None:
            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        else:
            time.sleep(0.01)

@app.route('/camera_feed')
@login_required
def camera_feed():
    user_id = session.get('user_id')
    return Response(gen_frames(user_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/video_feed')
@login_required
def video_feed():
    user_id = session.get('user_id')
    return Response(gen_frames(user_id), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
@login_required
def status():
    user_name = session.get('user_name', 'User')
    status_text = f"Welcome {user_name}!"
    alert_text = ""
    alert_color = ""
    vehicle_status = "Vehicle Status: Connected | Engine: Off | Mode: SIMULATION"
    otp_status = "No active temporary access"
    otp_color = "gray"
    # Add feedback for authorized user
    global last_auth_status
    if last_auth_status.get('authorized'):
        status_text = f"Authorized: {last_auth_status.get('name')}"
        alert_text = "User authenticated"
        alert_color = "green"
    if session.get('emergency_stopped'):
        alert_text = "EMERGENCY STOP ACTIVATED!"
        alert_color = "red"
        status_text = "EMERGENCY STOP ACTIVATED!"
    if session.get('temp_authorized'):
        otp_status = session.get('otp_status', 'Temporary Access Granted')
        otp_color = "green"
    elif session.get('otp_status') == 'Invalid code':
        otp_status = 'Invalid code'
        otp_color = 'red'
    return jsonify({
        'status_text': status_text,
        'alert_text': alert_text,
        'alert_color': alert_color,
        'vehicle_status': vehicle_status,
        'otp_status': otp_status,
        'otp_color': otp_color
    })

@app.route('/camera_status')
@login_required
def camera_status():
    cam = get_camera()
    active = cam.isOpened() if cam else False
    error = not active
    return jsonify({'active': active, 'error': error})

@app.route('/emergency_stop', methods=['POST'])
@login_required
def emergency_stop():
    session['emergency_stopped'] = True
    # In real logic, stop engine, disable controls, send alert, etc.
    return jsonify({'success': True, 'message': 'Emergency stop activated!'})

@app.route('/verify_otp', methods=['POST'])
@login_required
def verify_otp():
    otp = request.form.get('otp', '').strip()
    # Placeholder: accept '123456' as valid OTP
    if otp == '123456':
        session['temp_authorized'] = True
        session['otp_status'] = 'Temporary Access Granted - Valid for 24.0 hours'
        return jsonify({'success': True, 'message': 'Temporary access granted!'})
    else:
        session['temp_authorized'] = False
        session['otp_status'] = 'Invalid code'
        return jsonify({'success': False, 'message': 'Invalid or expired access code'})

# ... Add more routes as needed for gesture, voice, alerts, etc. ...

gesture_recognizer = GestureRecognizer()
vehicle_voice_control = VehicleVoiceControl()

def release_camera_on_exit():
    global camera
    if camera is not None:
        print('Releasing camera on exit')
        camera.release()
        camera = None

atexit.register(release_camera_on_exit)

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, host='0.0.0.0', port=5000) 