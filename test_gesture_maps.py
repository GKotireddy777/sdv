import cv2
import time
from gesture_recognizer import GestureRecognizer
from google_map_control import GoogleMapController
import os

def test_gesture_maps_integration():
    """Test gesture recognition triggering Google Maps zoom"""
    
    # Initialize gesture recognizer
    print("Initializing gesture recognizer...")
    gesture_recognizer = GestureRecognizer()
    
    # Initialize Google Maps controller
    print("Initializing Google Maps controller...")
    chrome_for_testing_path = r"C:\chrome-for-testing\chrome-win64\chrome.exe"
    chromedriver_path = r"C:\chromedriver\chromedriver.exe"
    
    if not os.path.exists(chrome_for_testing_path) or not os.path.exists(chromedriver_path):
        print("Chrome for Testing or ChromeDriver not found. Please set them up first.")
        return
    
    map_controller = GoogleMapController(
        headless=False,
        chrome_binary_path=chrome_for_testing_path,
        chromedriver_path=chromedriver_path
    )
    
    # Initialize camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open camera")
        return
    
    print("Camera opened. Make zoom gestures to test...")
    print("Press 'q' to quit")
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            # Process frame for gesture recognition
            processed_frame, current_gesture = gesture_recognizer.process_frame(frame)
            
            # Handle gestures
            if current_gesture == "zoom_in":
                print("Zoom IN gesture detected!")
                map_controller.zoom_in()
                time.sleep(1)  # Prevent multiple triggers
                
            elif current_gesture == "zoom_out":
                print("Zoom OUT gesture detected!")
                map_controller.zoom_out()
                time.sleep(1)  # Prevent multiple triggers
            
            # Display the frame
            cv2.imshow('Gesture Test', processed_frame)
            
            # Check for quit
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
    except KeyboardInterrupt:
        print("Test interrupted")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        map_controller.close()
        print("Test completed")

if __name__ == "__main__":
    test_gesture_maps_integration() 