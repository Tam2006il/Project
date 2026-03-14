// ════════════════════════════════════════════════════
// validation.js  —  Shared form & file validation
// ════════════════════════════════════════════════════

const Validate = {
  email    : v => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()),
  notEmpty : v => v.trim().length > 0,
  minLen   : (v, n) => v.length >= n,
  fileExt  : (name, exts) => exts.includes("." + name.split(".").pop().toLowerCase()),
  fileMB   : (bytes, max) => bytes / 1024 / 1024 <= max,
};

function fmtBytes(bytes) {
  if (bytes < 1024)       return bytes + " B";
  if (bytes < 1048576)    return (bytes / 1024).toFixed(1) + " KB";
  return (bytes / 1048576).toFixed(2) + " MB";
}
