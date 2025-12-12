import pyttsx3
import threading
import queue
import time

class TTSSystem:
    def __init__(self):
        self.engine = pyttsx3.init()
        voices = self.engine.getProperty('voices')
        if len(voices) > 1:
            self.engine.setProperty('voice', voices[1].id)  # Female voice
        self.engine.setProperty('rate', 150)
        
        # Thread management
        self.speech_queue = queue.Queue()
        self.tts_thread = None
        self.running = True
        self.thread_lock = threading.Lock()
        
        # Start the TTS thread
        self._start_tts_thread()
    
    def _start_tts_thread(self):
        """Start the TTS processing thread"""
        with self.thread_lock:
            if self.tts_thread is None or not self.tts_thread.is_alive():
                self.running = True
                self.tts_thread = threading.Thread(target=self._tts_loop, daemon=True)
                self.tts_thread.start()
    
    def _tts_loop(self):
        """Main TTS processing loop"""
        while self.running:
            try:
                # Get text from queue with timeout
                try:
                    text = self.speech_queue.get(timeout=0.1)
                    if text is None:  # Shutdown signal
                        break
                    
                    # Process the text
                    print(f"SYSTEM: {text}")
                    self.engine.say(text)
                    self.engine.runAndWait()
                    
                    # Mark task as done
                    self.speech_queue.task_done()
                except queue.Empty:
                    continue
                except Exception as e:
                    print(f"Error in TTS loop: {e}")
                    continue
                    
            except Exception as e:
                print(f"Critical error in TTS loop: {e}")
                time.sleep(0.1)  # Prevent tight loop on error
    
    def speak(self, text):
        """Add text to the speech queue"""
        if not self.running:
            self._start_tts_thread()
        try:
            self.speech_queue.put(text)
        except Exception as e:
            print(f"Error queueing speech: {e}")
    
    def stop(self):
        """Clean shutdown of the TTS system"""
        with self.thread_lock:
            self.running = False
            if self.tts_thread and self.tts_thread.is_alive():
                # Add None to queue as shutdown signal
                try:
                    self.speech_queue.put(None)
                except:
                    pass
                # Wait for thread to finish
                self.tts_thread.join(timeout=2)
            # Clear the queue
            while not self.speech_queue.empty():
                try:
                    self.speech_queue.get_nowait()
                    self.speech_queue.task_done()
                except:
                    pass

# Global TTS instance
_tts_instance = None

def get_tts():
    """Get or create the global TTS instance"""
    global _tts_instance
    if _tts_instance is None:
        _tts_instance = TTSSystem()
    return _tts_instance

def speak(text):
    """Global speak function"""
    get_tts().speak(text)

def stop_tts():
    """Stop the global TTS system"""
    global _tts_instance
    if _tts_instance is not None:
        _tts_instance.stop()
        _tts_instance = None 