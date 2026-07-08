# 💬 WhatsApp Bot V2
Flask-based automated WhatsApp outreach and auto-responder bot integrating local SQLite logging.

Status: 75% complete — PACKAGE

## 🚀 Features
*   **Auto-Responder Loop**: Automatically reply to messages based on matching keywords.
*   **Local SQLite Caching**: Log and index messaging history.
*   **Outreach Queue**: Handle multi-recipient message deliveries.

## 🛠️ Tech Stack
*   **Language**: Python 3.10+
*   **Framework**: Flask
*   **Database**: SQLite
*   **Automation**: Selenium

## 🔮 What's Left to Ship
We need to connect the API endpoints to the official Meta/WhatsApp Cloud API dashboard and configure permanent access tokens. This will replace the current web-scraping-based Selenium message dispatching loops.

## 📦 How to Run Locally
1.  Install packages:
    ```bash
    pip install -r requirements.txt
    ```
2.  Launch Flask server:
    ```bash
    python app.py
    ```
