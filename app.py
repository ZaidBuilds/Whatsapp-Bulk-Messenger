import os
import time
import json
import random
import threading
import pandas as pd
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

app = Flask(__name__)
CORS(app)

# --- CONFIGURATION ---
# --- CONFIGURATION ---
import sys

# Define base directory depending on if we are running as script or frozen exe
if getattr(sys, 'frozen', False):
    # Running as compiled .exe
    # Internal resources (templates/static) are in _MEIPASS
    INTERNAL_DIR = sys._MEIPASS
    # User data (uploads/logs/config) should be where the .exe is located
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Running as normal python script
    INTERNAL_DIR = os.path.dirname(os.path.abspath(__file__))
    BASE_DIR = INTERNAL_DIR

# Define paths
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
MEDIA_FOLDER = os.path.join(BASE_DIR, 'media')
LOGS_FOLDER = os.path.join(BASE_DIR, 'logs')
SESSION_FOLDER = os.path.join(BASE_DIR, 'whatsapp_session')
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
TEMPLATES_FILE = os.path.join(BASE_DIR, 'templates.json')

# Flask needs to know where internal templates/static are
app = Flask(__name__, template_folder=os.path.join(INTERNAL_DIR, 'templates'), static_folder=os.path.join(INTERNAL_DIR, 'static'))
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MEDIA_FOLDER'] = MEDIA_FOLDER

# Ensure directories exist
for folder in [UPLOAD_FOLDER, MEDIA_FOLDER, LOGS_FOLDER]:
    os.makedirs(folder, exist_ok=True)

# --- GLOBAL STATE ---
# In a production multi-user app, this would be in a database/redis.
# For a single-user desktop app, global variables are sufficient.
bot_state = {
    "is_running": False,
    "is_paused": False,
    "should_stop": False,
    "driver": None,
    "current_index": 0,
    "total_messages": 0,
    "sent_count": 0,
    "failed_count": 0,
    "current_contact": "",
    "logs": [],
    "last_activity": "",
    "contacts": [], # List of dicts
    "config": {},
    "failed_contacts": []
}

STATS_FILE = os.path.join(LOGS_FOLDER, 'stats.json')

# --- HELPER FUNCTIONS ---

def load_stats():
    """Load persistent statistics"""
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return {"total_sent": 0, "total_failed": 0, "campaigns_run": 0}

def save_stats(sent_delta=0, failed_delta=0):
    """Update and save persistent statistics"""
    stats = load_stats()
    stats["total_sent"] += sent_delta
    stats["total_failed"] += failed_delta
    
    # We only increment campaigns_run once per start, handled in start_sending
    
    try:
        with open(STATS_FILE, 'w') as f:
            json.dump(stats, f)
    except Exception as e:
        print(f"Error saving stats: {e}")


def load_config():
    try:
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def log_activity(message, type="info"):
    timestamp = datetime.now().strftime("%H:%M:%S")
    entry = {"time": timestamp, "message": message, "type": type}
    bot_state["logs"].insert(0, entry)
    if len(bot_state["logs"]) > 100:
        bot_state["logs"].pop()
    print(f"[{timestamp}] {message}")

def init_driver():
    """Initialize Selenium WebDriver with persistent session"""
    if bot_state["driver"]:
        try:
            bot_state["driver"].current_url
            return bot_state["driver"]
        except:
            bot_state["driver"] = None

    log_activity("Initializing WhatsApp Web...", "info")
    
    options = Options()
    options.add_argument(f"user-data-dir={SESSION_FOLDER}")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-extensions")
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.get("https://web.whatsapp.com")
        bot_state["driver"] = driver
        log_activity("Please scan QR code if not logged in", "warning")
        return driver
    except Exception as e:
        log_activity(f"Failed to start browser: {str(e)}", "error")
        return None

def wait_for_login(driver):
    """Wait for WhatsApp Web to load (check for specific element)"""
    try:
        # Wait for the chat list side pane which indicates login
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//div[@id="pane-side"]'))
        )
        return True
    except:
        return False

