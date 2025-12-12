class GestureController {
    constructor() {
        this.enabled = false;
        this.video = document.getElementById('camera-feed');
        this.canvas = document.createElement('canvas');
        this.ctx = this.canvas.getContext('2d');
        
        // Only enable if authorized
        document.addEventListener('authUpdate', (e) => {
            this.enabled = e.detail.authorized;
        });
    }

    processFrame() {
        if (!this.enabled) return;
        
        this.canvas.width = this.video.videoWidth;
        this.canvas.height = this.video.videoHeight;
        this.ctx.drawImage(this.video, 0, 0);
        
        const imageData = this.ctx.getImageData(0, 0, this.canvas.width, this.canvas.height);
        // Send to gesture recognition API
        fetch('/process_gesture', {
            method: 'POST',
            body: JSON.stringify({image: imageData}),
            headers: {'Content-Type': 'application/json'}
        })
        .then(response => response.json())
        .then(data => {
            if (data.gesture) {
                this.handleGesture(data.gesture);
            }
            requestAnimationFrame(() => this.processFrame());
        });
    }

    handleGesture(gesture) {
        const actions = {
            'volume_up': () => fetch('/control/volume_up', {method: 'POST'}),
            'volume_down': () => fetch('/control/volume_down', {method: 'POST'}),
            'zoom_in': () => fetch('/control/zoom_in', {method: 'POST'}),
            'zoom_out': () => fetch('/control/zoom_out', {method: 'POST'})
        };
        
        if (gesture in actions) {
            actions[gesture]();
        }
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', () => {
    const gestureController = new GestureController();
    gestureController.processFrame();
});