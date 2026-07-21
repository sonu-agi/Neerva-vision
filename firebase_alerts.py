import firebase_admin
from firebase_admin import credentials
from firebase_admin import messaging
import os

class FirebaseAlertSystem:
    def __init__(self, credential_path="firebase-adminsdk.json"):
        """
        Initialize the Firebase Cloud Server connection for notifications.
        Requires a valid service account JSON file.
        """
        self.initialized = False
        if os.path.exists(credential_path):
            try:
                cred = credentials.Certificate(credential_path)
                firebase_admin.initialize_app(cred)
                self.initialized = True
                print("Firebase initialized successfully.")
            except Exception as e:
                print(f"Failed to initialize Firebase: {e}")
        else:
            print(f"Firebase warning: Credential file '{credential_path}' not found. Cloud alerts will be simulated.")

    def send_drowning_alert(self, x, y, confidence):
        """
        Send a real-time notification to the Lifeguard Mobile App via FCM.
        """
        if not self.initialized:
            print(f"[SIMULATED CLOUD ALERT] Drowning Detected at X:{x} Y:{y} (Conf: {confidence:.2f})")
            return False

        message = messaging.Message(
            notification=messaging.Notification(
                title='EMERGENCY: Drowning Detected!',
                body=f'Target identified at coordinates X:{x}, Y:{y}. Immediate assistance required.',
            ),
            data={
                'alert_type': 'drowning',
                'x_coord': str(x),
                'y_coord': str(y),
                'confidence': str(confidence)
            },
            topic='lifeguard_alerts'
        )
        
        try:
            response = messaging.send(message)
            print('Successfully sent message:', response)
            return True
        except Exception as e:
            print(f'Error sending alert: {e}')
            return False

    def trigger_buzzer_led(self):
        """
        In a real scenario, this could update a Realtime Database or Firestore document
        that the local buzzer/LED systems (Raspberry Pi Receiver Module) are listening to.
        """
        if not self.initialized:
            print("[SIMULATED IOT] Triggering local buzzer and LED warning lights.")
            return
            
        print("Backend signal sent to activate Buzzer and LED.")
        # E.g., db.reference('alerts/hardware').set({'buzzer': True, 'led': True})