def format_phone_number(phone):
    """Format phone number to strict digits, ensure country code"""
    import re
    cleaned = re.sub(r'\D', '', str(phone))
    
    # Heuristic for India (91) if missing
    if len(cleaned) == 10:
        cleaned = "91" + cleaned
        
    return cleaned


def handle_potential_alerts(driver):
    """Handle unexpected alerts that might block navigation"""
    try:
        WebDriverWait(driver, 3).until(EC.alert_is_present())
        alert = driver.switch_to.alert
        log_activity(f"Dismissing alert: {alert.text}", "warning")
        alert.accept()
    except:
        pass

def send_whatsapp_message(driver, phone, message, media_path=None):
    """Core function to send a single message"""
    try:
        phone = format_phone_number(phone)
        
        # 0. Handle any existing alerts
        handle_potential_alerts(driver)

        # 1. Open Chat
        link = f"https://web.whatsapp.com/send?phone={phone}"
        try:
            driver.get(link)
        except Exception as e:
            log_activity(f"Navigation retry: {str(e)}", "warning")
            handle_potential_alerts(driver)
            driver.get(link)
        
        # 2. Wait for Load (Increased Timeout)
        # We wait for the message box to be interactive
        try:
            WebDriverWait(driver, 45).until(
                EC.any_of(
                    EC.presence_of_element_located((By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')),
                    EC.presence_of_element_located((By.XPATH, '//div[contains(text(), "Phone number shared via url is invalid")]')),
                    EC.presence_of_element_located((By.XPATH, '//div[contains(text(), "The phone number shared via url is invalid")]'))
                )
            )
        except TimeoutException:
            # Last ditch check for invalid number popup
            if len(driver.find_elements(By.XPATH, '//div[contains(text(), "is invalid")]')) > 0:
                 return "INVALID_NUMBER"
            
            log_activity(f"Timeout loading chat for {phone}", "error")
            return "TIMEOUT"

        # Check for invalid number popup
        try:
            if len(driver.find_elements(By.XPATH, '//div[contains(text(), "is invalid")]')) > 0:
                try:
                     driver.find_element(By.XPATH, '//div[@role="button"][text()="OK"]').click()
                except:
                     pass
                return "INVALID_NUMBER"
        except:
            pass
        
        # 3. Handle Text Message
        if message:
            try:
                msg_box = driver.find_element(By.XPATH, '//div[@contenteditable="true"][@data-tab="10"]')
                msg_box.click() # Ensure focus
                time.sleep(0.5)
                msg_box.clear()

                for part in message.split('\n'):
                    msg_box.send_keys(part)
                    msg_box.send_keys(Keys.SHIFT + Keys.ENTER)
                msg_box.send_keys(Keys.ENTER)
                log_activity(f"Text sent to {phone}", "success")
            except Exception as e:
                log_activity(f"Error typing message: {e}", "error")
                return "ERROR_TYPING"

        # 4. Handle Media
        if media_path and os.path.exists(media_path):
            try:
                # Try finding the button with multiple strategies
                attach_selectors = [
                    '//div[@title="Attach"]',
                    '//span[@data-icon="plus"]',
                    '//span[@data-icon="clip"]',
                    'button[aria-label="Attach"]'
                ]
                
                btn_clicked = False
                for sel in attach_selectors:
                    try:
                        btn = WebDriverWait(driver, 2).until(EC.element_to_be_clickable((By.XPATH, sel)))
                        btn.click()
                        btn_clicked = True
                        break
                    except:
                        continue
                
                if not btn_clicked:
                    log_activity("Could not click attach button", "error")
                    return "ERROR_MEDIA_BTN"

                time.sleep(1) # Wait for animation
                
                # Input
                ext = os.path.splitext(media_path)[1].lower()
                input_xpath = '//input[@accept="image/*,video/mp4,video/3gpp,video/quicktime"]'
                if ext in ['.pdf', '.doc', '.docx', '.csv', '.xlsx', '.txt']:
                    input_xpath = '//input[@accept="*"]'

                try:
                    file_input = driver.find_element(By.XPATH, input_xpath)
                    file_input.send_keys(os.path.abspath(media_path))
                except:
                    # Fallback to generic input
                    file_input = driver.find_element(By.XPATH, '//input[@type="file"]')
                    file_input.send_keys(os.path.abspath(media_path))
                
                # Wait for Send Button (Preview screen)
                try:
                    send_btn = WebDriverWait(driver, 30).until(
                        EC.element_to_be_clickable((By.XPATH, '//span[@data-icon="send"]'))
                    )
                    send_btn.click()
                    log_activity(f"Media sent to {phone}", "success")
                    time.sleep(5) # Wait for upload
                except TimeoutException:
                    log_activity("Timeout waiting for media send button", "error")
                    return "ERROR_MEDIA_SEND"
                
            except Exception as e:
                log_activity(f"Error sending media: {e}", "error")
                return "ERROR_MEDIA"

        # Verification Success: Wait for message bubble
        # We assume success if we didn't error out, but waiting for "single tick" is safest but slow.
        # For efficiency, we assume success if no error occurred.
        time.sleep(2)
        return "SUCCESS"
        
    except Exception as e:
        log_activity(f"Critical error for {phone}: {str(e)}", "error")
        return f"ERROR: {str(e)}"

def process_queue():
    """Background message sending loop"""
    bot_state["is_running"] = True
    bot_state["should_stop"] = False
    
    driver = init_driver()
    if not driver:
        bot_state["is_running"] = False
        return

    # Wait for initial login if needed
    log_activity("Checking WhatsApp login...", "info")
    # Give user time to scan if needed.
    try:
        WebDriverWait(driver, 60).until(
             EC.presence_of_element_located((By.XPATH, '//div[@id="pane-side"]'))
        )
        log_activity("WhatsApp logged in!", "success")
    except:
        log_activity("Login timeout or not detected. Proceeding anyway, but might fail.", "warning")

    contacts = bot_state["contacts"]
    config = bot_state["config"]
    processed_count = 0
    batch_size = int(config.get("batch_size", 50))
    batch_delay = int(config.get("batch_delay", 5)) # minutes
    min_delay = int(config.get("min_delay", 6))
    max_delay = int(config.get("max_delay", 15))
    
    # We resume from current_index
    start_index = bot_state["current_index"]
    
    for i in range(start_index, len(contacts)):
        # Check control flags
        if bot_state["should_stop"]:
            log_activity("Sending stopped by user.", "warning")
            break
            
        while bot_state["is_paused"]:
            time.sleep(1)
            if bot_state["should_stop"]:
                break
        
        contact = contacts[i]
        bot_state["current_contact"] = contact.get("name", contact.get("phone_number"))
        bot_state["current_index"] = i
        
        # Prepare message
        message_template = config.get("message_template", "")
        message = message_template
        for key, value in contact.items():
            message = message.replace(f"{{{key}}}", str(value))
            
        media_path = config.get("media_path")
        
        # Send
        status = send_whatsapp_message(driver, contact.get("phone_number"), message, media_path)
        
        if status == "SUCCESS":
            bot_state["sent_count"] += 1
            log_activity(f"Sent to {contact.get('phone_number')}", "success")
        else:
            bot_state["failed_count"] += 1
            bot_state["failed_contacts"].append({
                "phone": contact.get("phone_number"),
                "name": contact.get("name", ""),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "reason": status
            })
            log_activity(f"Failed {contact.get('phone_number')}: {status}", "error")

        # Random Delay
        delay = random.randint(min_delay, max_delay)
        log_activity(f"Waiting {delay}s...", "info")
        # Sleep in small chunks to allow pausing
        for _ in range(delay):
            if bot_state["should_stop"]: break
            time.sleep(1)

        # Batch Processing
        processed_count += 1
        if processed_count > 0 and processed_count % batch_size == 0:
            log_activity(f"Batch {processed_count} completed. Pausing for {batch_delay} minutes...", "warning")
            # Sleep in chunks
            for _ in range(batch_delay * 60):
                if bot_state["should_stop"]: break
                time.sleep(1)
                
    bot_state["is_running"] = False
    log_activity("Sending Sent Completed!", "success")
    
    # Save session stats to persistent storage
    save_stats(sent_delta=bot_state["sent_count"], failed_delta=bot_state["failed_count"])
    
    # Save generic report
    save_logs()

def save_logs():
    filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    path = os.path.join(LOGS_FOLDER, filename)
    # Simple log saving logic
    # In a real app, we'd iterate over all contacts and their statuses
    pass


# --- ROUTES ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
        
    if file:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)
        
        # Read file
        try:
            if filepath.endswith('.csv'):
                df = pd.read_csv(filepath)
            else:
                df = pd.read_excel(filepath)
            
            # Simple validation: Check for phone_number
            # Normalize column names to lower case
            df.columns = [c.lower().replace(' ', '_') for c in df.columns]
            
            if 'phone_number' not in df.columns:
                 return jsonify({"error": "File must contain a 'phone_number' column"}), 400
            
            records = df.to_dict('records')
            
            # Update State
            bot_state["contacts"] = records
            bot_state["total_messages"] = len(records)
            bot_state["current_index"] = 0
            bot_state["sent_count"] = 0
            bot_state["failed_count"] = 0
            bot_state["failed_contacts"] = []
            
            return jsonify({
                "success": True, 
                "filename": file.filename, 
                "count": len(records),
                "columns": df.columns.tolist(),
                "preview": records[:5]
            })
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route('/api/upload-media', methods=['POST'])
def upload_media():
    if 'file' not in request.files:
        return jsonify({"error": "No file"}), 400
    file = request.files['file']
    if file:
        filepath = os.path.join(app.config['MEDIA_FOLDER'], file.filename)
        file.save(filepath)
        return jsonify({"success": True, "path": filepath, "filename": file.filename})
    return jsonify({"error": "Upload failed"}), 500

@app.route('/api/start', methods=['POST'])
def start():
    data = request.json
    
    # Store config
    bot_state["config"].update({
        "message_template": data.get("message"),
        "min_delay": int(data.get("minDelay", 6)),
        "max_delay": int(data.get("maxDelay", 15)),
        "batch_size": int(data.get("batchSize", 50)),
        "batch_delay": int(data.get("batchDelay", 5)),
        "media_path": data.get("mediaPath")
    })
    
    if bot_state["is_running"]:
        return jsonify({"error": "Already running"}), 400
        
    # Start thread
    thread = threading.Thread(target=process_queue)
    thread.daemon = True
    thread.start()
    
    return jsonify({"success": True, "message": "Started"})

@app.route('/api/pause', methods=['POST'])
def pause():
    bot_state["is_paused"] = True
    return jsonify({"success": True})

@app.route('/api/resume', methods=['POST'])
def resume():
    bot_state["is_paused"] = False
    return jsonify({"success": True})

@app.route('/api/stop', methods=['POST'])
def stop():
    bot_state["should_stop"] = True
    return jsonify({"success": True})

@app.route('/api/validate', methods=['POST'])
def validate_numbers():
    """Separate endpoint to just validate a file"""
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    
    file = request.files['file']
    if not file:
        return jsonify({"error": "No file"}), 400

    # Save temp
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'temp_validate_' + file.filename)
    file.save(filepath)

    try:
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:
            df = pd.read_excel(filepath)
        
        df.columns = [c.lower().replace(' ', '_') for c in df.columns]
        
        valid_count = 0
        invalid_numbers = []
        
        if 'phone_number' in df.columns:
            for idx, row in df.iterrows():
                phone = str(row['phone_number']).strip()
                cleaned = format_phone_number(phone)
                # Basic length check as proxy for validity
                if len(cleaned) >= 10:
                    valid_count += 1
                else:
                    invalid_numbers.append(phone)
                    
        return jsonify({
            "success": True,
            "valid_count": valid_count,
            "invalid_count": len(invalid_numbers),
            "invalid_numbers": invalid_numbers
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/retry-failed', methods=['POST'])
def retry_failed():
    """Resets state to retry only failed contacts"""
    if bot_state["is_running"]:
        return jsonify({"error": "Cannot retry while running"}), 400
        
    if not bot_state["failed_contacts"]:
        return jsonify({"error": "No failed contacts to retry"}), 400
        
    # Create new contact list from failed ones
    retry_contacts = []
    for fc in bot_state["failed_contacts"]:
        # Reconstruct contact dict (we only stored phone/name/reason)
        # We need original data for variables if strictly needed, but often phone/name is enough.
        # Ideally, we should look up original record. 
        # For this V2, let's assume {phone, name} is enough for retry or just basic msg.
        retry_contacts.append({
            "phone_number": fc["phone"],
            "name": fc["name"]
            # Note: other variables might be lost if we didn't store them. 
            # Improvement: Store full contact object in failed_contacts
        })
    
    bot_state["contacts"] = retry_contacts
    bot_state["total_messages"] = len(retry_contacts)
    bot_state["current_index"] = 0
    bot_state["sent_count"] = 0
    bot_state["failed_count"] = 0
    bot_state["failed_contacts"] = [] # Clear old failed list
    
    log_activity(f"Prepared {len(retry_contacts)} failed contacts for retry", "info")
    
    return jsonify({"success": True})


@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({
        "is_running": bot_state["is_running"],
        "is_paused": bot_state["is_paused"],
        "total": bot_state["total_messages"],
        "sent": bot_state["sent_count"],
        "failed": bot_state["failed_count"],
        "pending": bot_state["total_messages"] - (bot_state["sent_count"] + bot_state["failed_count"]),
        "current_index": bot_state["current_index"],
        "current_contact": bot_state["current_contact"],
        "logs": bot_state["logs"], # Return last 100 logs
        "progress": int((bot_state["current_index"] / bot_state["total_messages"] * 100)) if bot_state["total_messages"] > 0 else 0
    })

@app.route('/api/templates', methods=['GET', 'POST'])
def manage_templates():
    if request.method == 'GET':
        if os.path.exists(TEMPLATES_FILE):
            with open(TEMPLATES_FILE, 'r') as f:
                return jsonify(json.load(f))
        return jsonify({})
    
    if request.method == 'POST':
        data = request.json
        name = data.get('name')
        msg = data.get('message')
        
        templates = {}
        if os.path.exists(TEMPLATES_FILE):
             with open(TEMPLATES_FILE, 'r') as f:
                templates = json.load(f)
        
        templates[name] = msg
        with open(TEMPLATES_FILE, 'w') as f:
            json.dump(templates, f, indent=4)
            
        return jsonify({"success": True})

@app.route('/api/templates/<name>', methods=['DELETE'])
def delete_template(name):
    if os.path.exists(TEMPLATES_FILE):
         with open(TEMPLATES_FILE, 'r') as f:
            templates = json.load(f)
         if name in templates:
             del templates[name]
             with open(TEMPLATES_FILE, 'w') as f:
                json.dump(templates, f, indent=4)
    return jsonify({"success": True})

@app.route('/api/export-failed', methods=['GET'])
def export_failed():
    if not bot_state["failed_contacts"]:
        return "No failed contacts to export", 404
        
    df = pd.DataFrame(bot_state["failed_contacts"])
    filename = f"failed_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    path = os.path.join(LOGS_FOLDER, filename)
    df.to_excel(path, index=False)
    
    return send_from_directory(LOGS_FOLDER, filename, as_attachment=True)

if __name__ == '__main__':
    # Auto-open browser
    import webbrowser
    # threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=True, use_reloader=False, host='0.0.0.0', port=5000)
