import pyttsx3
import speech_recognition as sr
import time
import sys
import wave
import datetime
from collections import defaultdict

if sys.platform.startswith('win'):
    import msvcrt
else:
    def kbhit(): return False
    def getch(): return None

class VehicleVoiceControl:
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.engine = pyttsx3.init()
        
        # Set female voice
        voices = self.engine.getProperty('voices')
        if len(voices) > 1:
            self.engine.setProperty('voice', voices[1].id)  # Typically female voice
        self.engine.setProperty('rate', 150)
        
        # Initialize recognizer with distance handling parameters
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 3000  # Higher for distance
        self.recognizer.dynamic_energy_threshold = False  # More consistent
        self.recognizer.pause_threshold = 0.8  # Shorter pause threshold
        self.min_command_length = 3  # Minimum characters to consider as command
        
        # Initialize microphone
        self.microphone = sr.Microphone(device_index=0)

        self.is_active = False
        self.running = True
        self.wake_word = "hello rover"
        self.wake_word_alternatives = [
            "hello rova", "hello roma", "hello ruby",
            "hello google", "hello robot", "hello robo", "hello gufa"
        ]
        
        # Command alternatives mapping
        self.command_alternatives = {
            'window': ['wind', 'win', 'windows', 'windmill', 'pane', 'glass', 'glaze'],
            'sunroof': ['sun roof', 'sun proof', 'sonu', 'song', 'sun', 'sanu', 'moonroof', 'sky light', 'roof window', 'top'],
            'speed': ['speedy', 'speed up', 'speed down', 'fast', 'slow', 'velocity', 'pace', 'rate', 'accelerate', 'decelerate'],
            'turn': ['turning', 'tern', 'torn', 'call', 'tone', 'phone', 'steer', 'veer', 'direct', 'maneuver'],
            'mirror': ['mirrors', 'mere', 'mier', 'side mirror', 'rearview mirror', 'looking glass', 'reflect'],
            'headlight': ['headlights', 'head lamp', 'light', 'lights', 'beam', 'lamp', 'front light', 'dipped beam', 'main beam'],
            'boot': ['trunk', 'back', 'but', 'boat', 'luggage compartment', 'rear storage', 'cargo space'], # 'boot' is British English
            'bonnet': ['hood', 'bunnet', 'bon it', 'bone', 'bon', 'connect', 'engine cover', 'front cover'], # 'bonnet' is British English
            'door': ['doors', 'dore', 'dor', 'dorr', 'entryway', 'portal', 'gate', 'hatch'],
            'ac': ['air conditioner', 'a c', 'air con', 'air conditioning', 'climate control', 'cooler', 'ventilation'],
            'time': ['current time', 'what time is it', 'tell me the time', 'the time is', 'o clock', 'hours minutes', 'what is the hour'],
            'date': ['current date', 'what date is it', 'tell me the date', "what is today's date", 'the date is', 'day month year', 'what is the day', 'what is the month', 'what is the year'],
            'terminate': ['exit', 'quit', 'shutdown', 'stop', 'end', 'terminat', 'staminate', 'damini', 'and', 'cease', 'halt', 'power off', 'close program', 'finish', '10 minutes', 'kamini']
        }

        # Action alternatives
        self.action_alternatives = {
            'open': ['on', 'up', 'start', 'activate'],
            'close': ['off', 'down', 'shut', 'deactivate'],
            'increase': ['more', 'higher', 'faster', 'up'],
            'decrease': ['less', 'lower', 'slower', 'down']
        }

        # Vehicle state
        self.vehicle_state = {
            'windows': {'front_left': False, 'front_right': False,
                        'rear_left': False, 'rear_right': False},
            'sunroof': False,
            'speed': 0,
            'direction': 'straight',
            'side_mirrors': {'left': False, 'right': False},
            'headlights': False,
            'boot': False,
            'bonnet': False,
            'doors': {'front_left': False, 'front_right': False,
                      'rear_left': False, 'rear_right': False},
            'ac': False,
            'ac_temp': 22  # Default AC temperature
        }

        # Command mappings
        self.command_mappings = {
            'window': self.handle_window_command,
            'sunroof': self.handle_sunroof_command,
            'speed': self.handle_speed_command,
            'turn': self.handle_turn_command,
            'mirror': self.handle_mirror_command,
            'headlight': self.handle_headlight_command,
            'boot': self.handle_boot_command,
            'bonnet': self.handle_bonnet_command,
            'door': self.handle_door_command,
            'ac': self.handle_ac_command,
            'time': self.handle_time_command,
            'date': self.handle_date_command,
            'terminate': self.handle_terminate_command
        }

    def _is_wake_word_detected(self, text):
        """Enhanced wake word detection logic"""
        text = text.lower()
        
        # Exact match
        if self.wake_word in text:
            return True
            
        # Common alternatives
        if any(alt in text for alt in self.wake_word_alternatives):
            return True
            
        # Partial matching - "hello" + something starting with "ro"
        if "hello" in text and any(word.startswith("ro") for word in text.split()):
            return True
            
        # Phonetic similarity
        if "hello" in text and any(word[:2] == "ro" and len(word) > 2 for word in text.split()):
            return True
            
        return False

    def _match_command(self, text):
        """Match commands with alternatives"""
        text = text.lower()
        
        # First check for exact matches
        for cmd, handler in self.command_mappings.items():
            if cmd in text:
                return cmd, text
        
        # Then check alternatives
        for cmd, alternatives in self.command_alternatives.items():
            if any(alt in text for alt in alternatives):
                return cmd, text
        
        return None, text

    def _match_action(self, text):
        """Match actions with alternatives"""
        for action, alternatives in self.action_alternatives.items():
            if action in text or any(alt in text for alt in alternatives):
                return action
        return None

    def speak(self, text):
        """Output speech using female voice"""
        print(f"SYSTEM: {text}")
        self.engine.say(text)
        self.engine.runAndWait()

    def activate(self):
        """Start the system"""
        self.running = True
        self.is_active = False
        self.speak("System ready. Listening for wake word.")
        self.listen_for_wake_word()

    def listen_for_wake_word(self):
        """Wake word detection - silent mode"""
        print(f"\nListening for wake word: '{self.wake_word}' (Press ESC to quit)")
        print(f"Will also respond to: {', '.join(self.wake_word_alternatives)}")
        
        try:
            with self.microphone as source:
                print("Calibrating microphone for ambient noise...")
                self.recognizer.adjust_for_ambient_noise(source, duration=2)
                print("Calibration complete. Listening silently...")
                
                while self.running and not self.is_active:
                    try:
                        audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=2)
                        text = self.recognizer.recognize_google(audio).lower()
                        
                        if len(text) >= self.min_command_length:  # Ignore short noises
                            print(f"Heard: {text}")
                            if self._is_wake_word_detected(text):
                                self.is_active = True
                                self.speak("Yes, Abbas?")
                                break
                            
                    except sr.UnknownValueError:
                        continue  # Silently continue on unrecognized audio
                    except sr.WaitTimeoutError:
                        continue
                    except Exception as e:
                        print(f"Error: {e}")
                        break
                    
                    if sys.platform.startswith('win') and msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                        self.running = False
                        break

        except Exception as e:
            print(f"Microphone error: {e}")
            self.speak("Microphone problem detected")
            self.running = False
            return

        if self.is_active:
            self.main_loop()
        else:
            self.deactivate()

    def main_loop(self):
        """Main command processing - silent until valid command"""
        print("\nVoice control active. Listening for commands...")
        with self.microphone as source:
            while self.running and self.is_active:
                try:
                    audio = self.recognizer.listen(
                        source, 
                        timeout=3, 
                        phrase_time_limit=3,
                    )
                    text = self.recognizer.recognize_google(audio).lower()
                    
                    # Only process if text meets minimum length requirement
                    if len(text) >= self.min_command_length:
                        print(f"Command: {text}")
                        
                        cmd, full_text = self._match_command(text)
                        if cmd:
                            try:
                                if cmd == 'terminate':
                                    self.handle_terminate_command(full_text)
                                    continue
                                self.command_mappings[cmd](full_text)
                            except Exception as e:
                                print(f"Command error: {e}")
                                continue
                        # No else - silently ignore non-commands
                        
                except sr.UnknownValueError:
                    continue  # Silently continue on unrecognized audio
                except sr.WaitTimeoutError:
                    continue
                except Exception as e:
                    print(f"Error: {e}")
                    continue
                    
                if sys.platform.startswith('win') and msvcrt.kbhit() and msvcrt.getch() == b'\x1b':
                    self.is_active = False
                    self.speak("Returning to wake word mode.")
                    break

        if not self.running:
            self.deactivate()
        elif not self.is_active:
            self.listen_for_wake_word()

    def deactivate(self):
        """Shutdown the system"""
        self.is_active = False
        self.running = False
        self.speak("System shut down")

    def process_command(self, command):
        """Process voice commands"""
        cmd, full_text = self._match_command(command)
        if cmd:
            self.command_mappings[cmd](full_text)
        else:
            self.speak("I didn't understand that command.")
    
    def handle_terminate_command(self, command):
        """Handles the terminate command."""
        # Check for any termination keywords (both main and alternatives)
        if any(term in command for term in ['terminate', 'exit', 'quit', 'shutdown', 'stop', 'end']):
            self.speak("Terminating voice control system.")
            self.running = False
            self.is_active = False
            return True
        return False

    # AC Command Handler
    def handle_ac_command(self, command):
        action = self._match_action(command)
        
        if action == 'open' or action == 'close':
            # Handle temperature adjustment if mentioned
            if 'increase' in command or 'up' in command or 'hotter' in command:
                self.vehicle_state['ac_temp'] += 1
                self.speak(f"AC temperature increased to {self.vehicle_state['ac_temp']} degrees.")
            elif 'decrease' in command or 'down' in command or 'colder' in command:
                self.vehicle_state['ac_temp'] -= 1
                self.speak(f"AC temperature decreased to {self.vehicle_state['ac_temp']} degrees.")
            else:
                # Basic on/off control
                new_state = (action == 'open')
                if self.vehicle_state['ac'] == new_state:
                    self.speak(f"AC is already {'on' if new_state else 'off'}.")
                else:
                    self.vehicle_state['ac'] = new_state
                    self.speak(f"AC turned {'on' if new_state else 'off'}.")
        else:
            # If no action specified, just report status
            self.speak(f"AC is currently {'on' if self.vehicle_state['ac'] else 'off'} at {self.vehicle_state['ac_temp']} degrees.")

        if self.simulation_mode:
            print(f"[SIM] AC: {'on' if self.vehicle_state['ac'] else 'off'}, Temperature: {self.vehicle_state['ac_temp']}°C")

    # Time Command Handler
    def handle_time_command(self, command):
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        self.speak(f"The current time is {current_time}")
        if self.simulation_mode:
            print(f"[SIM] Current time: {current_time}")

    # Date Command Handler
    def handle_date_command(self, command):
        current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
        self.speak(f"Today's date is {current_date}")
        if self.simulation_mode:
            print(f"[SIM] Current date: {current_date}")

    # ... (rest of the existing command handlers remain exactly the same) ...
     # Command handlers with state checking and confirmation
    def handle_window_command(self, command):
        window_pos = None
        action = None

        if 'front left' in command:
            window_pos = 'front_left'
        elif 'front right' in command:
            window_pos = 'front_right'
        elif 'rear left' in command:
            window_pos = 'rear_left'
        elif 'rear right' in command:
            window_pos = 'rear_right'
        elif 'all' in command:
            window_pos = 'all'

        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if window_pos and action is not None:
            if window_pos == 'all':
                for window in self.vehicle_state['windows']:
                    if self.vehicle_state['windows'][window] == action:
                        self.speak(f"The {window.replace('_', ' ')} window is already {'open' if action else 'closed'}.")
                    else:
                        self.vehicle_state['windows'][window] = action
                        self.speak(f"All windows are now {'open' if action else 'closed'}.")
                if self.simulation_mode:
                    print(f"[SIM] Windows state: {self.vehicle_state['windows']}")
            else:
                if self.vehicle_state['windows'][window_pos] == action:
                    self.speak(f"The {window_pos.replace('_', ' ')} window is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['windows'][window_pos] = action
                    self.speak(f"The {window_pos.replace('_', ' ')} window is now {'open' if action else 'closed'}.")
                    if self.simulation_mode:
                        print(f"[SIM] Windows state: {self.vehicle_state['windows']}")
        else:
            self.speak("Window command not understood. Please specify which window and action (open/close).")

    def handle_sunroof_command(self, command):
        if 'open' in command:
            if self.vehicle_state['sunroof']:
                self.speak("Sunroof is already open.")
            else:
                self.vehicle_state['sunroof'] = True
                self.speak("Sunroof opened.")
        elif 'close' in command:
            if not self.vehicle_state['sunroof']:
                self.speak("Sunroof is already closed.")
            else:
                self.vehicle_state['sunroof'] = False
                self.speak("Sunroof closed.")

        if self.simulation_mode:
            print(f"[SIM] Sunroof state: {self.vehicle_state['sunroof']}")

    def handle_speed_command(self, command):
        if 'increase' in command or 'speed up' in command or 'accelerate' in command:
            self.vehicle_state['speed'] += 10
            self.speak(f"Increasing speed to {self.vehicle_state['speed']} km/h.")
        elif 'decrease' in command or 'slow down' in command or 'decelerate' in command:
            self.vehicle_state['speed'] = max(0, self.vehicle_state['speed'] - 10)
            self.speak(f"Decreasing speed to {self.vehicle_state['speed']} km/h.")
        elif 'stop' in command:
            self.vehicle_state['speed'] = 0
            self.speak("Vehicle stopped.")

        if self.simulation_mode:
            print(f"[SIM] Speed: {self.vehicle_state['speed']} km/h")

    def handle_turn_command(self, command):
        if 'right' in command:
            if self.vehicle_state['direction'] == 'right':
                self.speak("Already turning right.")
            else:
                self.vehicle_state['direction'] = 'right'
                self.speak("Turning right.")
        elif 'left' in command:
            if self.vehicle_state['direction'] == 'left':
                self.speak("Already turning left.")
            else:
                self.vehicle_state['direction'] = 'left'
                self.speak("Turning left.")
        elif 'straight' in command:
            if self.vehicle_state['direction'] == 'straight':
                self.speak("Already going straight.")
            else:
                self.vehicle_state['direction'] = 'straight'
                self.speak("Going straight.")

        if self.simulation_mode:
            print(f"[SIM] Direction: {self.vehicle_state['direction']}")

    def handle_mirror_command(self, command):
        mirror_pos = None
        action = None

        if 'left' in command:
            mirror_pos = 'left'
        elif 'right' in command:
            mirror_pos = 'right'
        elif 'both' in command:
            mirror_pos = 'both'

        if 'open' in command or 'extend' in command:
            action = True
        elif 'close' in command or 'fold' in command:
            action = False

        if mirror_pos and action is not None:
            if mirror_pos == 'both':
                changed = False
                if self.vehicle_state['side_mirrors']['left'] != action:
                    self.vehicle_state['side_mirrors']['left'] = action
                    changed = True
                if self.vehicle_state['side_mirrors']['right'] != action:
                    self.vehicle_state['side_mirrors']['right'] = action
                    changed = True
                if changed:
                    self.speak(f"Both mirrors are now {'open' if action else 'closed'}.")
                else:
                    self.speak(f"Both mirrors are already {'open' if action else 'closed'}.")
            else:
                if self.vehicle_state['side_mirrors'][mirror_pos] == action:
                    self.speak(f"The {mirror_pos} mirror is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['side_mirrors'][mirror_pos] = action
                    self.speak(f"The {mirror_pos} mirror is now {'open' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Mirrors state: {self.vehicle_state['side_mirrors']}")
        else:
            self.speak("Mirror command not understood. Please specify which mirror (left/right/both) and action (open/close).")

    def handle_headlight_command(self, command):
        action = None
        if 'on' in command:
            action = True
        elif 'off' in command:
            action = False

        if action is not None:
            if self.vehicle_state['headlights'] == action:
                self.speak(f"Headlights are already {'on' if action else 'off'}.")
            else:
                self.vehicle_state['headlights'] = action
                self.speak(f"Headlights turned {'on' if action else 'off'}.")

            if self.simulation_mode:
                print(f"[SIM] Headlights: {'on' if self.vehicle_state['headlights'] else 'off'}")
        else:
            self.speak("Headlight command not understood (on/off).")

    def handle_boot_command(self, command):
        action = None
        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if action is not None:
            if self.vehicle_state['boot'] == action:
                self.speak(f"Boot is already {'open' if action else 'closed'}.")
            else:
                self.vehicle_state['boot'] = action
                self.speak(f"Boot {'opened' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Boot: {'open' if self.vehicle_state['boot'] else 'closed'}")
        else:
            self.speak("Boot command not understood (open/close).")

    def handle_bonnet_command(self, command):
        action = None
        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if action is not None:
            if self.vehicle_state['bonnet'] == action:
                self.speak(f"Bonnet is already {'open' if action else 'closed'}.")
            else:
                self.vehicle_state['bonnet'] = action
                self.speak(f"Bonnet {'opened' if action else 'closed'}.")

            if self.simulation_mode:
                print(f"[SIM] Bonnet: {'open' if self.vehicle_state['bonnet'] else 'closed'}")
        else:
            self.speak("Bonnet command not understood (open/close).")

    def handle_door_command(self, command):
        door_pos = None
        action = None

        if 'front left' in command:
            door_pos = 'front_left'
        elif 'front right' in command:
            door_pos = 'front_right'
        elif 'rear left' in command:
            door_pos = 'rear_left'
        elif 'rear right' in command:
            door_pos = 'rear_right'
        elif 'all' in command:
            door_pos = 'all'

        if 'open' in command:
            action = True
        elif 'close' in command:
            action = False

        if door_pos and action is not None:
            if door_pos == 'all':
                for door in self.vehicle_state['doors']:
                    if self.vehicle_state['doors'][door] == action:
                        self.speak(f"The {door.replace('_', ' ')} door is already {'open' if action else 'closed'}.")
                    else:
                        self.vehicle_state['doors'][door] = action
                        self.speak(f"All doors are now {'open' if action else 'closed'}.")
                if self.simulation_mode:
                    print(f"[SIM] Doors state: {self.vehicle_state['doors']}")
            else:
                if self.vehicle_state['doors'][door_pos] == action:
                    self.speak(f"The {door_pos.replace('_', ' ')} door is already {'open' if action else 'closed'}.")
                else:
                    self.vehicle_state['doors'][door_pos] = action
                    self.speak(f"The {door_pos.replace('_', ' ')} door is now {'open' if action else 'closed'}.")
                    if self.simulation_mode:
                        print(f"[SIM] Doors state: {self.vehicle_state['doors']}")
        else:
            self.speak("Door command not understood. Please specify which door (front left/front right/rear left/rear right/all) and action (open/close).")


if __name__ == "__main__":
    print("Vehicle Voice Control System with Phonetic Command Recognition")
    print("Initializing...\n")
    
    vvc = VehicleVoiceControl(simulation_mode=True)
    vvc.activate()