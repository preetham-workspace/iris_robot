# =========================
# brain/qa_data.py
# =========================

qa_data = [

    # =========================================================
    # CORE
    # =========================================================
    {
        "intent": "identity",
        "category": "core",

        "patterns": [
            "what is your name",
            "who are you",
            "your name",
            "name"
        ],

        "responses": [
            "My name is IRIS, your personal AI robot assistant."
        ]
    },

    {
        "intent": "how_are_you",
        "category": "core",

        "patterns": [
            "how are you",
            "how are you today",
            "are you fine"
        ],

        "responses": [
            "I am running perfectly and ready to help you."
        ]
    },

    {
        "intent": "capabilities",
        "category": "core",

        "patterns": [
            "what can you do",
            "your features",
            "your abilities",
            "features"
        ],

        "responses": [
            "I can talk with you, recognize faces, answer questions, and assist visitors."
        ]
    },

    {
        "intent": "creator",
        "category": "core",

        "patterns": [
            "who created you",
            "who made you",
            "your creators"
        ],

        "responses": [
            "I was created by students from CSE and ECE departments."
        ]
    },

    {
        "intent": "purpose",
        "category": "core",

        "patterns": [
            "what is your purpose",
            "why were you built",
            "what do you do"
        ],

        "responses": [
            "My purpose is to assist students and visitors in the campus."
        ]
    },

    {
        "intent": "greeting",
        "category": "core",

        "patterns": [
            "hello",
            "hi",
            "say hello"
        ],

        "responses": [
            "Hello. Nice to meet you."
        ]
    },

    # =========================================================
    # COLLEGE
    # =========================================================
    {
        "intent": "college_name",
        "category": "college",

        "patterns": [
            "which college is this",
            "college name",
            "name of this college",
            "college",
            "your college"
        ],

        "responses": [
            "This is Ideal Institute of Technology, Kakinada."
        ]
    },

    {
        "intent": "chairman",
        "category": "college",

        "patterns": [
            "who is chairman",
            "chairman name",
            "who is the chairman",
            "chairman",
            "chair men",
            "chair"

        ],

        "responses": [
            "Dr. Paruchuri Krishna Rao is the Chairman."
        ]
    },

    {
        "intent": "president",
        "category": "college",

        "patterns": [
            "who is president",
            "president name",
            "president"
        ],

        "responses": [
            "Dr. N. S. Murthy is the President."
        ]
    },

    {
        "intent": "principal",
        "category": "college",

        "patterns": [
            "who is principal",
            "principal name",
            "principal"
            
        ],

        "responses": [
            "Dr. T. Srikanth is the Principal."
        ]
    },

    {
        "intent": "vice_principal",
        "category": "college",

        "patterns": [
            "who is vice principal",
            "vice principal name",
            "vice principal"
        ],

        "responses": [
            "Dr. Ch. V. V. Satyanarayana Murthy is the Vice Principal."
        ]
    },

    {
        "intent": "cse_hod",
        "category": "college",

        "patterns": [
            "who is computer science and engineering head ",
            "head of cse",
            "computer science head",
            "who leads cse",
            "computer science and engineering",
            "csc",
            "computer science"
        ],

        "responses": [
            "Mr. M. S. R. S. Prasad is the Head of CSE."
        ]
    },

    {
        "intent": "ece_hod",
        "category": "college",

        "patterns": [
            "who is electronic and communication engineering head ",
            "head of ece",
            "electronic and communication engineering head",
            "ece head",
            "who leads ece",
            "electronic and communication engineering"
        ],

        "responses": [
            "Mr. N. Rajesh Babu is the Head of ECE."
        ]
    },

    # =========================================================
    # TEAM
    # =========================================================
    {
        "intent": "team_leads",
        "category": "team",

        "patterns": [
            "who are team leads",
            "team leaders",
            "project leads"
        ],

        "responses": [
            "Karthikeya, Sudheer Nandipati and Anusha are the team leads."
        ]
    },

    {
        "intent": "ui_team",
        "category": "team",

        "patterns": [
            "who developed ui",
            "who made interface",
            "frontend developers"
        ],

        "responses": [
            "Abu Hanief, Kartikeya and Preetham developed the interface."
        ]
    },

    {
        "intent": "movement_designer",
        "category": "team",

        "patterns": [
            "who designed movement",
            "movement system designer"
        ],

        "responses": [
            "Allu Bhuvanalakshmi designed the movement system."
        ]
    },

    # =========================================================
    # HARDWARE
    # =========================================================
    {
        "intent": "processor",
        "category": "hardware",

        "patterns": [
            "what is your processor",
            "your cpu",
            "which processor do you use"
        ],

        "responses": [
            "Raspberry Pi 5 is my main processor."
        ]
    },

    {
        "intent": "microcontroller",
        "category": "hardware",

        "patterns": [
            "what microcontroller do you use",
            "which controller do you use",
            "arduino used"
        ],

        "responses": [
            "I use Arduino Due."
        ]
    },

    {
        "intent": "motors",
        "category": "hardware",

        "patterns": [
            "what motors are used",
            "motor type",
            "which motors do you use"
        ],

        "responses": [
            "I use 12 volt DC geared motors."
        ]
    },

    {
        "intent": "servos",
        "category": "hardware",

        "patterns": [
            "how many servos do you have",
            "servo motors count"
        ],

        "responses": [
            "I have 12 servo motors."
        ]
    },

    {
        "intent": "camera",
        "category": "hardware",

        "patterns": [
            "what camera do you use",
            "camera module",
            "which camera",
            "canda"
        ],

        "responses": [
            "I use Arducam camera module 3."
        ]
    },

    {
        "intent": "battery",
        "category": "hardware",

        "patterns": [
            "what battery do you use",
            "battery type"
        ],

        "responses": [
            "I use a 12 point 8 volt LiFePO4 battery."
        ]
    },

    # =========================================================
    # SOFTWARE
    # =========================================================
    {
        "intent": "os",
        "category": "software",

        "patterns": [
            "what operating system do you use",
            "your os",
            "which os"
        ],

        "responses": [
            "I use Raspberry Pi OS."
        ]
    },

    {
        "intent": "language",
        "category": "software",

        "patterns": [
            "what programming language do you use",
            "which language",
            "python used"
        ],

        "responses": [
            "I use Python 3."
        ]
    },

    {
        "intent": "vosk",
        "category": "software",

        "patterns": [
            "what is vosk",
            "speech recognition used",
            "voice recognition system"
        ],

        "responses": [
            "Vosk is an offline speech recognition engine."
        ]
    },

    {
        "intent": "opencv",
        "category": "software",

        "patterns": [
            "what is opencv",
            "vision system",
            "computer vision library"
        ],

        "responses": [
            "OpenCV is a computer vision library."
        ]
    },

    {
        "intent": "tinyllama",
        "category": "software",

        "patterns": [
            "what is tinyllama",
            "ai model used",
            "language model"
        ],

        "responses": [
            "TinyLlama is a lightweight language model."
        ]
    },

    {
        "intent": "offline",
        "category": "software",

        "patterns": [
            "do you need internet",
            "do you work offline",
            "internet required"
        ],

        "responses": [
            "No. I can work fully offline."
        ]
    },

    # =========================================================
    # FUN
    # =========================================================
    {
        "intent": "joke",
        "category": "fun",

        "patterns": [
            "tell me a joke",
            "say joke",
            "make me laugh"
        ],

        "responses": [
            "Why did the computer get cold? Because it forgot to close its windows."
        ]
    },

    {
        "intent": "fact",
        "category": "fun",

        "patterns": [
            "tell me a fact",
            "fun fact",
            "interesting fact"
        ],

        "responses": [
            "Honey never spoils. Ancient jars of honey are still edible."
        ]
    },

    {
        "intent": "riddle",
        "category": "fun",

        "patterns": [
            "ask me a riddle",
            "tell riddle"
        ],

        "responses": [
            "I speak without a mouth and hear without ears. What am I? An echo."
        ]
    },

    # =========================================================
    # STATUS
    # =========================================================
    {
        "intent": "working",
        "category": "status",

        "patterns": [
            "are you working",
            "are you functioning",
            "system status"
        ],

        "responses": [
            "Yes. All systems are running normally."
        ]
    },

    {
        "intent": "battery_status",
        "category": "status",

        "patterns": [
            "what is battery level",
            "battery status"
        ],

        "responses": [
            "I am running on rechargeable battery power."
        ]
    },

    {
        "intent": "ready",
        "category": "status",

        "patterns": [
            "are you ready",
            "ready to help"
        ],

        "responses": [
            "Yes. I am always ready to help."
        ]
    }
]