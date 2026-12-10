RFID Smart Attendance System
USB-based RFID attendance and enrollment logger using a 13.56 MHz MFRC522 reader (MFRC522v2), a microcontroller (ESP8266, ESP32, or Arduino Uno), and a Python PC script.

What It Does
Reads card UIDs over serial at 115200 baud and triggers Green/Red LEDs and buzzer patterns (ALLOW / DENY).

Enrolls new cards into users.csv, flags duplicate User_ID numbers, and returns to scanning if declined.

Toggles SIGNED IN and SIGNED OUT with date and time in attendance.csv and updates an auto-fitted attendance.xlsx.

Setup
Wire the MFRC522 to 3.3V, GND, and SPI pins (SS_PIN = D2 on ESP8266, 5 on ESP32, 10 on Uno), plus LEDs and buzzer.

Flash the sketch with MFRC522v2 installed and close the Serial Monitor.

Install dependencies and run the script:

Bash
pip install pyserial openpyxl
