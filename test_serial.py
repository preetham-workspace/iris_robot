import serial
import time

arduino = serial.Serial('/dev/ttyACM0',9600)
time.sleep(2)

while True:
    cmd = input("Enter command: ")
    arduino.write(cmd.encode())
