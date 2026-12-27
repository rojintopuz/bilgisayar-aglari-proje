"""sensor.py ve collector.py için ortak MQTT bağlantı ayarları (Grup 4)."""

import os
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


def simdi():
    """UTC zaman damgası, mikrosaniye hassasiyetinde."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def istemci_olustur(client_id):
    """MQTT 5 + TLS + kullanıcı adı/parola ile istemci hazırlar (henüz bağlanmaz)."""
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id,
                    protocol=mqtt.MQTTv5)
    c.username_pw_set(os.environ["MQTT_USER"], os.environ["MQTT_PASSWORD"])
    # Broker sertifikası bizim CA ile doğrulanır; doğrulama hiçbir yerde kapatılmaz
    c.tls_set(ca_certs=os.environ.get("MQTT_CA", "/certs/ca.crt"))
    c.reconnect_delay_set(min_delay=1, max_delay=5)
    return c


def baglan(c):
    """Bağlantıyı arka planda başlatır; broker hazır değilse yeniden dener."""
    host = os.environ.get("MQTT_HOST", "broker")
    port = int(os.environ.get("MQTT_PORT", "8883"))
    c.connect_async(host, port, keepalive=30)
    c.loop_start()
