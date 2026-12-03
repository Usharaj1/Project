// static/js/checkin.js

let stream = null;
let scanning = false;
let scanInterval = null;

async function validateCheckin(idOrUrl) {
  let guestId = idOrUrl.trim();
  try {
    const u = new URL(guestId);
    guestId = u.pathname.split('/').filter(Boolean).pop();
  } catch (_) {}
  if (!guestId) { alert('No guest id supplied'); return; }

  try {
    const res = await fetch(`/checkin/${guestId}`, { method: 'GET' });
    const json = await res.json();
    const checkResult = document.getElementById('checkResult');
    const checkResultText = document.getElementById('checkResultText');
    checkResult.style.display = 'block';
    checkResultText.textContent = JSON.stringify(json, null, 2);
  } catch (err) {
    console.error(err);
    alert('Server error while validating check-in');
  }
}

function stopCamera() {
  if (stream) {
    stream.getTracks().forEach(t => t.stop());
  }
  scanning = false;
  document.getElementById('startScan').disabled = false;
  document.getElementById('stopScan').disabled = true;
  document.getElementById('scanStatus').textContent = 'Stopped';
  if (scanInterval) cancelAnimationFrame(scanInterval);
}

function tick(video, canvas) {
  if (!scanning) return;
  if (video.readyState === video.HAVE_ENOUGH_DATA) {
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const code = jsQR(imageData.data, imageData.width, imageData.height, { inversionAttempts: "attemptBoth" });
    if (code) {
      document.getElementById('scanStatus').textContent = 'QR detected: ' + code.data;
      scanning = false;
      stopCamera();
      validateCheckin(code.data);
      return;
    } else {
      document.getElementById('scanStatus').textContent = 'Scanning...';
    }
  }
  scanInterval = requestAnimationFrame(() => tick(video, canvas));
}

document.addEventListener('DOMContentLoaded', () => {
  const guestInput = document.getElementById('guestInput');
  const checkBtn = document.getElementById('checkBtn');
  const video = document.getElementById('video');
  const canvas = document.getElementById('canvas');
  const startScan = document.getElementById('startScan');
  const stopScanBtn = document.getElementById('stopScan');

  checkBtn.addEventListener('click', () => {
    validateCheckin(guestInput.value);
  });

  startScan.addEventListener('click', async () => {
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      video.srcObject = stream;
      startScan.disabled = true;
      stopScanBtn.disabled = false;
      scanning = true;
      document.getElementById('scanStatus').textContent = 'Scanning...';
      requestAnimationFrame(() => tick(video, canvas));
    } catch (err) {
      console.error(err);
      alert('Unable to access camera.');
    }
  });

  stopScanBtn.addEventListener('click', () => {
    stopCamera();
  });

  window.addEventListener('beforeunload', () => {
    if (stream) stream.getTracks().forEach(t => t.stop());
  });
});
