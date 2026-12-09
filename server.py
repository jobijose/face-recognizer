import os

# Cap decoded image size before cv2 is imported (decompression bombs).
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", str(4096 * 4096))

import base64
import binascii
import cv2 as cv2
import numpy as np
import paho.mqtt.client as mqtt

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
# Frames come from anyone able to publish to the topic; bound their size.
MAX_FRAME_BYTES = int(os.getenv("MAX_FRAME_BYTES", str(7 * 1024 * 1024)))
MQTT_RECEIVE = "devices/ip_stream"

frame = np.zeros((240, 320, 3), np.uint8)


# The callback for when the client receives a CONNACK response from the server.
def on_connect(client, userdata, flags, rc):
    print("Connected with result code "+str(rc))

    # Subscribing in on_connect() means that if we lose the connection and
    # reconnect then subscriptions will be renewed.
    client.subscribe(MQTT_RECEIVE)


# The callback for when a PUBLISH message is received from the server.
def on_message(client, userdata, msg):
    global frame
    if len(msg.payload) > MAX_FRAME_BYTES:
        return
    # Decoding the message
    try:
        img = base64.b64decode(msg.payload, validate=True)
    except (binascii.Error, ValueError):
        return
    # converting into numpy array from buffer
    npimg = np.frombuffer(img, dtype=np.uint8)
    if npimg.size == 0:
        return
    # Decode to Original Frame
    try:
        decoded = cv2.imdecode(npimg, 1)
    except cv2.error:
        return
    if decoded is not None:
        frame = decoded


client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

if MQTT_USERNAME:
    client.username_pw_set(username=MQTT_USERNAME, password=MQTT_PASSWORD)
if MQTT_TLS:
    client.tls_set()
client.connect(MQTT_BROKER, MQTT_PORT)

# Starting thread which will receive the frames
client.loop_start()

# while True:
#     cv2.imshow("hello", frame)
#     if cv2.waitKey(1) & 0xFF == ord('q'):
#         break

# Stop the Thread


face_classifier = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

def detect_bounding_box(vid):
    gray_image = cv2.cvtColor(vid, cv2.COLOR_BGR2GRAY)
    faces = face_classifier.detectMultiScale(gray_image, 1.1, 5, minSize=(40, 40))
    for (x, y, w, h) in faces:
        cv2.rectangle(vid, (x, y), (x + w, y + h), (0, 255, 0), 4)
    return faces

while True:

    video_frame = frame  # read frames from the video
    # if result is False:
    #     break  # terminate the loop if the frame is not read successfully

    faces = detect_bounding_box(
        video_frame
    )  # apply the function we created to the video frame
    cv2.FaceDetectorYN()
    cv2.imshow(
        "My Face Detection Project", video_frame
    )  # display the processed frame in a window named "My Face Detection Project"

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cv2.destroyAllWindows()
client.loop_stop()