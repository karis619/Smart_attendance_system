
RFID Smart Attendance System

A USB-based RFID attendance and enrollment logger built with a 13.56 MHz MFRC522 reader (MFRC522v2), a microcontroller (ESP8266, ESP32, or Arduino Uno), and a Python PC script.

What It Does

• Serial Communication & Hardware Feedback: Reads RFID card UIDs over USB serial at 115200 baud and triggers Green/Red LED indicators alongside distinct buzzer patterns (ALLOW / DENY).
• Interactive Card Enrollment: Automatically prompts to register unrecognized cards into users.csv, flags duplicate User_ID numbers to prevent conflicts, and safely returns to scanning mode if enrollment is declined.
• Smart Attendance Tracking: Automatically toggles user status between SIGNED IN and SIGNED OUT with timestamps (date and time) in attendance.csv.
• Excel Report Generation: Syncs logs into an auto-formatted attendance.xlsx spreadsheet after every scan.

Hardware Requirements

• Microcontroller: ESP8266 (NodeMCU), ESP32, or Arduino Uno
• RFID Reader: 13.56 MHz MFRC522 module + compatible RFID cards/keyfobs
• Indicators: 1× Green LED, 1× Red LED (with current-limiting resistors), and 1× Active Buzzer
• Connectivity: Jumper wires, breadboard, and USB data cable

Wiring & Pinout

Warning: Power the MFRC522 module strictly using 3.3V. Connecting VCC to 5V will permanently damage the reader.

MFRC522 Pin	ESP8266 (NodeMCU)	ESP32	Arduino Uno
3.3V
	3V3	3V3	3.3V
GND
	GND	GND	GND
SDA (SS)
	D2 (GPIO4)	GPIO 5	D10
SCK
	D5 (GPIO14)	GPIO 18	D13
MOSI
	D7 (GPIO13)	GPIO 23	D11
MISO
	D6 (GPIO12)	GPIO 19	D12
RST
	D1 (GPIO5)	GPIO 22	D9

• Peripherals: Connect the Green LED, Red LED, and Buzzer to your defined digital output pins and common GND.
