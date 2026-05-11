import paho.mqtt.client as mqtt
import json
import sqlite3
from datetime import datetime
from collections import defaultdict

BROKER_HOST  = "localhost"
BROKER_PORT  = 1883
TOPIC_ALERTS = "fog/alerts"
DB_PATH      = "cloud_data.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id   TEXT,
            temperature REAL,
            humidity    REAL,
            ai_score    REAL,
            message     TEXT,
            received_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def save_alert(data):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO alerts (device_id, temperature, humidity, ai_score, message)
        VALUES (?, ?, ?, ?, ?)
    """, (
        data.get("device_id"),
        data.get("temperature"),
        data.get("humidity"),
        data.get("ai_score"),
        data.get("message")
    ))
    conn.commit()
    conn.close()

device_stats = defaultdict(lambda: {"alerts": 0, "last_alert": None})

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        now  = datetime.now().strftime("%H:%M:%S")
        device_id = data.get("device_id", "unknown")
        device_stats[device_id]["alerts"] += 1
        device_stats[device_id]["last_alert"] = now
        save_alert(data)
        print(f"\n [{now}] ALERTE RECUE")
        print(f"    Device      : {device_id}")
        print(f"    Temperature : {data.get('temperature')}C")
        print(f"    Humidite    : {data.get('humidity')}%")
        print(f"    Score AI    : {data.get('ai_score')}")
        print(f"    Total alertes : {device_stats[device_id]['alerts']}")
        print(f"    Enregistre OK")
    except Exception as e:
        print(f"Erreur : {e}")

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        client.subscribe(TOPIC_ALERTS)
        print(f"Cloud connecte sur '{TOPIC_ALERTS}'")

if __name__ == "__main__":
    init_db()
    client = mqtt.Client(client_id="cloud_receiver")
    client.on_connect = on_connect
    client.on_message = on_message
    client.username_pw_set("fog_user", "FogAI@2026")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    print("=" * 50)
    print("  SERVICE CLOUD DEMARRE")
    print("=" * 50)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nResume alertes :")
        for dev, stats in device_stats.items():
            print(f"   {dev} : {stats['alerts']} alertes")
        print("Cloud arrete.")
           