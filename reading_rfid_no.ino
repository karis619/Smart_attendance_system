#include <MFRC522v2.h>
#include <MFRC522DriverSPI.h>
#include <MFRC522DriverPinSimple.h>

/*SDA (SS)	D2	
RST	D1	GPIO 5	
SCK	D5	
MOSI	D7	
MISO	D6 

SDA (SS)	GPIO 5
RST	GPIO 4 
SCK	GPIO 18	
MOSI	GPIO 23	
MISO	GPIO 19

SDA (SS)	Pin 10
RST	Pin 9	
SCK	Pin 13
MOSI	Pin 11	
MISO	Pin 12 */

#include <MFRC522v2.h>
#include <MFRC522DriverSPI.h>
#include <MFRC522DriverPinSimple.h>

#define SS_PIN D2


#define GREEN_LED_PIN D3
#define RED_LED_PIN   D0
#define BUZZER_PIN    D8

MFRC522DriverPinSimple ss_pin(SS_PIN);
MFRC522DriverSPI driver{ss_pin};
MFRC522 mfrc522{driver};

void beepAccept() {
  digitalWrite(GREEN_LED_PIN, HIGH);
  digitalWrite(RED_LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, HIGH);
  delay(140);
  digitalWrite(BUZZER_PIN, LOW);
  delay(460);
  digitalWrite(GREEN_LED_PIN, LOW);
}

void beepDecline() {
  digitalWrite(RED_LED_PIN, HIGH);
  digitalWrite(GREEN_LED_PIN, LOW);
  for (int i = 0; i < 2; i++) {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(90);
    digitalWrite(BUZZER_PIN, LOW);
    delay(90);
  }
  delay(420);
  digitalWrite(RED_LED_PIN, LOW);
}

void beepAlreadyDone() {
  digitalWrite(RED_LED_PIN, HIGH);
  digitalWrite(GREEN_LED_PIN, LOW);
  for (int i = 0; i < 2; i++) {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(200);
    digitalWrite(BUZZER_PIN, LOW);
    delay(150);
  }
  delay(250);
  digitalWrite(RED_LED_PIN, LOW);
}

void applyFeedbackCmd(const String& cmd) {
  if (cmd == "ALLOW") {
    beepAccept();
  } else if (cmd == "DENY") {
    beepDecline();
  } else if (cmd == "DONE") {
    beepAlreadyDone();
  }
}

void setup() {
  Serial.begin(115200);
  delay(200);

  pinMode(GREEN_LED_PIN, OUTPUT);
  pinMode(RED_LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  digitalWrite(GREEN_LED_PIN, LOW);
  digitalWrite(RED_LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);

  mfrc522.PCD_Init();
  Serial.println("READY");
}

void loop() {
  if (!mfrc522.PICC_IsNewCardPresent() || !mfrc522.PICC_ReadCardSerial()) {
    yield();
    return;
  }

  String uid = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    if (mfrc522.uid.uidByte[i] < 0x10) {
      uid += "0";
    }
    uid += String(mfrc522.uid.uidByte[i], HEX);
    if (i < mfrc522.uid.size - 1) {
      uid += " ";
    }
  }
  uid.toUpperCase();

  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();

  // Clear any leftover bytes in serial buffer before sending UID
  while (Serial.available() > 0) {
    Serial.read();
  }

  Serial.print("UID:");
  Serial.println(uid);

  // Wait up to 1500 ms for Python to send ALLOW, DENY, or DONE
  unsigned long startWait = millis();
  String reply = "";
  while (millis() - startWait < 1500) {
    if (Serial.available() > 0) {
      char c = Serial.read();
      if (c == '\n') {
        reply.trim();
        if (reply.length() > 0) {
          break;
        }
      } else if (c != '\r') {
        reply += c;
      }
    }
    yield();
  }

  if (reply.length() > 0) {
    applyFeedbackCmd(reply);
  }

  delay(800);
}