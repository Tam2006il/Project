"""
app.py
───────
Main Flask backend server for Smart Sales Intelligence Platform.

Workflow:
  POST /upload
    1. Receive Excel file
    2. Save to uploads/
    3. Read 3 sheets (sales, stock, product)
    4. Pass to ML model → get predictions
    5. Convert to NLP WhatsApp message
    6. Send via WhatsApp Cloud API
    7. Return JSON response to frontend
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import os
import traceback

from ml_service       import run_ml_prediction
from analysis_service import build_whatsapp_message, build_summary_dict
from whatsapp_service import send_whatsapp_message

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {".xlsx", ".xls"}


def allowed_file(filename):
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


# ─────────────────────────────────────────────────────────────────────────────
# Health check
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/", methods=["GET"])
def index():
    return jsonify({"status": "Smart Sales Backend is running ✅", "version": "2.0"})


# ─────────────────────────────────────────────────────────────────────────────
# POST /upload  — Main endpoint
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/upload", methods=["POST"])
def upload_file():

    # ── 1. Validate file presence ─────────────────────────────────────────
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded. Please attach an Excel file."}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Invalid file type. Please upload an .xlsx or .xls file."}), 400

    # ── 2. Save file ──────────────────────────────────────────────────────
    filename = file.filename
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    print(f"\n[INFO] File saved: {filepath}")

    # ── 3. Read Excel sheets ──────────────────────────────────────────────
    try:
        xl = pd.ExcelFile(filepath)
        sheet_names = [s.lower().strip() for s in xl.sheet_names]

        # Find the three required sheets (flexible matching)
        def find_sheet(keyword):
            for i, name in enumerate(sheet_names):
                if keyword in name:
                    return xl.sheet_names[i]
            return None

        sales_sheet   = find_sheet("sale")
        stock_sheet   = find_sheet("stock")
        product_sheet = find_sheet("product")

        if not sales_sheet:
            return jsonify({"error": "Could not find a 'sales' sheet in the Excel file."}), 400
        if not stock_sheet:
            return jsonify({"error": "Could not find a 'stock' sheet in the Excel file."}), 400
        if not product_sheet:
            return jsonify({"error": "Could not find a 'product' sheet in the Excel file."}), 400

        sales_df   = xl.parse(sales_sheet)
        stock_df   = xl.parse(stock_sheet)
        product_df = xl.parse(product_sheet)

        print(f"[INFO] Sheets read — sales: {len(sales_df)} rows, "
              f"stock: {len(stock_df)} rows, product: {len(product_df)} rows")

    except Exception as e:
        print(f"[ERROR] Failed to read Excel: {e}")
        return jsonify({"error": f"Failed to read Excel file: {str(e)}"}), 400

    # ── 4. Run ML prediction ──────────────────────────────────────────────
    try:
        print("[INFO] Running ML prediction...")
        ml_results = run_ml_prediction(sales_df, stock_df, product_df)
        print("[INFO] ML prediction complete.")
    except Exception as e:
        print(f"[ERROR] ML prediction failed:\n{traceback.format_exc()}")
        return jsonify({"error": f"ML prediction failed: {str(e)}"}), 500

    # ── 5. Build NLP WhatsApp message ─────────────────────────────────────
    try:
        whatsapp_message = build_whatsapp_message(ml_results, filename=filename)
        summary          = build_summary_dict(ml_results)
        print("[INFO] WhatsApp message built.")
    except Exception as e:
        print(f"[ERROR] Message build failed: {e}")
        return jsonify({"error": f"Failed to build message: {str(e)}"}), 500

    # ── 6. Send WhatsApp message ──────────────────────────────────────────
    try:
        wa_response = send_whatsapp_message(whatsapp_message)
        print(f"[INFO] WhatsApp response: {wa_response}")
    except Exception as e:
        wa_response = {"error": str(e)}
        print(f"[WARNING] WhatsApp send failed: {e}")

    # ── 7. Return response to frontend ────────────────────────────────────
    return jsonify({
        "status"             : "success",
        "message"            : "File uploaded, ML analysis complete, and WhatsApp notification sent.",
        "filename"           : filename,
        "summary"            : summary,
        "whatsapp_message"   : whatsapp_message,
        "whatsapp_api_response": wa_response,
    })


if __name__ == "__main__":
    print("\n" + "="*50)
    print("  Smart Sales Intelligence Backend")
    print("  Running on http://localhost:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
