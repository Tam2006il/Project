// ════════════════════════════════════════════════════
// upload.js  —  File upload + ML results + WhatsApp sim
// ════════════════════════════════════════════════════

const BACKEND = "http://localhost:5000/upload";
const ALLOWED = [".xlsx", ".xls"];
const MAX_MB  = 20;

let pickedFile = null;

// ── Column guide data ─────────────────────────────────
const SHEET_COLS = {
  sales  : ["sales_id", "date", "invoice", "productname", "selling", "noofproduct", "sales"],
  stock  : ["Date", "salesID", "Productname", "StockLevel"],
  product: ["Product Id", "product name", "costprice"],
};

// ── Init ──────────────────────────────────────────────
function initUpload() {
  const dropZone  = document.getElementById("dropZone");
  const fileInput = document.getElementById("fileInput");
  const browseBtn = document.getElementById("browseLink");
  const removeBtn = document.getElementById("fpRemove");
  const uploadBtn = document.getElementById("uploadBtn");

  if (!dropZone) return;

  // Click to browse
  dropZone.addEventListener("click", e => {
    if (!removeBtn?.contains(e.target)) fileInput.click();
  });
  if (browseBtn) browseBtn.addEventListener("click", e => { e.stopPropagation(); fileInput.click(); });

  // File input change
  fileInput.addEventListener("change", e => { if (e.target.files[0]) selectFile(e.target.files[0]); });

  // Drag events
  dropZone.addEventListener("dragover", e => { e.preventDefault(); dropZone.classList.add("drag-over"); });
  dropZone.addEventListener("dragleave", e => { if (!dropZone.contains(e.relatedTarget)) dropZone.classList.remove("drag-over"); });
  dropZone.addEventListener("drop", e => {
    e.preventDefault(); dropZone.classList.remove("drag-over");
    if (e.dataTransfer.files[0]) selectFile(e.dataTransfer.files[0]);
  });

  if (removeBtn) removeBtn.addEventListener("click", e => { e.stopPropagation(); clearFile(); });
  if (uploadBtn) uploadBtn.addEventListener("click", doUpload);

  // Column guide tabs
  document.querySelectorAll(".cg-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".cg-tab").forEach(t => t.classList.remove("active"));
      tab.classList.add("active");
      renderColGuide(tab.dataset.sheet);
    });
  });
  renderColGuide("sales"); // default
}

// ── File selection ────────────────────────────────────
function selectFile(file) {
  clearError();
  const ext = "." + file.name.split(".").pop().toLowerCase();

  if (!ALLOWED.includes(ext)) {
    showError(`❌ Unsupported type "${ext}". Upload .xlsx or .xls.`); return;
  }
  if (!Validate.fileMB(file.size, MAX_MB)) {
    showError(`❌ File too large (${fmtBytes(file.size)}). Max ${MAX_MB} MB.`); return;
  }

  pickedFile = file;

  const preview = document.getElementById("filePreview");
  const fpName  = document.getElementById("fpName");
  const fpSize  = document.getElementById("fpSize");
  const dropZone= document.getElementById("dropZone");

  if (preview && fpName && fpSize) {
    fpName.textContent = file.name;
    fpSize.textContent = fmtBytes(file.size) + " · " + ext.replace(".", "").toUpperCase();
    preview.classList.add("show");
  }
  if (dropZone) dropZone.style.borderColor = "rgba(62,207,142,0.5)";

  const uploadBtn = document.getElementById("uploadBtn");
  if (uploadBtn) uploadBtn.disabled = false;
}

function clearFile() {
  pickedFile = null;
  const fi = document.getElementById("fileInput");
  const fp = document.getElementById("filePreview");
  const ub = document.getElementById("uploadBtn");
  const dz = document.getElementById("dropZone");
  if (fi) fi.value = "";
  if (fp) fp.classList.remove("show");
  if (ub) ub.disabled = true;
  if (dz) dz.style.borderColor = "";
  clearError();
}

