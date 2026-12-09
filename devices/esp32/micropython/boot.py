import network
import time

# Credentials live in config.py (git-ignored) so they are never committed.
from config import WIFI_SSID, WIFI_PASSWORD

def connect_wifi():
    
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Connecting to WiFi...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        while not wlan.isconnected():
            time.sleep(0.5)
    print(f"WiFi connected: {wlan.ifconfig()}")


connect_wifi()