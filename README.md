# REAL-TIME GESTURE AND CONTINUOUS AUTHENTICATION SYSTEM FOR SOFTWARE-DEFINED VEHICLES

## Overview
This project is a robust, multi-modal system for secure and intelligent vehicle access and control, integrating gesture recognition, voice command processing, face authentication, and a dedicated mobile application for OTP-based vehicle entry. It is designed for next-generation Software-Defined Vehicles (SDVs), enhancing security, usability, and flexibility for connected car and fleet management scenarios.

## Features

### 1. Gesture Recognition
- Real-time hand gesture detection and classification using deep learning models (TensorFlow/Keras).
- Custom dataset collection and model training for gesture commands.
- Keypoint classification and gesture dataset management.

### 2. Voice Command Processing
- Voice command recognition and mapping to system actions.
- Integration with PyAudio for audio input.
- Text-to-speech (TTS) feedback system.

### 3. Face Recognition & Authentication
- Face detection and recognition for user authentication.
- Secure login and session management.
- Face model training and storage.

### 4. Secure OTP-based Vehicle Access (Mobile App)
- Flutter-based mobile app for user registration, login, OTP generation/verification, and real-time vehicle location tracking.
- Secure OTP generation, delivery (via SMS/email), and validation for vehicle access.
- Dashboard for user and vehicle management.
- Persistent session management and secure credential handling (Bcrypt).
- Clean, user-friendly UI for all access and security workflows.

### 5. Real-time Vehicle Location Tracking
- GPS-based vehicle location tracking and visualization on maps.
- Location data storage and retrieval for monitoring and analytics.

### 6. Backend Services
- Node.js/Express RESTful API for user authentication, OTP management, and location updates.
- Secure password hashing and verification.
- Email and SMS services for OTP delivery.
- Middleware for authentication and request validation.
- MongoDB/MySQL integration for user and location data storage.

### 7. Data Management
- MySQL remote connection for data storage.
- Dataset folders for gestures and images.

### 8. Testing & Utilities
- Multiple test scripts for gesture, authentication, and detection modules.
- Utility scripts for environment setup and Chrome version checking.

### 9. Modular Design
- Organized codebase with clear separation of concerns (recognition, authentication, mobile app, backend, utils).
- Easily extensible for new gestures, commands, or features.

## Technologies Used
- Python
- Flutter (Dart)
- Node.js, Express
- TensorFlow, Keras
- OpenCV
- PyAudio
- MySQL, MongoDB
- Firebase
- REST API
- Geolocation
- Bcrypt
- SMS/Email APIs

## Directory Structure (Key Components)
- `gesture_model.h5`, `my_model.keras`, `face_model.pkl`: Pre-trained models for gesture and face recognition.
- `gesture_dataset/`, `images/`, `model/`, `sounds/`: Data and model storage.
- `face_recognition_web/`: Face recognition and authentication modules.
- `StudioProjects/sdv_otp_app/`: Flutter mobile app for OTP-based vehicle access and tracking.
- `StudioProjects/sdv_otp_app/sdv_otp_backend/`: Node.js backend for authentication, OTP, and location services.
- `test*.py`, `test_gesture_maps.py`: Test scripts for various modules.
- `requirements.txt`: Python dependencies.
- `.gitignore`: Excludes large files and folders from version control.

## Getting Started
1. **Clone the repository**
2. **Set up Python environment**
   - Install dependencies: `pip install -r requirements.txt`
   - Download or train models as needed.
3. **Set up the mobile app**
   - Navigate to `StudioProjects/sdv_otp_app/`
   - Install Flutter dependencies: `flutter pub get`
   - Configure environment variables and backend endpoints.
4. **Set up the backend**
   - Navigate to `StudioProjects/sdv_otp_app/sdv_otp_backend/`
   - Install Node.js dependencies: `npm install`
   - Configure `.env` for database and API keys.
5. **Run the system**
   - Start backend server, Python modules, and mobile app as needed.

## Use Cases
- Secure vehicle access for SDVs using multi-factor authentication (gesture, voice, face, OTP).
- Real-time vehicle tracking and monitoring for fleet management.
- Extensible platform for smart mobility and connected car solutions.

## Authors & Credits
- Project Owner: Alchemist70
- Contributors: (Add your team or contributors here)

## License
See `LICENSE` file for details.

---
For more details, refer to the project documentation and SDV_FINAL_PAPER.pdf.
