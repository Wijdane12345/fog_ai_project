import paho.mqtt.client as mqtt
import json
import time
import joblib
import numpy as np
import sqlite3
import os
from datetime import datetime
from collections import deque

BROKER_HOST       = "localhost"
BROKER_PORT       = 1883
TOPIC_SENSOR      = "fog/sensor/env"
TOPIC_ALERT       = "fog/alerts"
MODEL_PATH        = "model/isolation_forest.pkl"
SCALER_PATH       = "model/scaler.pkl"
DB_PATH           = "data/fog_data.db"
ANOMALY_THRESHOLD = -0.1

print("🤖 Chargement du modèle AI...")
model  = joblib.load(MODEL_PATH)
scaler = joblib.load(SCALER_PATH)
print("✅ Modèle chargé.")

os.makedirs("data", exist_ok=True)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id   TEXT,
            timestamp   REAL,
            temperature REAL,
            humidity    REAL,
            is_anomaly  INTEGER,
            ai_score    REAL
        )
    """)
    conn.commit()
    conn.close()

def save_reading(device_id, timestamp, temp, hum, is_anomaly, score):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO readings (device_id, timestamp, temperature, humidity, is_anomaly, ai_score)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (device_id, timestamp, temp, hum, int(is_anomaly), score))
    conn.commit()
    conn.close()

alert_cooldown = {}
client_pub = mqtt.Client(client_id="fog_node_pub")

def send_alert(device_id, temp, hum, score):
    now = time.time()
    if now - alert_cooldown.get(device_id, 0) < 60:
        return
    alert_cooldown[device_id] = now
    msg = {
        "type"       : "ANOMALY",
        "device_id"  : device_id,
        "temperature": temp,
        "humidity"   : hum,
        "ai_score"   : round(score, 4),
        "timestamp"  : datetime.now().isoformat(),
        "message"    : f"⚠️ Anomalie sur {device_id} : temp={temp}°C, hum={hum}%"
    }
    client_pub.publish(TOPIC_ALERT, json.dumps(msg))
    print(f"\n  🚨 ALERTE : {msg['message']} | score={score:.4f}\n")

windows = {}

def get_smoothed(device_id, temp, hum, window_size=5):
    if device_id not in windows:
        windows[device_id] = deque(maxlen=window_size)
    windows[device_id].append((temp, hum))
    arr = np.array(windows[device_id])
    return arr[:, 0].mean(), arr[:, 1].mean()

def run_inference(device_id, temp, hum):
    temp_s, hum_s = get_smoothed(device_id, temp, hum)
    X = scaler.transform([[temp_s, hum_s]])
    prediction = model.predict(X)[0]
    score      = model.score_samples(X)[0]
    is_anomaly = (prediction == -1) or (score < ANOMALY_THRESHOLD)
    return is_anomaly, score

msg_count  = 0
anom_count = 0
start_time = time.time()

def on_message(client, userdata, msg):
    global msg_count, anom_count
    try:
        data      = json.loads(msg.payload.decode())
        device_id = data["device_id"]
        timestamp = data["timestamp"]
        temp      = float(data["temperature"])
        hum       = float(data["humidity"])
        msg_count += 1

        is_anomaly, score = run_inference(device_id, temp, hum)
        save_reading(device_id, timestamp, temp, hum, is_anomaly, score)

        status = "🚨 ANOMALIE" if is_anomaly else "✅ Normal  "
        uptime = int(time.time() - start_time)
        print(f"[{uptime:5d}s | #{msg_count:4d}] {status} | temp={temp:5.1f}°C | hum={hum:4.1f}% | score={score:.3f}")

        if is_anomaly:
            anom_count += 1
            send_alert(device_id, temp, hum, score)

    except Exception as e:
        print(f"  ❌ Erreur : {e}")

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        client.subscribe(TOPIC_SENSOR)
        print(f"✅ Fog node connecté → écoute sur '{TOPIC_SENSOR}'")

if __name__ == "__main__":
    init_db()
    client_pub.connect(BROKER_HOST, BROKER_PORT)
    print("✅ client_pub connecté")  # ← ajoute cette ligne
    client_pub.loop_start()
    

    client = mqtt.Client(client_id="fog_node_main")
    client.on_connect = on_connect
    client.on_message = on_message
# client.username_pw_set("fog_user", "FogAI@2026")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    print("✅ client.connect() appelé") 
    print("=" * 60)
    print("  🌫️  FOG NODE DÉMARRÉ")
    print("=" * 60)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print(f"\n📊 Messages: {msg_count} | Anomalies: {anom_count}")
        print("🛑 Fog node arrêté.")