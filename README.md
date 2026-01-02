# Amazon KDP Book Cover Creator

A browser-based web application for creating professional Amazon KDP book covers with template support, front/back image upload, spine customization, and high-quality PDF export (300+ DPI).

![KDP Cover Creator](https://img.shields.io/badge/KDP-Cover%20Creator-blue)
![Python](https://img.shields.io/badge/Python-3.11+-green)
![Flask](https://img.shields.io/badge/Flask-3.0+-orange)

## 🚀 Features

- 📁 **Template Upload** - Auto-detect dimensions from KDP cover templates
- 📷 **Front/Back Cover Upload** - Drag-and-drop with live preview  
- 🎨 **Spine Customization** - Color picker + optional spine text
- 📐 **All KDP Sizes** - Pre-configured Amazon sizes + custom dimensions
- 📥 **300 DPI PDF Export** - Print-ready high-quality output

## 🖼️ Screenshot

The application features a modern dark theme with glassmorphism effects.

## 🛠️ Tech Stack

- **Backend**: Python, Flask, Pillow, ReportLab
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **PDF Generation**: ReportLab (300 DPI)

## 📦 Installation

### Local Development

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/kdp-book-creator.git
cd kdp-book-creator

# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## 📖 How to Use

1. **Select Book Size** - Choose from Amazon KDP standard sizes or enter custom dimensions
2. **Upload Images** - Drag and drop your front and back cover images
3. **Customize Spine** - Pick a spine color and optionally add text
4. **Download PDF** - Get your 300 DPI print-ready cover

## 🌐 Deployment

This app is deployed on Render. You can deploy your own instance:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy)

## 📋 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main application page |
| `/api/kdp-sizes` | GET | Get available book sizes |
| `/api/upload-template` | POST | Upload template image |
| `/api/upload-front` | POST | Upload front cover |
| `/api/upload-back` | POST | Upload back cover |
| `/api/generate-preview` | POST | Generate preview |
| `/api/generate-pdf` | POST | Download PDF |

## 📄 License

MIT License - Feel free to use and modify!

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
