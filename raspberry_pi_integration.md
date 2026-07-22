# Raspberry Pi Integration for Neerva Vision

This guide walks you through connecting your Firebase-enabled drowning detection system to a physical Raspberry Pi. The Raspberry Pi will listen for alerts in real-time and trigger a physical buzzer and an LED light when a drowning is detected.

## Everything Required
**Hardware:**
- 1 x Raspberry Pi (Any model with Wi-Fi and GPIO pins, e.g., Pi 3, 4, or Zero W)
- 1 x MicroSD Card (with Raspberry Pi OS installed)
- 1 x Breadboard
- 1 x 5V Active Buzzer
- 1 x Red LED
- 1 x 330 Ohm Resistor (for the LED)
- Jumper Wires (Female-to-Male and Male-to-Male)

**Software & Accounts:**
- A Firebase Project (with Realtime Database enabled)
- Your `firebase-adminsdk.json` file (Service Account Key)
- Python 3 installed on the Raspberry Pi

---

## Step 1: Set up Firebase Realtime Database
To make the Raspberry Pi respond instantly, we will use the **Firebase Realtime Database**.

1. Go to your [Firebase Console](https://console.firebase.google.com/).
2. Select your project.
3. On the left menu, click **Build** > **Realtime Database**.
4. Click **Create Database**. Choose your region and select **Start in test mode** for now (you can secure it later).
5. Once created, copy the **Database URL** at the top of the database screen (it looks like `https://your-project-default-rtdb.firebaseio.com/`).

---

## Step 2: Update Your Main Computer Code
On your main computer running `neerva-vision`, update the `firebase_alerts.py` file to send signals to this new database.

1. First, make sure you initialize the app with the database URL. In `firebase_alerts.py`, change the initialization block to:
   ```python
   # Inside __init__
   cred = credentials.Certificate(credential_path)
   firebase_admin.initialize_app(cred, {
       'databaseURL': 'https://<YOUR-DATABASE-URL-HERE>.firebaseio.com/'
   })
   ```

2. Update the `trigger_buzzer_led` function to actually write to the database:
   ```python
   from firebase_admin import db
   
   def trigger_buzzer_led(self):
       if not self.initialized:
           return
       # Set the 'alert' status to True in the database
       ref = db.reference('alerts/hardware')
       ref.set({'buzzer': True, 'led': True})
   ```

*(Note: Don't forget to also write code that sets it back to `False` after the alert is over!)*

---

## Step 3: Wire the Hardware on the Raspberry Pi
Ensure your Raspberry Pi is powered off before wiring.

**LED Wiring:**
1. Connect the **Long leg (Anode)** of the LED to **GPIO Pin 17** (Physical Pin 11).
2. Connect the **Short leg (Cathode)** of the LED to a 330 Ohm resistor, and connect the other end of the resistor to a **GND (Ground)** pin (Physical Pin 6).

**Buzzer Wiring:**
1. Connect the **Positive (+)** pin of the Buzzer to **GPIO Pin 27** (Physical Pin 13).
2. Connect the **Negative (-)** pin of the Buzzer to another **GND (Ground)** pin (Physical Pin 14).

---

## Step 4: Set up the Raspberry Pi Software
Now, turn on your Raspberry Pi and open its terminal.

1. **Update system packages:**
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

2. **Install necessary Python libraries:**
   You will need the Firebase Admin SDK and dotenv on the Pi.
   ```bash
   pip3 install firebase-admin python-dotenv
   # RPi.GPIO is usually installed by default on Raspberry Pi OS. 
   ```

3. **Transfer your Firebase Key:**
   You must copy your `firebase-adminsdk.json` file from your main computer to your Raspberry Pi. You can do this via USB drive, email, or `scp`. Place it in a folder called `neerva-pi`.

---

Create two new files on your Raspberry Pi in the same folder as your JSON key.

First, create a `.env` file to securely store your database URL:
```bash
nano .env
```
Add the following line (replace the URL with your real Firebase database URL):
```env
FIREBASE_DATABASE_URL="https://<YOUR-DATABASE-URL-HERE>.firebaseio.com/"
```
Save and exit (`Ctrl+O`, `Enter`, `Ctrl+X`).

Next, create the listener script:
```bash
nano pi_listener.py
```

Paste the following beginner-friendly code:

```python
import time
import os
import firebase_admin
from firebase_admin import credentials
from firebase_admin import db
import RPi.GPIO as GPIO
from dotenv import load_dotenv

# Load environment variables securely
load_dotenv()

# --- CONFIGURATION ---
LED_PIN = 17
BUZZER_PIN = 27
DATABASE_URL = os.getenv('FIREBASE_DATABASE_URL')
CREDENTIAL_FILE = 'firebase-adminsdk.json'

if not DATABASE_URL:
    raise ValueError("Missing FIREBASE_DATABASE_URL in .env file")

# --- HARDWARE SETUP ---
# Set the GPIO numbering mode
GPIO.setmode(GPIO.BCM)
# Disable warnings
GPIO.setwarnings(False)
# Set pins as output
GPIO.setup(LED_PIN, GPIO.OUT)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

# Ensure they are off initially
GPIO.output(LED_PIN, GPIO.LOW)
GPIO.output(BUZZER_PIN, GPIO.LOW)

# --- FIREBASE SETUP ---
print("Connecting to Firebase...")
cred = credentials.Certificate(CREDENTIAL_FILE)
firebase_admin.initialize_app(cred, {
    'databaseURL': DATABASE_URL
})

print("Connected! Listening for alerts...")

# --- THE LISTENER ---
# This function gets called automatically whenever the database changes!
def alert_listener(event):
    data = event.data
    # Check if the data is a dictionary and has the keys
    if isinstance(data, dict):
        buzzer_status = data.get('buzzer', False)
        led_status = data.get('led', False)
        
        if buzzer_status:
            print("EMERGENCY! Turning ON Buzzer.")
            GPIO.output(BUZZER_PIN, GPIO.HIGH)
        else:
            GPIO.output(BUZZER_PIN, GPIO.LOW)
            
        if led_status:
            print("EMERGENCY! Turning ON LED.")
            GPIO.output(LED_PIN, GPIO.HIGH)
        else:
            GPIO.output(LED_PIN, GPIO.LOW)

# Attach the listener to the specific database path
ref = db.reference('alerts/hardware')
ref.listen(alert_listener)

# Keep the script running forever
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Shutting down...")
    GPIO.cleanup()
```

Save the file (`Ctrl+O`, `Enter`, `Ctrl+X`).

---

## Step 6: Run It!
1. On your Raspberry Pi, run the listener:
   ```bash
   python3 pi_listener.py
   ```
2. On your main computer, run the `neerva-vision` system and trigger a drowning alert.
3. **Result:** The moment your main computer writes `{buzzer: True, led: True}` to the Firebase database, the Raspberry Pi will instantly pick it up over Wi-Fi and trigger the physical hardware!
