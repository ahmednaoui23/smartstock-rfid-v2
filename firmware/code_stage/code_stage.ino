#include <SPI.h>
#include <MFRC522.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include "secrets.h"   // WIFI_SSID, WIFI_PASSWORD, MQTT_BROKER (copier secrets.h.example)

// ---- WiFi ----

// ---- MQTT ----
const int MQTT_PORT = 1883;
const char* MQTT_TOPIC = "rfid/scan/raw";
const char* MQTT_CLIENT_ID = "esp32-rfid-stock";

// ---- RC522 ----
#define SDA_PIN 5
#define RST_PIN 16
#define SCK_PIN 6
#define MISO_PIN 15
#define MOSI_PIN 7

// ---- Buzzer ----
#define BUZZER_PIN 8

MFRC522 mfrc522(SDA_PIN, RST_PIN);
WiFiClient espClient;
PubSubClient mqttClient(espClient);

void connectWiFi() {
  Serial.print("Connexion au WiFi");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("WiFi connecte. IP ESP32 : ");
  Serial.println(WiFi.localIP());
}

void connectMQTT() {
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  while (!mqttClient.connected()) {
    Serial.print("Connexion au broker MQTT...");
    if (mqttClient.connect(MQTT_CLIENT_ID)) {
      Serial.println(" connecte !");
    } else {
      Serial.print(" echec, code erreur : ");
      Serial.print(mqttClient.state());
      Serial.println(" - nouvelle tentative dans 2s");
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);

  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  SPI.begin(SCK_PIN, MISO_PIN, MOSI_PIN, SDA_PIN);
  mfrc522.PCD_Init();
  delay(100);

  Serial.println("===========================");
  Serial.println("Demarrage systeme RFID Stock");
  Serial.println("===========================");

  byte version = mfrc522.PCD_ReadRegister(MFRC522::VersionReg);
  Serial.print("Version du chip RC522 : 0x");
  Serial.println(version, HEX);

  if (version == 0x00 || version == 0xFF) {
    Serial.println("ERREUR : RC522 non detecte !");
  } else {
    Serial.println("RC522 detecte correctement.");
  }

  connectWiFi();
  connectMQTT();
}

void loop() {

  // Reconnexion automatique si la connexion MQTT tombe
  if (!mqttClient.connected()) {
    connectMQTT();
  }
  mqttClient.loop();

  if (!mfrc522.PICC_IsNewCardPresent())
    return;

  if (!mfrc522.PICC_ReadCardSerial())
    return;

  // Construction de l'UID en string (format "56C8F005")
  String uidString = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    if (mfrc522.uid.uidByte[i] < 0x10)
      uidString += "0";
    uidString += String(mfrc522.uid.uidByte[i], HEX);
  }
  uidString.toUpperCase();

  Serial.print("Tag detecte ! UID : ");
  Serial.println(uidString);

  // Publication MQTT
  bool success = mqttClient.publish(MQTT_TOPIC, uidString.c_str());
  if (success) {
    Serial.println("UID publie sur MQTT avec succes.");
  } else {
    Serial.println("ERREUR : echec de publication MQTT.");
  }

  // Bip court de confirmation
  tone(BUZZER_PIN, 2000, 150);
  delay(150);

  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();
}