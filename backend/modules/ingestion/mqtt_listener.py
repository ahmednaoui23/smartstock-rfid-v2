"""Adaptateur entrant : reçoit les scans du lecteur RFID (ESP32) via MQTT.

Ce module ne contient aucune logique métier : il décode le message et appelle le cas d'usage.
"""
from typing import Callable, Optional

import paho.mqtt.client as mqtt

from modules.ingestion.service import OperateurRefuse, PayloadInvalide, ResultatScan, Scan, parse_payload
from shared.config import MQTT_BROKER, MQTT_PORT, TOPIC_RAW
from shared.logger import get_logger

log = get_logger("mqtt_listener")


class RFIDMQTTListener:
    def __init__(self, host: str = MQTT_BROKER, port: int = MQTT_PORT):
        self.host, self.port = host, port
        self._handler: Optional[Callable[[Scan], ResultatScan]] = None
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="rfid-backend")
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)

    def set_handler(self, handler: Callable[[Scan], ResultatScan]) -> None:
        self._handler = handler

    def publish(self, topic: str, payload: str) -> None:
        self.client.publish(topic, payload)

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code == 0:
            log.info("Connecté au broker MQTT %s:%s", self.host, self.port)
            client.subscribe(TOPIC_RAW)       # (ré)abonnement à chaque (re)connexion
        else:
            log.error("Connexion MQTT refusée (code %s)", reason_code)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        log.warning("Déconnecté du broker MQTT (code %s) — reconnexion automatique", reason_code)

    def _on_message(self, client, userdata, msg):
        if self._handler is None:
            return
        try:
            scan = parse_payload(msg.payload.decode("utf-8"))
            self._handler(scan)
        except (PayloadInvalide, UnicodeDecodeError) as e:
            log.warning("Scan rejeté : %s", e)
        except OperateurRefuse as e:
            log.warning("Scan refusé : %s", e)
        except Exception:
            log.exception("Erreur lors du traitement du scan")

    def start(self) -> None:
        """Démarre en arrière-plan. Si le broker est absent, retente jusqu'à ce qu'il réponde."""
        self.client.connect_async(self.host, self.port, keepalive=60)
        self.client.loop_start()

    def stop(self) -> None:
        self.client.loop_stop()
        try:
            self.client.disconnect()
        except Exception:
            pass
