import paho.mqtt.client as mqtt
import json
import time
import random
import math

BROKER_HOST = "localhost"
BROKER_PORT = 1883
TOPIC       = "fog/sensor/env"
DEVICE_ID   = "sensor_01"
INTERVAL    = 5

def read_sensor(t):
    base_temp = 22 + 4 * math.sin(2 * math.pi * t / 200)
    base_hum  = 55 + 8 * math.sin(2 * math.pi * t / 300 + 1)
    temperature = round(base_temp + random.gauss(0, 0.3), 2)
    humidity    = round(base_hum  + random.gauss(0, 0.5), 2)
    if random.random() < 0.02:
        temperature += random.choice([-8, 10, 12])
        humidity    += random.choice([-20, 25, 30])
        print(f"  ⚠️  ANOMALIE injectée : temp={temperature}, hum={humidity}")
    return round(temperature, 2), round(humidity, 2)

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"✅ Capteur connecté au broker MQTT")
    else:
        print(f"❌ Erreur connexion MQTT, code: {rc}")

def main():
    client = mqtt.Client(client_id=DEVICE_ID)
    client.on_connect = on_connect
    client.username_pw_set("fog_user", "FogAI@2026")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    client.loop_start()
    t = 0
    try:
        while True:
            temp, hum = read_sensor(t)
            payload = {
                "device_id"  : DEVICE_ID,
                "timestamp"  : time.time(),
                "temperature": temp,
                "humidity"   : hum
            }
            client.publish(TOPIC, json.dumps(payload))
            print(f"  📤 Envoyé → temp={temp}°C | hum={hum}%")
            t += 1
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\n🛑 Capteur arrêté.")
        client.loop_stop()

if __name__ == "__main__":
    main()
    