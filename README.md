# WhisperWallet

## 🛡️ Privacy-Focused Monitoring Tool

WhisperWallet is a privacy-focused monitoring application that helps protect your sensitive information by watching for potential data leaks through your clipboard and screen activities.

## 🚀 Features

- **Clipboard Monitoring**: Detects sensitive information patterns in your clipboard
  - Email addresses
  - URLs
  - Phone numbers (including India-specific formats)
  - UPI IDs
  - PAN numbers
  - Aadhaar numbers
  - OTP codes
  - Cryptocurrency addresses (BTC/ETH)
  - IP addresses (IPv4/IPv6)
  - Credit card numbers (with Luhn check)

- **Screenshot Monitoring**: Captures and analyzes screenshots for potential data leaks

- **Advanced Security Features**:
  - Debounce and de-duplication using hash-based detection
  - Rate limiting for pattern detection
  - Sensitive data redaction in console output
  - Optional auto-clear of clipboard for sensitive information
  - Safe hashing for stored samples

## 📋 Requirements

- Python 3.x
- Dependencies listed in `requirements.txt`

## 🔧 Installation

1. Clone the repository:
   ```
   git clone https://github.com/yourusername/whisperwallet.git
   cd whisperwallet
   ```

2. Create and activate a virtual environment:
   ```
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

## 💻 Usage

Run the main application:

```
python -m src.whisperwallet
```

### Main Menu Options:

1. **Run Clipboard Watcher**: Monitors clipboard for sensitive information
2. **View Logs**: Display recent detection logs
3. **Run Screenshot Watcher**: Periodically captures and analyzes screenshots
4. **Clean Old Screenshots**: Remove outdated screenshot files
5. **Exit**: Close the application

## ⚙️ Configuration

You can customize WhisperWallet by creating a `whisperwallet.config.json` file in the project root directory. This allows you to:

- Enable/disable specific detection patterns
- Adjust polling intervals
- Configure auto-clear behavior for sensitive data
- Set up custom actions for specific pattern matches

## 🔒 Privacy

WhisperWallet is designed with privacy in mind:
- All monitoring happens locally on your device
- No data is sent to external servers
- Optional configuration to store only hashed samples of detected sensitive information

## 📝 License

[Your License Here]

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.