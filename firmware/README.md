# Firmware ESP32 + RC522

1. Arduino IDE : installer les bibliothèques **MFRC522** et **PubSubClient**.
2. Copier `code_stage/secrets.h.example` en `code_stage/secrets.h` et renseigner le WiFi et l'IP du broker MQTT.
   `secrets.h` est ignoré par Git : ne le publiez jamais.
3. Téléverser `code_stage/code_stage.ino`.

Le lecteur publie l'UID du tag (8 caractères hexadécimaux, ex. `56C8F005`) sur le topic `rfid/scan/raw`.
Le backend accepte aussi le format `UID:MODE:operateur:entrepot` (voir le README principal).
