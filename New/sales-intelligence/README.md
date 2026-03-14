# 📊 Smart Sales Intelligence Platform

A full-stack retail intelligence system — upload Excel sales data, run ML analysis,
and receive instant WhatsApp insights.

---

## 📁 Project Structure

```
sales-intelligence/
│
├── smart-sales-frontend/           ← Open in browser directly
│   ├── index.html                  ← Landing page
│   ├── login.html                  ← Login form
│   ├── upload.html                 ← Upload + results page
│   ├── css/style.css
│   └── js/
│       ├── auth.js                 ← Login, session, logout
│       ├── upload.js               ← File upload + backend fetch + UI rendering
│       └── validation.js           ← Shared validation helpers
│
└── smart-sales-backend/            ← Python Flask API
    ├── app.py                      ← Main Flask server (port 5000)
    ├── ml_service.py               ← Your ML code — wrapped for Flask
    ├── analysis_service.py         ← ML results → NLP WhatsApp message
    ├── whatsapp_service.py         ← WhatsApp Cloud API sender
    ├── requirements.txt
    └── uploads/                    ← Uploaded Excel files stored here
```

---

## ⚡ Quick Start (VS Code)

### Step 1 — Open project in VS Code
```
File → Open Folder → select "sales-intelligence"
```

### Step 2 — Install backend dependencies
Open a terminal in VS Code and run:
```bash
cd smart-sales-backend
pip install -r requirements.txt
```

### Step 3 — Configure WhatsApp credentials
Open `whatsapp_service.py` and fill in:
```python
ACCESS_TOKEN    = "YOUR_ACCESS_TOKEN"    # From Meta Developer Console
PHONE_NUMBER_ID = "1013099101888600"     # Your WhatsApp Business Phone Number ID
RECIPIENT       = "91XXXXXXXXXX"         # Retailer's number (no +, with country code)
```
Get your credentials at: https://developers.facebook.com/apps/

### Step 4 — Start Flask backend
```bash
python app.py
```
You should see:
```
Smart Sales Intelligence Backend
Running on http://localhost:5000
```

### Step 5 — Open the frontend
Open `smart-sales-frontend/index.html` in your browser (just double-click it).

---

## 🔑 Demo Login
| Field    | Value                  |
|----------|------------------------|
| Email    | demo@smartsales.com    |
| Password | demo1234               |

---

## 📋 Excel File Format (3 Sheets Required)

### Sheet 1: sales
| sales_id | date       | invoice | productname | selling | noofproduct | sales |
|----------|------------|---------|-------------|---------|-------------|-------|
| S001     | 2026-03-10 | INV101  | Rice        | 60      | 5           | 300   |

### Sheet 2: stock
| Date       | salesID | Productname | StockLevel |
|------------|---------|-------------|------------|
| 2026-03-10 | S001    | Rice        | 100        |

### Sheet 3: product
| Product Id | product name | costprice |
|------------|--------------|-----------|
| P101       | Rice         | 50        |

---

## 🔄 Full System Flow

```
1. Retailer logs in (login.html)
          ↓
2. Uploads Excel file (upload.html)
          ↓
3. Frontend → POST http://localhost:5000/upload
          ↓
4. Flask reads 3 sheets with pandas
          ↓
5. ml_service.py runs ML prediction:
   ├── Module 1: Sales Factor Analysis (RandomForest)
   ├── Module 2: Product Trend Analysis (LinearRegression)
   ├── Module 3: Stock Recommendations
   └── Forecaster: Tomorrow's Sales (GradientBoosting)
          ↓
6. analysis_service.py builds NLP WhatsApp message
          ↓
7. whatsapp_service.py sends message via Meta Cloud API
          ↓
8. Flask returns JSON → Frontend renders results
   ├── Revenue summary cards
   ├── Stock recommendation table
   ├── Trend summary
   └── WhatsApp chat simulation
```

---

## 🛠 Tech Stack

| Layer     | Technology                              |
|-----------|-----------------------------------------|
| Frontend  | HTML5, CSS3, Vanilla JavaScript         |
| Backend   | Python 3, Flask, Flask-CORS             |
| ML Models | RandomForest, GradientBoosting, Ridge   |
| Data      | Pandas, NumPy, scikit-learn, OpenPyXL   |
| Messaging | WhatsApp Cloud API (Meta Graph API v19) |

---

*Final Year Project — Sales Intelligence Platform*
