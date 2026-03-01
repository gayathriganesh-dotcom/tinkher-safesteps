# app/emergency.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import datetime

# ─── CHANGE THESE TO YOUR GMAIL ───────────────────────────
SENDER_EMAIL    = "gayathriganesh7125@gmail.com"       # ← your Gmail here
SENDER_PASSWORD = "hrof cwok gmqh xvte"        # ← your 16-digit App Password here
# ──────────────────────────────────────────────────────────

def send_emergency_alert(user_name, contact_email, contact_name,
                          lat, lng, route_info, origin="", destination=""):
    timestamp = datetime.datetime.now().strftime("%d %B %Y, %I:%M %p")
    maps_link = f"https://www.google.com/maps?q={lat},{lng}"

    subject = f"🚨 URGENT: SafeSteps Emergency Alert for {user_name}"

    body = f"""
Dear {contact_name},

⚠️ EMERGENCY ALERT — SafeSteps Safety System

This is an automated emergency notification.

{user_name} is currently travelling on an UNSAFE route and may need assistance.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📍 LAST KNOWN LOCATION
   Latitude:  {lat}
   Longitude: {lng}
   Google Maps: {maps_link}

🛣️ ROUTE DETAILS
   From:  {origin if origin else 'Unknown'}
   To:    {destination if destination else 'Unknown'}
   Path:  {route_info}

🕐 TIME OF ALERT
   {timestamp}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Please:
1. Try calling {user_name} immediately
2. If no response, contact local police: 100
3. Emergency services: 112

This alert was triggered because the selected route was 
classified as HIGH RISK by the SafeSteps AI system.

— SafeSteps Emergency Response System
  Keeping Bangalore Pedestrians Safe
"""

    try:
        msg = MIMEMultipart()
        msg["From"]    = SENDER_EMAIL
        msg["To"]      = contact_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"✅ Emergency email sent to {contact_email}")
        return True, "Email sent successfully!"

    except smtplib.SMTPAuthenticationError:
        msg = "❌ Email authentication failed. Check your Gmail and App Password in emergency.py"
        print(msg)
        return False, msg

    except smtplib.SMTPException as e:
        msg = f"❌ SMTP error: {str(e)}"
        print(msg)
        return False, msg

    except Exception as e:
        msg = f"❌ Error sending email: {str(e)}"
        print(msg)
        return False, msg

def check_voice_trigger(spoken_text):
    """Returns True if a danger keyword is detected."""
    TRIGGER_WORDS = ["help", "danger", "emergency", "bachao", "save me", "police", "attack"]
    return any(word in spoken_text.lower() for word in TRIGGER_WORDS)