from time import sleep
from voice.speech_to_text import listen
from hand import hand_up, hand_down


def present_bouquet():
    print("🌹 Presenting bouquet")
    hand_up()
    sleep(3)
    hand_down()


def valid_command(text):
    text = text.lower().strip()

    exact_commands = [

        "flowers",
        "offer flowers",
        "give flowers"
    ]

    return text in exact_commands


print("🎤 Bouquet Voice Mode Ready...")

while True:
    try:
        command = listen().lower().strip()

        if not command:
            continue

        print("🗣️ Heard:", command)

        if valid_command(command):
            present_bouquet()
        else:
            print("❌ No valid bouquet command")

    except Exception as e:
        print("Error:", e)
        sleep(1)