# 🏥 Medical & Business Analytics Platform

A comprehensive platform combining **medical image analysis** with **business intelligence** powered by AI.

---

## 📋 Features

### 1. 🩻 Medical Image Analysis
- Automated detection of fractures and abnormalities in X-rays, CT scans, MRI, and ultrasounds
- Visual segmentation with bounding boxes
- Detailed medical analysis reports
- Supports: X-ray, CT, MRI, Ultrasound imaging

### 2. 🏢 Company Intelligence
- Real-time web research for company data
- Extracts: Industry, funding, employee size, location, website, LinkedIn
- Returns multiple companies matching search criteria

### 3. 👥 People Intelligence
- Discovers C-suite executives and decision makers
- Extracts verified contact information including emails
- LinkedIn profile integration
- Company-specific employee search

---

## 🛠️ Tech Stack

- **Backend**: Flask (Python)
- **Frontend**: Streamlit
- **AI Models**: 
  - Google Gemini 2.5 Flash (Medical Analysis)
  - Kimi AI (Business Intelligence)
- **APIs**: Moonshot AI for web search capabilities

---

## 📦 Installation

### Prerequisites
- Python 3.8+
- pip package manager

### Install Dependencies

```bash
pip install flask streamlit requests pillow google-generativeai openai
```

---

## ⚙️ Configuration

Edit `configs.py` and add your API keys:

```python
# Medical Image Analysis
GEMINI_API_KEY = "your-gemini-api-key-here"

# Business Intelligence
KIMI_API = "your-moonshot-api-key-here"
```

---

## 🚀 HOW TO RUN THE PROJECT

### ⚠️ IMPORTANT: Run BOTH servers simultaneously

You need **TWO terminal windows** running at the same time:

---

### 🔷 **STEP 1: Start the Backend API Server**

Open **Terminal 1** and run:

```bash
python app.py
```

✅ **Expected Output:**
```
 * Running on http://127.0.0.1:8000
 * Debug mode: on
```

⚠️ **Keep this terminal running!** Do not close it.

---

### 🔷 **STEP 2: Start the Streamlit Frontend**

Open **Terminal 2** (new terminal window) and run:

```bash
streamlit run streamlit_app.py
```

✅ **Expected Output:**
```
Local URL: http://localhost:8501
Network URL: http://192.168.x.x:8501
```

⚠️ **Keep this terminal running!** Do not close it.

---

### 🔷 **STEP 3: Access the Application**

The Streamlit app will automatically open in your browser at:

**🌐 http://localhost:8501**

If it doesn't open automatically, manually navigate to the URL shown in Terminal 2.

---

## 📱 Using the Application

### Tab 1: Medical Image Analysis
1. Upload an X-ray/CT/MRI image (JPG, PNG)
2. Click "🔍 Analyze"
3. View segmented image with detected abnormalities
4. Read the medical analysis report

### Tab 2: Company Data Search
1. Enter search query (e.g., "AI companies in Australia")
2. Click "🔍 Search"
3. View company details with funding, location, industry info

### Tab 3: People Data Search
1. Add company names (optional)
2. Enter search intent (e.g., "Find CEOs and founders")
3. Click "🔍 Search"
4. View employee details with emails and LinkedIn profiles

---

## 📁 Project Structure

```
├── app.py                      # Flask API backend
├── streamlit_app.py            # Streamlit frontend
├── configs.py                  # Configuration & API keys
├── company_details.py          # Company intelligence module
├── person_details.py           # People intelligence module
├── X_Ray_image_analyser.py     # Medical image analysis module
└── README.md                   # This file
```

---

## 🔧 API Endpoints

### Backend (http://127.0.0.1:8000)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/analyze` | POST | Analyze medical images |
| `/Company_data` | POST | Search company information |
| `/person_data` | POST | Search people information |

---

## ⚠️ Troubleshooting

### "Connection refused" error
- ✅ Make sure **both servers are running** (Flask + Streamlit)
- ✅ Check Flask is running on port **8000**
- ✅ Check Streamlit is running on port **8501**

### "API key not configured"
- ✅ Add valid API keys to `configs.py`
- ✅ Restart both servers after updating keys

### "No results found"
- ✅ Verify internet connection (web search required)
- ✅ Check API quota/limits
- ✅ Try different search queries

### Image analysis fails
- ✅ Ensure image is a valid medical scan
- ✅ Check Gemini API key is valid
- ✅ Image size should be reasonable (< 5MB)

---

## 📝 Notes

- **Medical Analysis**: Results are AI-generated and should be reviewed by medical professionals
- **Business Data**: Information is gathered from publicly available sources
- **Email Extraction**: Only returns publicly visible email addresses
- **Rate Limits**: API calls are rate-limited; avoid excessive requests

---

## 🤝 Support

For issues or questions:
1. Check the troubleshooting section
2. Verify all dependencies are installed
3. Ensure API keys are correctly configured
4. Check both terminal windows for error messages

---

## 📄 License

This project is provided as-is for educational and research purposes.

---

## 🎯 Quick Start Checklist

- [ ] Install Python dependencies
- [ ] Add API keys to `configs.py`
- [ ] Open Terminal 1 → Run `python app.py`
- [ ] Open Terminal 2 → Run `streamlit run streamlit_app.py`
- [ ] Open browser at `http://localhost:8501`
- [ ] Start using the application!

---

**⚡ Remember: Both servers (Flask + Streamlit) must run simultaneously for the application to work!**