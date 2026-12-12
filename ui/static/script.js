const questionEl = document.getElementById("question")
const answerEl = document.getElementById("answer")
const userRow = document.getElementById("userRow")
const robotRow = document.getElementById("robotRow")
const statusBadge = document.getElementById("statusBadge")
const face = document.getElementById("face")
const mouth = document.querySelector(".mouth")

const ENABLE_BROWSER_TTS =
    new URLSearchParams(window.location.search).get("browser_tts") === "1"

let lastAnswer = ""
let lastSpeakId = 0
let lastMode = ""
let wasStreaming = false
let blinkTimer = null
let typeTimer = null

let isSpeaking = false

// ================= BLINK =================
function blinkEyes() {
    if (lastMode === "sleep") return
    const eyes = document.querySelectorAll(".eye")
    eyes.forEach(eye => eye.classList.add("blink"))

    setTimeout(() => {
        eyes.forEach(eye => eye.classList.remove("blink"))
    }, 150)
}

function startBlinking() {
    if (blinkTimer) return

    blinkTimer = setInterval(() => {
        blinkEyes()
    }, Math.random() * 3000 + 2500)
}

// ================= SPEAK =================
function startSpeaking() {
    mouth.classList.add("speaking")
}

function stopSpeaking() {
    mouth.classList.remove("speaking")
}

// ================= BROWSER TTS (OPT-IN) =================
function speakText(text) {
    if (!ENABLE_BROWSER_TTS || !text || isSpeaking) return
    if (!("speechSynthesis" in window)) return

    const speech = new SpeechSynthesisUtterance(text)
    speech.lang = /[\u0C00-\u0C7F]/.test(text) ? "te-IN" : "en-US"

    isSpeaking = true
    startSpeaking()

    speech.onend = () => {
        isSpeaking = false
        stopSpeaking()
    }

    speech.onerror = () => {
        isSpeaking = false
        stopSpeaking()
    }

    window.speechSynthesis.speak(speech)
}

// ================= TYPE =================
function typeText(text) {
    if (typeTimer) clearInterval(typeTimer)
    answerEl.textContent = ""
    const units = typeof Intl !== "undefined" && Intl.Segmenter
        ? Array.from(new Intl.Segmenter(undefined, { granularity: "grapheme" }).segment(text), s => s.segment)
        : Array.from(text)
    let i = 0

    typeTimer = setInterval(() => {
        if (i < units.length) {
            answerEl.textContent += units[i]
            i++
        } else {
            clearInterval(typeTimer)
            typeTimer = null
        }
    }, 20)
}

// ================= MODE =================
function handleMode(mode) {
    if (mode === lastMode) return
    lastMode = mode

    face.className = `mode-${mode}`

    switch (mode) {
        case "listening":
            statusBadge.textContent = "LISTENING..."
            statusBadge.style.borderColor = "#38bdf8"
            statusBadge.style.color = "#38bdf8"
            if (!isSpeaking) stopSpeaking()
            break

        case "thinking":
            statusBadge.textContent = "THINKING..."
            statusBadge.style.borderColor = "#a78bfa"
            statusBadge.style.color = "#d8b4fe"
            if (!isSpeaking) stopSpeaking()
            break

        case "speaking":
            statusBadge.textContent = "SPEAKING"
            statusBadge.style.borderColor = "#34d399"
            statusBadge.style.color = "#4ade80"
            startSpeaking()
            break

        case "sleep":
            statusBadge.textContent = 'SLEEP — Say "Hey Iris"'
            statusBadge.style.borderColor = "rgba(148, 163, 184, 0.35)"
            statusBadge.style.color = "#cbd5e1"
            stopSpeaking()
            break
    }
}

// ================= UI LOOP =================
async function updateUI() {
    try {
        const res = await fetch("/state", { cache: "no-store" })
        const data = await res.json()

        startBlinking()

        if (data.mode) handleMode(data.mode)
        if (data.question !== undefined) {
            questionEl.textContent = data.question
            userRow.classList.toggle("hidden", !data.question)
        }

        const newSpeak = data.speak_id && data.speak_id !== lastSpeakId
        const newAnswer = data.answer && data.answer !== lastAnswer

        if (data.streaming && data.answer) {
            if (typeTimer) {
                clearInterval(typeTimer)
                typeTimer = null
            }
            robotRow.classList.remove("hidden")
            answerEl.textContent = data.answer
            lastAnswer = data.answer
            wasStreaming = true
            startSpeaking()
        } else if (data.answer && (newSpeak || newAnswer)) {
            robotRow.classList.remove("hidden")
            if (wasStreaming) {
                if (typeTimer) {
                    clearInterval(typeTimer)
                    typeTimer = null
                }
                answerEl.textContent = data.answer
                wasStreaming = false
            } else {
                typeText(data.answer)
            }
            lastAnswer = data.answer
            if (data.speak_id) lastSpeakId = data.speak_id
            speakText(data.answer)
        } else if (data.answer === "") {
            wasStreaming = false
            if (typeTimer) {
                clearInterval(typeTimer)
                typeTimer = null
            }
            if (data.mode === "sleep") {
                robotRow.classList.remove("hidden")
                answerEl.textContent = 'Say "Hey Iris" to wake me up.'
            } else if (data.mode === "listening") {
                robotRow.classList.remove("hidden")
                answerEl.textContent = "Listening..."
            } else if (data.mode === "thinking") {
                robotRow.classList.remove("hidden")
                answerEl.textContent = "Thinking..."
            } else {
                answerEl.textContent = ""
                robotRow.classList.add("hidden")
            }
            lastAnswer = ""
        }
    } catch (err) {
        console.log("UI error:", err)
    }
}

// ================= MOBILE UNLOCK =================
document.body.addEventListener("click", () => {
    if ("speechSynthesis" in window) {
        window.speechSynthesis.resume()
    }
})

// ================= FULLSCREEN =================
const fsBtn = document.getElementById("fullscreenBtn")

fsBtn.addEventListener("click", () => {
    if (!document.fullscreenElement) {
        if (document.documentElement.requestFullscreen) {
            document.documentElement.requestFullscreen()
        } else if (document.documentElement.webkitRequestFullscreen) {
            document.documentElement.webkitRequestFullscreen()
        }
    } else {
        if (document.exitFullscreen) {
            document.exitFullscreen()
        } else if (document.webkitExitFullscreen) {
            document.webkitExitFullscreen()
        }
    }
})

startBlinking()
setInterval(updateUI, 250)
updateUI()
