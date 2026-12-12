# IDEAL CONTROLLER - Backend Setup Guide

## Overview
This Flask backend runs on your Raspberry Pi 5 and provides REST APIs for controlling the robot hardware.

## Installation on Raspberry Pi

### 1. Install Python & Dependencies
```bash
# SSH into your Raspberry Pi
ssh pi@raspberrypi.local

# Update system
sudo apt-get update && sudo apt-get upgrade

# Install Python and pip
sudo apt-get install python3 python3-pip

# Navigate to backend folder
cd /home/pi/IDEAL\ CONTROLLER/backend

# Install Python dependencies
pip3 install -r requirements.txt
```

### 2. Configure GPIO Pins
Edit `app.py` and update the `GPIO_CONFIG` dictionary with your actual pin numbers:

```python
GPIO_CONFIG = {
    'base_forward': 17,      # Your motor forward pin
    'base_backward': 27,     # Your motor backward pin
    # ... etc
}
```

### 3. Run the Backend Server
```bash
python3 app.py
```

The server will start on `http://0.0.0.0:5000`

## Frontend Integration

The JavaScript functions have been updated to call the backend APIs instead of just showing alerts.

### Update Frontend to Use Backend

Update `js/main.js` to include the API calls. Example:

```javascript
const API_BASE = 'http://raspberrypi.local:5000/api';
// or use: 'http://192.168.x.x:5000/api' with your Pi's IP

function baseFront() {
    fetch(`${API_BASE}/base/forward`, { method: 'POST' })
        .then(r => r.json())
        .then(data => console.log('Forward:', data))
        .catch(e => console.error('Error:', e));
}
```

## Available Endpoints

### Base Control
- `POST /api/base/forward` - Move forward
- `POST /api/base/backward` - Move backward
- `POST /api/base/left` - Move left
- `POST /api/base/right` - Move right
- `POST /api/base/stop` - Stop all base movement

### Rotation
- `POST /api/base/rotate/left` - Rotate counter-clockwise
- `POST /api/base/rotate/right` - Rotate clockwise

### Head Control
- `POST /api/head/up` - Head up
- `POST /api/head/down` - Head down
- `POST /api/head/left` - Head left
- `POST /api/head/right` - Head right
- `POST /api/head/center` - Center head

### Hand Control
- `POST /api/hand/left` - Send angle (0-180)
- `POST /api/hand/right` - Send angle (0-180)

### Status
- `GET /api/health` - Check backend status
- `GET /api/status` - Get robot status

## Hardware Setup Tips

### Motor Control (GPIO)
Connect motors with L298N motor driver:
- Motor A: IN1 (GPIO17), IN2 (GPIO27)
- Motor B: IN3 (GPIO22), IN4 (GPIO23)

### Servo Control (PWM)
For servo motors, use PWM-capable pins:
```python
# Install pigpio for better PWM control
sudo apt-get install pigpio python3-pigpio
```

Then use PWM in app.py:
```python
import pigpio

pi = pigpio.pi()
pi.set_servo_pulsewidth(pin, angle)
```

### Sensors
GPIO pins for sensors (ultrasonic, IR, etc.) can be added similarly.

## Troubleshooting

### "Module RPi.GPIO not found"
- Running on non-Pi machine: Backend works in mock mode
- On Raspberry Pi: Install with `sudo pip3 install RPi.GPIO`

### Port Already in Use
```bash
# Find and kill process on port 5000
sudo lsof -i :5000
sudo kill -9 <PID>
```

### Permission Denied for GPIO
```bash
# Add current user to gpio group
sudo usermod -a -G gpio pi
# Logout and login again
```

## Running as Service (Systemd)

Create `/etc/systemd/system/robot-backend.service`:

```ini
[Unit]
Description=IDEAL Robot Backend
After=network.target

[Service]
ExecStart=/usr/bin/python3 /home/pi/IDEAL\ CONTROLLER/backend/app.py
WorkingDirectory=/home/pi/IDEAL\ CONTROLLER/backend
StandardOutput=journal
User=pi

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable robot-backend.service
sudo systemctl start robot-backend.service
sudo systemctl status robot-backend.service
```

## Next Steps

1. Configure GPIO pins in `app.py` for your hardware
2. Update `js/main.js` in frontend to call backend APIs
3. Test endpoints with curl:
   ```bash
   curl -X POST http://localhost:5000/api/base/forward
   ```
4. Connect frontend to Raspberry Pi IP address
