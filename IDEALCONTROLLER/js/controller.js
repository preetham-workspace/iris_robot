function sendCommand(url) {
    console.log("➡️ Sending request to:", url)

    fetch(url, {
        method: "POST"
    })
    .then(res => res.json())
    .then(data => console.log("✅ Response:", data))
    .catch(err => console.error("❌ Error:", err))
}

// MOVEMENT
function forward() { sendCommand("/move/forward") }
function backward() { sendCommand("/move/backward") }
function left() { sendCommand("/move/left") }
function right() { sendCommand("/move/right") }
function stop() { sendCommand("/move/stop") }

// ROTATION
function rotateLeft() { sendCommand("/move/rotate_left") }
function rotateRight() { sendCommand("/move/rotate_right") }

// AUTO
function autoStart() { sendCommand("/auto/start") }
function autoStop() { sendCommand("/auto/stop") }

// SPEED
function speedUp() { sendCommand("/speed/up") }
function speedDown() { sendCommand("/speed/down") }

// PID
function togglePID() { sendCommand("/pid/toggle") }