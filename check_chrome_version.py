import subprocess
import re
import os

def get_chrome_version(chrome_path):
    """Get Chrome version from the binary"""
    try:
        result = subprocess.run([chrome_path, '--version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            # Extract version number
            version_match = re.search(r'(\d+\.\d+\.\d+\.\d+)', result.stdout)
            if version_match:
                return version_match.group(1)
    except Exception as e:
        print(f"Error getting Chrome version: {e}")
    return None

if __name__ == "__main__":
    chrome_path = r"C:\chrome-for-testing\chrome-win64\chrome.exe"
    
    if os.path.exists(chrome_path):
        version = get_chrome_version(chrome_path)
        if version:
            print(f"Chrome for Testing version: {version}")
            major_version = version.split('.')[0]
            print(f"Major version: {major_version}")
            print(f"Download ChromeDriver version {major_version} from:")
            print(f"https://chromedriver.chromium.org/downloads")
        else:
            print("Could not determine Chrome version")
    else:
        print(f"Chrome for Testing not found at: {chrome_path}") 