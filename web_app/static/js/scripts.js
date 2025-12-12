// Handle voice control activation
function setupVoiceControl() {
    if (typeof VoiceControl !== 'undefined') {
        const voiceControl = new VoiceControl();
        
        // Only enable if authorized
        document.addEventListener('authStateChanged', (e) => {
            if (e.detail.authorized) {
                voiceControl.activate();
            } else {
                voiceControl.deactivate();
            }
        });
    }
}

// Handle gesture control
function setupGestureControl() {
    if (typeof GestureRecognizer !== 'undefined') {
        const gestureRecognizer = new GestureRecognizer();
        const videoElement = document.querySelector('#camera-feed');
        
        // Process frames for gestures
        function processFrame() {
            if (document.querySelector('#gesture-control-enabled').checked) {
                gestureRecognizer.process(videoElement)
                    .then(gesture => {
                        if (gesture) {
                            handleGesture(gesture);
                        }
                    });
            }
            requestAnimationFrame(processFrame);
        }
        
        processFrame();
    }
}

function handleGesture(gesture) {
    // Map gestures to actions
    const gestureActions = {
        'volume_up': () => fetch('/control/volume_up', { method: 'POST' }),
        'volume_down': () => fetch('/control/volume_down', { method: 'POST' }),
        'zoom_in': () => fetch('/control/zoom_in', { method: 'POST' }),
        'zoom_out': () => fetch('/control/zoom_out', { method: 'POST' })
    };
    
    if (gesture in gestureActions) {
        gestureActions[gesture]();
    }
}

// Initialize controls when page loads
document.addEventListener('DOMContentLoaded', () => {
    setupVoiceControl();
    setupGestureControl();
});