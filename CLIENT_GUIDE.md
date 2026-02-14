# WhatsApp Bulk Sender PRO - User Guide

## 1. Getting Started
1. **Launch the App**: Double-click `run.bat` or run the application script. A terminal window will open - keep this open!
2. **Open Browser**: Go to `http://localhost:5000`.
3. **WhatsApp Login**: The first time you run a campaign, a Chrome window will open. Scan the WhatsApp Web QR code with your phone. The app will remember your login for future sessions.

## 2. Preparing Your Data
Create a CSV or Excel file with your contacts.
- **Required Column**: `phone_number` (e.g., 919876543210)
- **Optional Columns**: `name`, `order_id`, `amount`, etc.

**Example CSV:**
| phone_number | name | amount |
|--------------|------|--------|
| 919876543210 | Rahul| 500    |
| 919988776655 | Simi | 1200   |

## 3. Sending Messages
1. **Upload**: Drag & drop your CSV file into the "Upload Contacts" box.
2. **Compose**: 
   - Write your message in the text area.
   - Click the variable chips (e.g., `{name}`) to insert personalized data.
   - (Optional) attach an image or PDF using the clip icon.
3. **Settings**: Adjust "Min Delay" and "Max Delay".
   - *Recommendation*: Use 6-15 seconds for safety.
4. **Start**: Click "START CAMPAIGN".

## 4. During the Campaign
- **Don't Close Chrome**: The automated Chrome window must stay open. You can minimize it, but don't close it.
- **Pausing**: You can click "PAUSE" to take a break. Click "RESUME" to continue.
- **Stop**: Click "STOP" to cancel the current campaign.

## 5. View Reports
- **Live Logs**: Watch the activity log in real-time.
- **Failed Messages**: If messages fail (e.g., invalid number), they will appear in the red box. Click "Download Failed Report" to get an Excel file of failed numbers.

## 6. Safety Tips (Avoid Bans)
- **Warm Up**: Start with small batches (50-100 messages) for new numbers.
- **Delays**: Never set delay to 0. Always use at least 5-10 seconds.
- **Content**: Avoid sending the exact same spammy link repeatedly. Personalize messages with `{name}`.
- **Replies**: Reply to people who message you back!

## Troubleshooting
- **Chrome Error**: "Session not created..." -> Update your Google Chrome browser.
- **Stuck**: If the app gets stuck, close the black terminal window and restart `run.bat`.
- **Upload Fail**: Ensure your CSV/Excel is not open in another program.
