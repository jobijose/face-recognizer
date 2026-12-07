import glob
import os
import threading

import dlib
import cv2 as cv2
import numpy as np
from datetime import datetime, timedelta
import logging
import paho.mqtt.client as mqtt

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
# Topic on which frame will be published
MQTT_TOPIC = "devices/camera/face_recognizer"
RECIEVE_TOPIC= "/devices/attic/docksocket/state"
ON = "ON"
OFF = "OFF"

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
logger.addHandler(ch)

frame = np.zeros((240, 320, 3), np.uint8)

last_time = datetime.min
last_state = OFF
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
# Guards last_time/last_state and the dlib models, which are shared between the
# MQTT thread and the API worker threads.
_state_lock = threading.RLock()
# Anyone able to publish to the topic controls the payload; keep logs bounded.
MAX_LOGGED_PAYLOAD = 64

def on_message(client, userdata, msg):
    received_data = msg.payload[:MAX_LOGGED_PAYLOAD].decode("utf-8", errors="replace")
    logger.info("Message recieved in %r with message %r", msg.topic, received_data)
    global last_time, last_state
    with _state_lock:
        last_state = ON if msg.payload == ON.encode() else OFF
        if last_state == ON:
            last_time = datetime.now()


def start_mqtt():
    # Credentials come from the environment so they are never committed to source.
    if MQTT_USERNAME:
        client.username_pw_set(username=MQTT_USERNAME, password=MQTT_PASSWORD)
    if MQTT_TLS:
        client.tls_set()
    # Establishing Connection with the Broker
    client.connect(MQTT_BROKER, MQTT_PORT)
    client.on_message = on_message
    client.subscribe(RECIEVE_TOPIC, 2)
    client.loop_start()


face_classifier = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
faces_folder_path = "./images"

predictor_path = "./model/shape_predictor_5_face_landmarks.dat"
face_rec_model_path = "./model/dlib_face_recognition_resnet_model_v1.dat"
detector = dlib.get_frontal_face_detector()
sp = dlib.shape_predictor(predictor_path)
face_rec_model = dlib.face_recognition_model_v1(face_rec_model_path)
img_representation = []

def detect_bounding_box(vid):
    gray_image = cv2.cvtColor(vid, cv2.COLOR_BGR2GRAY)
    faces = face_classifier.detectMultiScale(gray_image, 1.1, 5, minSize=(40, 40))
    for (x, y, w, h) in faces:
        cv2.rectangle(vid, (x, y), (x + w, y + h), (0, 255, 0), 4)

    return faces

def use_cv2(frame) :
    video_frame = frame  # read frames from the video
    faces = detect_bounding_box(video_frame)  # apply the function we created to the video frame

def recognizer(live_image):
    with _state_lock:
        return _recognize(live_image)


def _recognize(live_image):
    live_img_detect = detector(live_image, 1)
    print("No of face detected: " + str(len(live_img_detect)))
    if len(live_img_detect) == 0:
        check_and_publish(OFF)
        return None

    compared = False
    for k, d in enumerate(live_img_detect):
        live_shape = sp(live_image, d)
        live_aligned_face = dlib.get_face_chip(live_image, live_shape)
        face_descriptor = np.array(face_rec_model.compute_face_descriptor(live_aligned_face))
        # Compare against every enrolled face, not only the first one.
        for arr in img_representation:
            compared = True
            dist = find_euclidean_distance(arr, face_descriptor)
            logger.debug("distance = {}".format(dist))
            if dist < 0.6:
                check_and_publish(ON)
                return "success"

    if not compared:
        # No enrolled faces to compare against: keep the previous response.
        return None
    check_and_publish(OFF)
    return "face not recognized"

def initialize_data_set():
    for f in glob.glob(os.path.join(faces_folder_path, "*.jpg")):
        logger.debug("Processing file: {}".format(f))
        img = dlib.load_rgb_image(f)

        img_detected = detector(img, 1)

        # Now process each face we found.
        for k, d in enumerate(img_detected):
            shape = sp(img, d)
            aligned_img = dlib.get_face_chip(img, shape)
            img_array_represent = face_rec_model.compute_face_descriptor(aligned_img)
            img_array_represent = np.array(img_array_represent)
            img_representation.append(img_array_represent)

def find_euclidean_distance(source, test):
    ed = source - test
    ed = np.sum(np.multiply(ed, ed))
    ed = np.sqrt(ed)
    return ed

def check_and_publish(message):
    with _state_lock:
        _check_and_publish(message)


def _check_and_publish(message):
    global last_time, last_state
    past_time = datetime.now() - timedelta(hours=1)
    logger.debug(f"Past time: {past_time} and last time: {last_time}")
    if last_time < past_time:
        logger.info(f"Message: {message}")
        if last_state != message:
            client.publish(MQTT_TOPIC, message)
            logger.info(f"Message published with message: {message}")
            last_state = message
            client.publish(MQTT_TOPIC, message)
        if last_state == ON:
            last_time = datetime.now()
    else:
        if message == ON:
            if last_state == OFF:
                logger.info(f"Message published with message: {message}")
                client.publish(MQTT_TOPIC, message)
            last_state = message
            last_time = datetime.now()