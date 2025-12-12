import cv2
import face_recognition
import numpy as np
import pickle
import os
import tkinter as tk
from tkinter import simpledialog, messagebox
import mysql.connector
import base64
import pickle

# ==== MySQL Database Connection ====
def connect_to_mysql():
    return mysql.connector.connect(
        host="localhost",  # Your host
        user="root",  # Your MySQL username
        password="abassakanni",  # Your MySQL password
        database="face_auth"  # The database name
    )

# ==== Create Directories for Storage ====
if not os.path.exists('database'):
    os.makedirs('database')

if not os.path.exists('images'):
    os.makedirs('images')

# ==== Initialize Webcam ====
video_capture = cv2.VideoCapture(0)

captured_encodings = []
captured_names = []

# ==== GUI Setup ====
def start_capture():
    user_name = name_entry.get()
    
    if not user_name:
        messagebox.showerror("Input Error", "Please enter a name before capturing.")
        return

    # ==== Instructions ====
    print("\nFace Capture Mode Activated")
    print(f"Capturing face for {user_name}.")
    print("Press 'c' to capture your face.")
    print("Press 'q' to finish capturing and save.\n")

    while True:
        ret, frame = video_capture.read()
        if not ret:
            continue

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        for (top, right, bottom, left) in face_locations:
            cv2.rectangle(frame, (left, top), (right, bottom), (255, 0, 0), 2)

        cv2.putText(frame, "Press 'c' to capture, 'q' to quit", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

        cv2.imshow('Face Capture', frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord('c'):
            if face_encodings:
                captured_encodings.append(face_encodings[0])
                captured_names.append(user_name)
                
                # Save captured image to 'images/' directory
                face_image = frame[top:bottom, left:right]
                image_path = f"images/{user_name}_{len(captured_encodings)}.jpg"
                cv2.imwrite(image_path, face_image)
                
                print(f"Face captured and stored for {user_name}. Image saved to {image_path}")
            else:
                print("No face detected, please try again!")

        elif key == ord('q'):
            break

    # ==== Save Encodings to MySQL Database ====
    if captured_encodings:
        db_connection = connect_to_mysql()
        cursor = db_connection.cursor()

        # Insert each encoding and name into MySQL database
        for encoding, name in zip(captured_encodings, captured_names):
            # Convert encoding (numpy array) to string for storage
            encoding_str = base64.b64encode(pickle.dumps(encoding)).decode('utf-8')
            
            # Insert data into 'users' table
            query = "INSERT INTO users (name, face_encoding) VALUES (%s, %s)"
            cursor.execute(query, (name, encoding_str))

        db_connection.commit()
        cursor.close()
        db_connection.close()

        print("\nFace(s) saved successfully in MySQL database")
        messagebox.showinfo("Success", f"Face(s) for {user_name} saved successfully in MySQL database!")
    else:
        print("\nNo faces captured. Nothing saved.")
        messagebox.showerror("Capture Error", "No faces captured. Nothing saved.")

# ==== Create the GUI Window ====
root = tk.Tk()
root.title("Face Registration")

# Add a label and text field for entering name
label = tk.Label(root, text="Enter your Name/ID:")
label.pack(padx=20, pady=10)

name_entry = tk.Entry(root)
name_entry.pack(padx=20, pady=10)

# Add a button to start face capture
capture_button = tk.Button(root, text="Start Face Capture", command=start_capture)
capture_button.pack(pady=20)

# Add an exit button
exit_button = tk.Button(root, text="Exit", command=root.quit)
exit_button.pack(pady=10)

# Start the GUI loop
root.mainloop()

# ==== Cleanup (after GUI is closed) ====
video_capture.release()
cv2.destroyAllWindows()
