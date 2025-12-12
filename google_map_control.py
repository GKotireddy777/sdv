from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
import threading
import time
import os

class GoogleMapController:
    def __init__(self, headless=True, chrome_binary_path=None, chromedriver_path=None):
        self.headless = headless
        self.chrome_binary_path = chrome_binary_path
        self.chromedriver_path = chromedriver_path
        self.driver = None
        self.lock = threading.Lock()
        self._init_browser()

    def _init_browser(self):
        chrome_options = Options()
        
        # Use Chrome for Testing if path is provided
        if self.chrome_binary_path and os.path.exists(self.chrome_binary_path):
            chrome_options.binary_location = self.chrome_binary_path
            print(f"Using Chrome for Testing at: {self.chrome_binary_path}")
        
        if self.headless:
            chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--window-size=1200,800')
        chrome_options.add_argument('--disable-dev-shm-usage')
        
        # Use manual ChromeDriver if provided, otherwise try webdriver-manager
        if self.chromedriver_path and os.path.exists(self.chromedriver_path):
            service = Service(self.chromedriver_path)
            print(f"Using manual ChromeDriver at: {self.chromedriver_path}")
        else:
            try:
                from webdriver_manager.chrome import ChromeDriverManager
                service = Service(ChromeDriverManager().install())
                print("Using webdriver-manager ChromeDriver")
            except Exception as e:
                print(f"Error with webdriver-manager: {e}")
                print("Please provide a manual ChromeDriver path")
                return
        
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.get('https://www.google.com/maps')
        time.sleep(3)  # Wait for the page to load

    def zoom_in(self, times=1):
        with self.lock:
            print("[GoogleMapController] Zooming in...")
            for _ in range(times):
                try:
                    self.driver.execute_script("document.querySelector('button[aria-label=\\'Zoom in\\']').click();")
                except Exception as e:
                    print(f"[GoogleMapController] Zoom in JS error: {e}")
                time.sleep(0.5)

    def zoom_out(self, times=1):
        with self.lock:
            print("[GoogleMapController] Zooming out...")
            for _ in range(times):
                try:
                    self.driver.execute_script("document.querySelector('button[aria-label=\\'Zoom out\\']').click();")
                except Exception as e:
                    print(f"[GoogleMapController] Zoom out JS error: {e}")
                time.sleep(0.5)

    def pan_left(self, times=1):
        with self.lock:
            print("[GoogleMapController] Panning left...")
            for _ in range(times):
                try:
                    self.driver.execute_script("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft'}));")
                except Exception as e:
                    print(f"[GoogleMapController] Pan left JS error: {e}")
                time.sleep(0.3)

    def pan_right(self, times=1):
        with self.lock:
            print("[GoogleMapController] Panning right...")
            for _ in range(times):
                try:
                    self.driver.execute_script("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight'}));")
                except Exception as e:
                    print(f"[GoogleMapController] Pan right JS error: {e}")
                time.sleep(0.3)

    def pan_up(self, times=1):
        with self.lock:
            print("[GoogleMapController] Panning up...")
            for _ in range(times):
                try:
                    self.driver.execute_script("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowUp'}));")
                except Exception as e:
                    print(f"[GoogleMapController] Pan up JS error: {e}")
                time.sleep(0.3)

    def pan_down(self, times=1):
        with self.lock:
            print("[GoogleMapController] Panning down...")
            for _ in range(times):
                try:
                    self.driver.execute_script("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowDown'}));")
                except Exception as e:
                    print(f"[GoogleMapController] Pan down JS error: {e}")
                time.sleep(0.3)

    def close(self):
        with self.lock:
            if self.driver:
                self.driver.quit()
                self.driver = None

if __name__ == "__main__":
    # Example paths - update these to your actual paths
    chrome_for_testing_path = r"C:\chrome-for-testing\chrome-win64\chrome.exe"
    chromedriver_path = r"C:\chromedriver\chromedriver.exe"  # Update this path
    
    # Check if Chrome for Testing exists
    if not os.path.exists(chrome_for_testing_path):
        print(f"Chrome for Testing not found at: {chrome_for_testing_path}")
        print("Please download Chrome for Testing from: https://googlechromelabs.github.io/chrome-for-testing/")
        print("And extract it to C:\\chrome-for-testing\\")
        exit(1)
    
    # Check if ChromeDriver exists
    if not os.path.exists(chromedriver_path):
        print(f"ChromeDriver not found at: {chromedriver_path}")
        print("Please download ChromeDriver from: https://chromedriver.chromium.org/downloads")
        print("And place it in C:\\chromedriver\\")
        exit(1)
    
    controller = GoogleMapController(
        headless=False, 
        chrome_binary_path=chrome_for_testing_path,
        chromedriver_path=chromedriver_path
    )
    
    print("Google Maps opened. Zooming in...")
    time.sleep(5)
    controller.zoom_in()
    print("Zoomed in. Waiting 2 seconds...")
    time.sleep(2)
    controller.zoom_out()
    print("Zoomed out. Waiting 2 seconds...")
    time.sleep(2)
    controller.close()
    print("Closed Google Maps.") 