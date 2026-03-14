// ════════════════════════════════════════════════════
// auth.js  —  Login, session, logout
// ════════════════════════════════════════════════════

const SESSION_KEY = "smartsales_session";

// Demo credentials (replace with real auth when backend is ready)
const DEMO_USERS = [
  { email: "demo@smartsales.com", password: "demo1234",  name: "Demo Retailer" },
  { email: "retailer@store.com",  password: "pass1234",  name: "Store Manager" },
];

// ── Session helpers ───────────────────────────────────
function setSession(user) {
  sessionStorage.setItem(SESSION_KEY, JSON.stringify({
    name     : user.name,
    email    : user.email,
    loginTime: new Date().toISOString(),
  }));
}

function getSession() {
  try {
    const raw = sessionStorage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch { return null; }
}

function clearSession() {
  sessionStorage.removeItem(SESSION_KEY);
}

function requireAuth() {
  const session = getSession();
  if (!session) { window.location.href = "login.html"; return null; }
  return session;
}

// ── Populate user name anywhere on page ───────────────
function fillUserName() {
  const session = getSession();
  if (!session) return;
  document.querySelectorAll("[data-user-name]").forEach(el => el.textContent = session.name);
  document.querySelectorAll("[data-user-email]").forEach(el => el.textContent = session.email);
}

// ── Login page ────────────────────────────────────────
function initLogin() {
  if (getSession()) { window.location.href = "upload.html"; return; }

  const form      = document.getElementById("loginForm");
  const emailInp  = document.getElementById("email");
  const passInp   = document.getElementById("password");
  const toggleBtn = document.getElementById("passToggle");
  const alertEl   = document.getElementById("formAlert");
  const submitBtn = document.getElementById("submitBtn");

  if (!form) return;

  // Show / hide password
  if (toggleBtn) {
    toggleBtn.addEventListener("click", () => {
      const show = passInp.type === "password";
      passInp.type = show ? "text" : "password";
      toggleBtn.textContent = show ? "🙈" : "👁️";
    });
  }

  // Clear errors on type
  emailInp.addEventListener("input", () => clearFieldErr("email"));
  passInp.addEventListener("input",  () => clearFieldErr("password"));

  form.addEventListener("submit", e => {
    e.preventDefault();
    doLogin(emailInp, passInp, alertEl, submitBtn);
  });
}

function doLogin(emailInp, passInp, alertEl, submitBtn) {
  const email = emailInp.value.trim();
  const pass  = passInp.value;
  let ok = true;

  hideAlert(alertEl);
  clearFieldErr("email");
  clearFieldErr("password");

  if (!email) { showFieldErr("email", "Email is required"); ok = false; }
  else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { showFieldErr("email", "Enter a valid email"); ok = false; }

  if (!pass)  { showFieldErr("password", "Password is required"); ok = false; }
  else if (pass.length < 6) { showFieldErr("password", "Password must be at least 6 characters"); ok = false; }

  if (!ok) return;

  submitBtn.disabled    = true;
  submitBtn.textContent = "Signing in...";

  setTimeout(() => {
    const user = DEMO_USERS.find(u => u.email === email && u.password === pass);
    if (user) {
      setSession(user);
      submitBtn.textContent = "✓ Redirecting...";
      setTimeout(() => window.location.href = "upload.html", 500);
    } else {
      submitBtn.disabled    = false;
      submitBtn.textContent = "Sign In";
      showAlert(alertEl, "error", "⚠️ Incorrect email or password. Use demo@smartsales.com / demo1234");
      emailInp.classList.add("error");
      passInp.classList.add("error");
    }
  }, 800);
}

// ── Protected pages ───────────────────────────────────
function initProtected() {
  const session = requireAuth();
  if (!session) return null;

  fillUserName();

  document.querySelectorAll("[data-logout]").forEach(btn => {
    btn.addEventListener("click", () => {
      clearSession();
      window.location.href = "index.html";
    });
  });

  return session;
}

// ── Scroll-based navbar shadow ───────────────────────
function initNavbar() {
  const nav = document.querySelector(".navbar");
  if (!nav) return;
  window.addEventListener("scroll", () => {
    nav.style.boxShadow = window.scrollY > 10 ? "0 4px 30px rgba(0,0,0,0.4)" : "none";
  });
}

// ── Intersection observer reveals ────────────────────
function initReveal() {
  const els = document.querySelectorAll(".reveal");
  if (!els.length) return;
  const io = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add("visible"); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  els.forEach(el => io.observe(el));
}

// ── Field error helpers ───────────────────────────────
function showFieldErr(id, msg) {
  const inp = document.getElementById(id);
  const err = document.getElementById(id + "Err");
  if (inp) inp.classList.add("error");
  if (err) { err.textContent = "⚠ " + msg; err.classList.add("show"); }
}

function clearFieldErr(id) {
  const inp = document.getElementById(id);
  const err = document.getElementById(id + "Err");
  if (inp) inp.classList.remove("error");
  if (err) err.classList.remove("show");
}

function showAlert(el, type, msg) {
  if (!el) return;
  el.textContent = msg;
  el.className = "alert alert-" + type + " show";
}

function hideAlert(el) { if (el) el.classList.remove("show"); }

// ── Auto-init ─────────────────────────────────────────
document.addEventListener("DOMContentLoaded", () => {
  initNavbar();
  initReveal();
  const page = document.body.dataset.page;
  if (page === "login")  initLogin();
  if (page === "upload") initProtected();
});
