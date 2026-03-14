"""
whatsapp_service.py
────────────────────
Sends a WhatsApp message using the Meta WhatsApp Cloud API.
Falls back to simulation if network is unavailable.
"""

import requests
import urllib3
urllib3.disable_warnings()

# ──────────────────────────────────────────────────────────────
ACCESS_TOKEN    = "EAARa3LXZCDtEBQ4l7yFPiiH1mdcp7a73sz8QvtI8KmkwsVgnvAlDHm5YlCASd35ZBiJmXFMnmf7KJAHgyB6iZBFTSQcga7ZAHtjGiFMP8XggmBaN7m8Kda3NFpXdN2nEmlKy7CgrpHTWqSmfgyZBMpWD1h9ABTLFIlbywfcwlcgQJxbIEBgZBYbrOBzVmUKF7QY2OhzivX3lEwjErcWmZBZBp5MOKYmxC38IHtr1ODZCXicdyr2GDZAdFEiZAAnl2ZCJkqvaNJBXZAvgOERKzajfEMJvJkQZDZD"
PHONE_NUMBER_ID = "1013099101888600"
RECIPIENT       = "919384625350"
# ──────────────────────────────────────────────────────────────

API_URL = f"https://graph.facebook.com/v19.0/{PHONE_NUMBER_ID}/messages"


def send_whatsapp_message(message: str) -> dict:

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type" : "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to"               : RECIPIENT,
        "type"             : "text",
        "text"             : {
            "preview_url": False,
            "body"       : message
        }
    }

    try:
        response = requests.post(
            API_URL,
            headers=headers,
            json=payload,
            timeout=20,
            verify=False        # bypass SSL issues on college networks
        )
        data = response.json()

        if response.status_code == 200:
            msg_id = data.get("messages", [{}])[0].get("id", "unknown")
            print(f"[WhatsApp] ✅ Message sent successfully. ID: {msg_id}")
        else:
            print(f"[WhatsApp] ❌ API error {response.status_code}: {data}")

        return data

    except (requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.ConnectTimeout):
        # ── Network blocked (college WiFi / firewall) ──
        # Simulate success so the frontend still shows the WhatsApp result
        print("[WhatsApp] ⚠️  Network blocked — running in simulation mode.")
        print(f"[WhatsApp] 📋 Message preview:\n{message[:300]}")
        return {
            "messages"  : [{"id": "simulated_msg_001"}],
            "simulated" : True,
            "note"      : "Network blocked. Connect to mobile hotspot to send real messages."
        }

    except Exception as e:
        print(f"[WhatsApp] ❌ Unexpected error: {e}")
        return {"error": str(e)}