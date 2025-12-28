import requests
import os
import json
import base64

# =========================
# CONFIGURATION
# =========================

TENANT_ID = "your-tenant-id"
CLIENT_ID = "your-client-id"
CLIENT_SECRET = "your-client-secret"

USER_ID = "user@domain.com"
BASE_DIR = "emails"

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
TOKEN_URL = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"

# =========================
# AUTHENTICATION
# =========================

def get_access_token():
    data = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scope": "https://graph.microsoft.com/.default",
        "grant_type": "client_credentials",
    }

    response = requests.post(TOKEN_URL, data=data)
    response.raise_for_status()
    return response.json()["access_token"]

# =========================
# FETCH UNREAD EMAILS
# =========================

def get_unread_messages(token):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    url = (
        f"{GRAPH_BASE}/users/{USER_ID}/mailFolders/Inbox/messages"
        "?$filter=isRead eq false"
        "&$expand=attachments"
        "&$top=50"
    )

    messages = []

    while url:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        messages.extend(data.get("value", []))
        url = data.get("@odata.nextLink")

    return messages

# =========================
# EXTRACT EMAIL DATA
# =========================

def extract_email(message):
    email = {
        "id": message["id"],
        "subject": message.get("subject"),
        "from": (
            message.get("from", {})
            .get("emailAddress", {})
            .get("address")
        ),
        "to": [
            r["emailAddress"]["address"]
            for r in message.get("toRecipients", [])
        ],
        "cc": [
            r["emailAddress"]["address"]
            for r in message.get("ccRecipients", [])
        ],
        "sentDateTime": message.get("sentDateTime"),
        "receivedDateTime": message.get("receivedDateTime"),
        "bodyType": message.get("body", {}).get("contentType"),
        "body": message.get("body", {}).get("content"),
        "attachments": [],
    }

    for att in message.get("attachments", []):
        if att.get("@odata.type") == "#microsoft.graph.fileAttachment":
            email["attachments"].append({
                "name": att["name"],
                "contentType": att["contentType"],
                "size": att["size"],
                "contentBytes": att["contentBytes"],
            })

    return email

# =========================
# STORE EMAIL LOCALLY
# =========================

def store_email(email):
    os.makedirs(BASE_DIR, exist_ok=True)
    email_dir = os.path.join(BASE_DIR, email["id"])
    os.makedirs(email_dir, exist_ok=True)

    # Save email metadata
    with open(os.path.join(email_dir, "email.json"), "w", encoding="utf-8") as f:
        json.dump(email, f, indent=2)

    # Save attachments
    for att in email["attachments"]:
        path = os.path.join(email_dir, att["name"])
        content = base64.b64decode(att["contentBytes"])
        with open(path, "wb") as f:
            f.write(content)

# =========================
# MARK EMAIL AS READ
# =========================

def mark_as_read(token, message_id):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    url = f"{GRAPH_BASE}/users/{USER_ID}/messages/{message_id}"
    payload = {"isRead": True}

    response = requests.patch(url, headers=headers, json=payload)
    response.raise_for_status()

# =========================
# MAIN
# =========================

def main():
    token = get_access_token()
    messages = get_unread_messages(token)

    for message in messages:
        email = extract_email(message)
        store_email(email)
        mark_as_read(token, email["id"])

    print(f"Processed {len(messages)} unread emails")

if __name__ == "__main__":
    main()
