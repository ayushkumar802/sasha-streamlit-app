from elevenlabs.client import ElevenLabs
from reason_prompts import prompts, fast_message
from dotenv import load_dotenv
import os

load_dotenv()  # Load environment variables from .env file




# --- CONFIGURATION ---
ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY")
AGENT_ID = os.getenv("AGENT_ID")
PHONE_ID = os.getenv("PHONE_ID")  # The 'phone_...' ID from ElevenLabs

client = ElevenLabs(api_key=ELEVEN_API_KEY)



# --- CALL FUNCTION ---
def trigger_sasha_call(phone, customer_name, item_name, cost_price, address, reason):
    try:
        response = client.conversational_ai.twilio.outbound_call(
            agent_id=AGENT_ID,
            agent_phone_number_id=PHONE_ID,
            to_number=phone,
            conversation_initiation_client_data={
                "dynamic_variables": {
                    "customer_name": customer_name,
                    "item_name": item_name,
                    "cost_price": cost_price,
                    "address": address
                },
                "conversation_config_override": {
                    "agent": {
                    "prompt": {"prompt": prompts[reason]},
                    "first_message": fast_message[reason]
                    }
                }
            }
        )
        return response.conversation_id
    except Exception as e:
        return f"Error: {e}"
    

# phone = "+916299147709"
# customer_name = "Sumit Jeswal"
# item_name = "Asus Bag"
# cost_price = "1999"
# address = "123, Main Street"
# reason = "cod_verification"
# res = trigger_sasha_call(phone, customer_name, item_name, cost_price, address, reason)
# while True:
#     an = client.conversational_ai.conversations.get(conversation_id=res)
#     print(an.status)
#     time.sleep(7)
#     if an.status == "done":
#         print("Call finished. Summary")

# import sys
# sys.exit()


import resend
import pandas as pd
import io

resend.api_key = os.getenv("RESEND_API_KEY") 
sender_email = os.getenv("SENDER_EMAIL") 


def send_email(recipient_email: str, subject: str, body: str) -> str:
    try:
        resend.Emails.send({
            "from": sender_email,
            "to": recipient_email,
            "subject": subject,
            "text": body
        })
        return f"✅ Email successfully sent to {recipient_email}"
    except Exception as e:
        return f"❌ Failed to send email: {str(e)}"


def send_email_with_csv(to_email: str, subject: str, body: str, df: pd.DataFrame, filename: str = "report.csv") -> str:
    try:
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False)
        csv_content = csv_buffer.getvalue().encode("utf-8")

        resend.Emails.send({
            "from": sender_email,
            "to": to_email,
            "subject": subject,
            "text": body,
            "attachments": [
                {
                    "filename": filename,
                    "content": list(csv_content)
                }
            ]
        })
        return f"✅ Email with CSV sent to {to_email}"
    except Exception as e:
        return f"❌ Failed to send email: {str(e)}"