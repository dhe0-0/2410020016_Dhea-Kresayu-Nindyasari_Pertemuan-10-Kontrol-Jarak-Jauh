import random
import threading
import time

import paho.mqtt.client as mqtt

# ================= KONFIGURASI MQTT =================
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_CLIENT_ID = "PythonDevice-2410020016"

TOPIC_SUHU = "iot/2410020016/sensor/suhu"
TOPIC_RELAY = "iot/2410020016/aktuator/relay"
TOPIC_PWM = "iot/2410020016/aktuator/pwm"
TOPIC_STATUS = "iot/2410020016/status/relay"
TOPIC_STATUS_PWM = "iot/2410020016/status/pwm"

INTERVAL_PUBLISH = 3  # kirim suhu setiap 3 detik

# ================= STATUS SIMULASI =================
relay_state = "OFF"
pwm_value = 0


def on_connect(client, userdata, flags, rc):
    """Dipanggil ketika perangkat berhasil terhubung ke broker MQTT."""
    if rc == 0:
        print("[MQTT] Terhubung ke broker.")
        client.subscribe([(TOPIC_RELAY, 0), (TOPIC_PWM, 0)])
        print(f"[MQTT] Subscribe: {TOPIC_RELAY}")
        print(f"[MQTT] Subscribe: {TOPIC_PWM}")
    else:
        print(f"[MQTT] Gagal terhubung. Kode: {rc}")


def on_message(client, userdata, msg):
    """Menerima perintah relay dan PWM dari Node-RED."""
    global relay_state, pwm_value

    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_RELAY:
        if payload.upper() in ("ON", "1", "TRUE"):
            relay_state = "ON"
            print("[SIMULASI] Relay GPIO 26: ON")
        elif payload.upper() in ("OFF", "0", "FALSE"):
            relay_state = "OFF"
            print("[SIMULASI] Relay GPIO 26: OFF")
        else:
            print("[PERINGATAN] Perintah relay tidak dikenal.")
            return

        client.publish(TOPIC_STATUS, relay_state, qos=0)
        print(f"[MQTT] Status dikirim: {TOPIC_STATUS} -> {relay_state}")

    elif msg.topic == TOPIC_PWM:
        try:
            pwm_value = max(0, min(255, int(float(payload))))
            print(f"[SIMULASI] PWM LED GPIO 2: {pwm_value}/255")
            client.publish(TOPIC_STATUS_PWM, str(pwm_value), qos=0)
            print(f"[MQTT] Status dikirim: {TOPIC_STATUS_PWM} -> {pwm_value}")
        except ValueError:
            print("[PERINGATAN] Nilai PWM harus berupa angka 0 sampai 255.")


def baca_suhu():
    """Simulasi pembacaan suhu DHT22; menghasilkan suhu contoh."""
    return round(27.0 + random.uniform(-1.5, 1.5), 2)


def publish_loop(client):
    """Mengirim data suhu setiap tiga detik."""
    while True:
        suhu = baca_suhu()
        client.publish(TOPIC_SUHU, str(suhu), qos=0)
        print(f"[SENSOR] Suhu dikirim: {suhu} °C")
        time.sleep(INTERVAL_PUBLISH)


def main():
    client = mqtt.Client(
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311
    )
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()

    publisher = threading.Thread(
        target=publish_loop,
        args=(client,),
        daemon=True
    )
    publisher.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()