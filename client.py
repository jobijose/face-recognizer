# Importing Libraries
import cv2 as cv
import paho.mqtt.client as mqtt
import base64
import os
import time

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
# Topic on which frame will be published
MQTT_SEND = "devices/ip_stream"
# Object to capture the frames
cap = cv.VideoCapture(0)
# Phao-MQTT Clinet
client = mqtt.Client()
# Establishing Connection with the Broker
if MQTT_USERNAME:
    client.username_pw_set(username=MQTT_USERNAME, password=MQTT_PASSWORD)
if MQTT_TLS:
    client.tls_set()
client.connect(MQTT_BROKER, MQTT_PORT)
try:
 while True:
  start = time.time()
  # Read Frame
  _, frame = cap.read()
  # Encoding the Frame
  _, buffer = cv.imencode('.jpg', frame)
  # Converting into encoded bytes
  jpg_as_text = base64.b64encode(buffer)
  # Publishig the Frame on the Topic home/server
  client.publish(MQTT_SEND, jpg_as_text)
  end = time.time()
  t = end - start
  fps = 1/t
  print(fps)
except:
 cap.release()
 client.disconnect()