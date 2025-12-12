class VoiceController {
    constructor() {
        this.enabled = false;
        this.recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
        
        this.recognition.continuous = true;
        this.recognition.interimResults = false;
        this.recognition.maxAlternatives = 1;
        
        // Voice commands mapping
        this.commands = {
            'increase volume': () => fetch('/control/volume_up', {method: 'POST'}),
            'decrease volume': () => fetch('/control/volume_down', {method: 'POST'}),
            'zoom in': () => fetch('/control/zoom_in', {method: 'POST'}),
            'zoom out': () => fetch('/control/zoom_out', {method: 'POST'}),
            'emergency stop': () => fetch('/emergency_stop', {method: 'POST'})
        };
        
        this.recognition.onresult = (event) => {
            if (!this.enabled) return;
            
            const command = event.results[0][0].transcript.toLowerCase();
            if (command in this.commands) {
                this.commands[command]();
            }
        };
        
        // Enable/disable based on auth
        document.addEventListener('authUpdate', (e) => {
            this.enabled = e.detail.authorized;
            if (this.enabled) {
                this.recognition.start();
            } else {
                this.recognition.stop();
            }
        });
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', () => {
    if ('SpeechRecognition' in window || 'webkitSpeechRecognition' in window) {
        new VoiceController();
    }
});