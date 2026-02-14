# WhatsApp Bulk Sender PRO

## 🚀 Quick Start
1. **Install Python 3.x**: Ensure Python is installed on your system.
2. **Setup**: Double-click `setup.py` or run `python setup.py` to create folders and install dependencies.
3. **Run**: Double-click `run.bat` (Windows) or run `python app.py`.
4. **Access UI**: Open `http://localhost:5000` in your browser.

## ✨ Features
- **Bulk Messaging**: Send personalized messages to unlimited contacts.
- **Media Support**: Attach Images, Videos, PDFs, and Documents.
- **Templating**: Save and load message templates with variables like `{name}` and `{order_id}`.
- **Safety First**: Configurable random delays and batching to mimic human behavior and prevent bans.
- **Detailed Reports**: Track sent, failed, and pending messages with exportable logs.
- **Resume Capability**: Pause and resume campaigns at any time.

## 🛠 Project Structure
- `app.py`: Main Flask application handling backend logic and Selenium automation.
- `templates/index.html`: Modern, responsive frontend UI.
- `static/js/main.js`: Frontend application logic (Vue.js).
- `whatsapp_session/`: Stores browser session data (QR code login persistence).
- `uploads/`: Temporary storage for uploaded contact CSVs.
- `logs/`: Usage logs and exportable reports.
- `config.json`: Application default settings.

## ⚠️ Important Notes
- **WhatsApp Web**: This tool automates WhatsApp Web. You must scan the QR code once.
- **Browser**: Google Chrome must be installed.
- **Responsibility**: Use responsibly. Do not spam. We are not responsible for banned accounts.

## 📞 Support
For support or customization, please contact the developer at:
- **Email**: your@email.com
- **WhatsApp**: +91 98765 43210