// ── Upload to Flask backend ───────────────────────────
async function doUpload() {
  if (!pickedFile) { showError("⚠️ Please select an Excel file first."); return; }

  const uploadBtn    = document.getElementById("uploadBtn");
  const progressWrap = document.getElementById("progressWrap");
  const progressFill = document.getElementById("progressFill");
  const progressPct  = document.getElementById("progressPct");
  const uploadArea   = document.getElementById("uploadArea");
  const successPanel = document.getElementById("successPanel");

  clearError();
  uploadBtn.disabled   = true;
  uploadBtn.innerHTML  = "⏳ Uploading...";
  progressWrap.classList.add("show");

  // Fake progress while waiting
  let pct = 0;
  const timer = setInterval(() => {
    if (pct < 80) {
      pct += Math.random() * 15 + 3;
      progressFill.style.width  = Math.min(pct, 80) + "%";
      if (progressPct) progressPct.textContent = Math.min(Math.round(pct), 80) + "%";
    }
  }, 220);

  try {
    const fd = new FormData();
    fd.append("file", pickedFile);

    const res  = await fetch(BACKEND, { method: "POST", body: fd });
    clearInterval(timer);

    progressFill.style.width = "100%";
    if (progressPct) progressPct.textContent = "100%";

    const data = await res.json();

    if (!res.ok) {
      uploadBtn.disabled   = false;
      uploadBtn.innerHTML  = "📤 Upload & Analyze";
      progressWrap.classList.remove("show");
      progressFill.style.width = "0%";
      showError("❌ " + (data.error || "Upload failed. Try again."));
      return;
    }

    // ── Success ──────────────────────────────────────
    setTimeout(() => {
      uploadArea.style.display = "none";
      successPanel.classList.add("show");

      renderSummary(data.summary || {});
      renderStockTable(data.summary?.stock_recommendations || []);
      renderTrends(data.summary?.all_trends || []);

      // WhatsApp simulation
      setTimeout(() => {
        const waSection = document.getElementById("waSection");
        if (waSection) waSection.style.display = "block";
        runWhatsAppSim(data.whatsapp_message || "");
      }, 700);

    }, 400);

  } catch (err) {
    clearInterval(timer);
    uploadBtn.disabled   = false;
    uploadBtn.innerHTML  = "📤 Upload & Analyze";
    progressWrap.classList.remove("show");
    progressFill.style.width = "0%";
    showError("🔌 Cannot reach the backend. Make sure Flask is running on http://localhost:5000");
    console.error("[Upload]", err);
  }
}

// ── Render helpers ────────────────────────────────────
function renderSummary(s) {
  setText("sumRevenue",  s.total_sales ? "₹" + s.total_sales.toLocaleString("en-IN") : "—");
  setText("sumUnits",    s.total_units ?? "—");
  setText("sumDir",      s.direction   ?? "—");
  setText("sumForecast", s.predicted_tomorrow ? "₹" + Number(s.predicted_tomorrow).toLocaleString("en-IN") : "—");
  setText("sumCritical", s.critical_stock ?? 0);
  setText("sumWarning",  s.warning_stock  ?? 0);
  setText("sumTopProducts", (s.top_products || []).join(", ") || "—");

  // Color direction
  const dirEl = document.getElementById("sumDir");
  if (dirEl) {
    dirEl.className = "sum-value " + (s.direction === "HIGH" ? "green" : "red");
  }
}

function renderStockTable(recs) {
  const tbody = document.getElementById("stockTbody");
  if (!tbody) return;

  if (!recs.length) {
    tbody.innerHTML = "<tr><td colspan='5' style='text-align:center;color:var(--text-3)'>No data</td></tr>";
    return;
  }

  tbody.innerHTML = recs.map(r => {
    const riskCls = r.risk === "CRITICAL" ? "risk-critical" : (r.risk === "WARNING" ? "risk-warning" : "risk-safe");
    return `<tr>
      <td><strong>${r.product}</strong></td>
      <td>${r.current_stock}</td>
      <td>${r.days_left}</td>
      <td>${r.order_qty}</td>
      <td><span class="risk-badge ${riskCls}">${r.risk}</span></td>
    </tr>`;
  }).join("");
}

function renderTrends(trends) {
  const list = document.getElementById("trendList");
  if (!list) return;

  const top = trends.slice(0, 8);
  if (!top.length) { list.innerHTML = "<div style='color:var(--text-3);font-size:0.8rem'>No data</div>"; return; }

  list.innerHTML = top.map(t => {
    const cls   = t.direction === "Rising" ? "dir-rising" : (t.direction === "Falling" ? "dir-falling" : "dir-stable");
    const emoji = t.direction === "Rising" ? "📈" : (t.direction === "Falling" ? "📉" : "➡️");
    return `<div class="trend-row">
      <span class="trend-name">${t.product}</span>
      <span class="trend-dir ${cls}">${emoji} ${t.direction}</span>
      <span class="trend-avg">${t.avg_qty} /day</span>
    </div>`;
  }).join("");
}

function renderColGuide(sheet) {
  const cols = SHEET_COLS[sheet] || [];
  const el   = document.getElementById("cgCols");
  if (!el) return;
  el.innerHTML = cols.map(c => `<span class="cg-col">${c}</span>`).join("");
}

// ── WhatsApp simulation ───────────────────────────────
function runWhatsAppSim(message) {
  const typingEl  = document.getElementById("waTyping");
  const messageEl = document.getElementById("waMessage");
  const tsEl      = document.getElementById("waTs");

  if (!typingEl || !messageEl) return;
  typingEl.style.display = "flex";

  setTimeout(() => {
    typingEl.style.display = "none";
    messageEl.textContent  = message;
    messageEl.classList.add("show");
    const now = new Date();
    if (tsEl) tsEl.textContent = now.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }) + " ✓✓";
    setTimeout(() => messageEl.scrollIntoView({ behavior: "smooth", block: "nearest" }), 300);
  }, 3000);
}

// ── Error helpers ─────────────────────────────────────
function showError(msg) {
  const el = document.getElementById("uploadError");
  if (!el) return;
  el.textContent = msg;
  el.className   = "alert alert-error show";
}
function clearError() {
  const el = document.getElementById("uploadError");
  if (el) el.classList.remove("show");
}
function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val;
}

// ── Init on DOM ready ─────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  if (document.body.dataset.page === "upload") initUpload();
});
