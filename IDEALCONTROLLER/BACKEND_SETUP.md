# IDEAL CONTROLLER - Backend Setup & Deployment Guide

## What's Been Created

1. **Backend Server** (`backend/app.py`)
   - Flask REST API for controlling the robot
   - GPIO integration for Raspberry Pi hardware
   - Runs on port 5000

2. **Frontend API Integration** (`js/backend-api.js`)
   - Replaces mock alerts with real API calls
   - Handles communication with backend
   - Automatic health check on page load

3. **Dependencies** (`backend/requirements.txt`)
   - Flask 2.3.3
   - flask-cors (for cross-origin requests)
   - RPi.GPIO (for Raspberry Pi GPIO control)

---

## Installation & Setup

### Step 1: On Your Development PC (Windows)

#### Install Python & Dependencies
```bash
# Open Command Prompt in the backend folder
cd "c:\Users\DELL\Desktop\IDEAL CONTROLLER\backend"

# Create virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate

# Install dependencies (without RPi.GPIO for now)
pip install Flask==2.3.3 flask-cors==4.0.0
```

#### Run Backend Locally
```bash
python app.py
```

You should see:
```
 * Running on http://127.0.0.1:5000
```

#### Update Frontend API Endpoint
Edit `js/backend-api.js` and set:
```javascript
const API_BASE = 'http://localhost:5000/api';
```

#### Test in Browser
1. Open `http://127.0.0.1:5500/html/manual.html` (your frontend)
2. Click any control button
3. Check browser console (F12) for API calls
4. Check backend console for "Command: /base/forward" messages

---

### Step 2: On Raspberry Pi 5

#### SSH into Your Pi
```bash
ssh pi@raspberrypi.local
# or use the IP: ssh pi@192.168.1.100
```

#### Navigate to Project Directory
```bash
# Copy backend folder to your Pi first (from your PC)
# Option 1: Using SCP
scp -r "c:\Users\DELL\Desktop\IDEAL CONTROLLER\backend" pi@raspberrypi.local:/home/pi/

# Option 2: Clone from GitHub (if you have a repo)
# Or upload manually via SFTP
```

#### Install Dependencies
```bash
cd /home/pi/backend

# Update package list
sudo apt-get update && sudo apt-get upgrade -y

# Install Python3 pip (if not already installed)
sudo apt-get install python3-pip -y

# Install Python dependencies
pip3 install -r requirements.txt

# Install pigpio for better PWM servo control (optional)
sudo apt-get install pigpio python3-pigpio -y
```

#### Configure GPIO Pins
Edit `app.py` and update the `GPIO_CONFIG` dictionary with your actual pin numbers.

Example for a simple 2-motor robot:
```python
GPIO_CONFIG = {
    'base_forward': 17,      # Motor A Forward
    'base_backward': 27,     # Motor A Backward
    'base_left': 22,         # Motor B Forward (turning left)
    'base_right': 23,        # Motor B Backward (turning right)
    'head_up': 24,
    'head_down': 25,
    'head_left': 26,
    'head_right': 16,
    'left_hand': 12,
    'right_hand': 13,
    'left_rotation': 19,
    'right_rotation': 20,
}
```

#### Run Backend Server
```bash
# Test run first
python3 app.py

# You should see:
# GPIO initialized on Raspberry Pi
#  * Running on http://0.0.0.0:5000
```

#### Get Your Pi's IP Address
```bash
hostname -I
# Output example: 192.168.1.100
```

---

### Step 3: Update Frontend to Point to Raspberry Pi

Edit `js/backend-api.js` on your **PC** and change:

```javascript
// From:
const API_BASE = 'http://localhost:5000/api';

// To (use your Pi's actual IP):
const API_BASE = 'http://192.168.1.100:5000/api';

// Or if your Pi's hostname is set properly:
const API_BASE = 'http://raspberrypi.local:5000/api';
```

Then open `http://127.0.0.1:5500/html/manual.html` and test the controls.

---

## Running Backend as a Service

So the backend starts automatically on boot:

### Create Service File
```bash
sudo nano /etc/systemd/system/robot-backend.service
```

Paste this content:
```ini
[Unit]
Description=IDEAL Robot Backend
After=network.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 /home/pi/backend/app.py
WorkingDirectory=/home/pi/backend
StandardOutput=journal
StandardError=journal
User=pi
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Save with `Ctrl+X`, `Y`, `Enter`.

### Enable & Start Service
```bash
# Enable to start on boot
sudo systemctl enable robot-backend.service

# Start the service now
sudo systemctl start robot-backend.service

# Check status
sudo systemctl status robot-backend.service

# View logs
sudo journalctl -u robot-backend.service -f
```

---

## Hardware Wiring Guide

### Motor Control (L298N Driver)
```
Raspberry Pi GPIO          L298N Driver
17 (BOARD 11)          --> IN1
27 (BOARD 13)          --> IN2
22 (BOARD 15)          --> IN3
23 (BOARD 16)          --> IN4

GND (BOARD 6)          --> GND
5V or 3.3V (BOARD 2)   --> +5V/+3.3V

Motor A                --> OUT1, OUT2
Motor B                --> OUT3, OUT4
```

### Servo Control (PWM)
```
Servo Signal           --> GPIO12 (PWM capable)
Servo GND              --> GND
Servo Power (5V)       --> 5V Power Supply
```

### Sensors
- Ultrasonic: Trig -> GPIO24, Echo -> GPIO25
- IR Sensors: GPIO26, GPIO16, etc.

---

## Troubleshooting

### "Connection refused" Error
- Backend not running: `python3 app.py`
- Wrong IP address: Check with `hostname -I`
- Firewall blocking: Check `/etc/ufw/` or disable temporarily

### "Module RPi.GPIO not found"
```bash
pip3 install RPi.GPIO==0.7.0
```

### GPIO Permission Denied
```bash
sudo usermod -a -G gpio pi
# Then logout and login again
```

### Port 5000 Already in Use
```bash
sudo lsof -i :5000
sudo kill -9 <PID>
```

### CORS Errors
- Backend includes `flask-cors`, so cross-origin requests are allowed
- If issues persist, check browser console for exact error

---

## Testing Endpoints with curl

```bash
# Test health check
curl http://192.168.1.100:5000/api/health

# Test base forward
curl -X POST http://192.168.1.100:5000/api/base/forward

# Test with data (servo angle)
curl -X POST http://192.168.1.100:5000/api/hand/left \
  -H "Content-Type: application/json" \
  -d '{"angle": 90}'
```

---

## Next Steps

1. **Hardware Integration**: Update `GPIO_CONFIG` in `app.py` with your actual pins
2. **Test Locally**: Run on Windows first to test API structure
3. **Deploy to Pi**: Copy backend folder to Raspberry Pi
4. **Configure IPs**: Update `js/backend-api.js` with your Pi's IP
5. **Run as Service**: Set up systemd service for auto-startup
6. **Add Advanced Features**:
   - PWM servo control with pigpio
   - Real sensor data reading
   - Autonomous mode logic
   - WebSocket for real-time updates

---

## File Structure
```
IDEAL CONTROLLER/
├── frontend/ (existing)
│   ├── html/
│   ├── css/
│   └── js/
│       ├── main.js (unchanged)
│       └── backend-api.js (NEW - API calls)
│
└── backend/ (NEW)
    ├── app.py (Flask server)
    ├── requirements.txt (Python dependencies)
    └── README.md (quick reference)
```

---

Contact: Configure GPIO pins based on your specific hardware setup.
