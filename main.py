
import imaplib
import email
import re
from twilio.rest import Client
import os

# Configurações do Yahoo Mail
EMAIL_ACCOUNT = "rodolfo_gomesdeoliveira@yahoo.com.br"
EMAIL_PASSWORD = "jircscolafwjjbaf"
IMAP_SERVER = "imap.mail.yahoo.com"
IMAP_PORT = 993

# Configurações do Twilio (agora via variáveis de ambiente)
TWILIO_ACCOUNT_SID = os.environ["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH_TOKEN = os.environ["TWILIO_AUTH_TOKEN"]
TWILIO_WHATSAPP_NUMBER = "whatsapp:+14155238886"
DESTINATION_NUMBER = "whatsapp:+558494418791"

# Termos e regiões desejadas
KEYWORDS = ["Data Analyst", "Power BI", "Business Intelligence"]
REGIONS = ["USA", "United States", "Canada", "UK", "Germany", "France", "Europe", "Netherlands", "Spain", "Italy"]

# Arquivo local para controle de mensagens processadas
PROCESSED_LOG = "processed_emails.log"

def connect_email():
    mail = imaplib.IMAP4_SSL(IMAP_SERVER)
    mail.login(EMAIL_ACCOUNT, EMAIL_PASSWORD)
    mail.select("inbox")
    return mail

def search_emails(mail):
    result, data = mail.search(None, '(FROM "linkedin.com" SUBJECT "vaga")')
    if result != 'OK':
        return []
    return data[0].split()

def extract_links_and_filter(body):
    filtered = []
    for line in body.splitlines():
        if any(k.lower() in line.lower() for k in KEYWORDS) and any(r.lower() in line.lower() for r in REGIONS):
            match = re.search(r'(https?://[^\s]+)', line)
            if match:
                filtered.append(f"{line.strip()}\n🔗 {match.group(1)}")
    return filtered

def send_whatsapp_message(message_lines):
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    message = "\n\n".join(message_lines)
    client.messages.create(
        body=f"🧠 Novas vagas encontradas:\n\n{message}",
        from_=TWILIO_WHATSAPP_NUMBER,
        to=DESTINATION_NUMBER
    )

def load_processed_ids():
    if not os.path.exists(PROCESSED_LOG):
        return set()
    with open(PROCESSED_LOG, 'r') as f:
        return set(f.read().splitlines())

def save_processed_id(msg_id):
    with open(PROCESSED_LOG, 'a') as f:
        f.write(msg_id + '\n')

def main():
    mail = connect_email()
    email_ids = search_emails(mail)
    processed_ids = load_processed_ids()

    all_messages = []

    for e_id in email_ids:
        if e_id.decode() in processed_ids:
            continue
        result, data = mail.fetch(e_id, "(RFC822)")
        raw_email = data[0][1]
        msg = email.message_from_bytes(raw_email)

        body = ""
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body += part.get_payload(decode=True).decode(errors='ignore')
        else:
            body = msg.get_payload(decode=True).decode(errors='ignore')

        filtered_links = extract_links_and_filter(body)
        if filtered_links:
            all_messages.extend(filtered_links)
        save_processed_id(e_id.decode())

    if all_messages:
        send_whatsapp_message(all_messages)

if __name__ == "__main__":
    main()
