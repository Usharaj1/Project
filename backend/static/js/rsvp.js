// static/js/rsvp.js

document.addEventListener('DOMContentLoaded', () => {
  const eventId = document.body.dataset.eventId; // set data-event-id in HTML <body>
  const form = document.getElementById('rsvpForm');
  const qrSection = document.getElementById('qrSection');
  const qrContainer = document.getElementById('qrContainer');
  const downloadQR = document.getElementById('downloadQR');
  const shareWhatsBtn = document.getElementById('shareWhatsBtn');
  const scanInfo = document.getElementById('scanInfo');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      guest_name: document.getElementById('guest_name').value,
      attendees_count: document.getElementById('attendees_count').value
    };

    try {
      const res = await fetch(`/submit_rsvp/${eventId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const json = await res.json();
      if (res.ok) {
        qrSection.style.display = 'block';
        const img = document.createElement('img');
        img.alt = 'QR Code';
        img.style.maxWidth = '300px';
        img.src = `data:image/png;base64,${json.qr_code}`;
        qrContainer.innerHTML = '';
        qrContainer.appendChild(img);

        downloadQR.onclick = () => {
          const a = document.createElement('a');
          a.href = img.src;
          a.download = `rsvp-${eventId}.png`;
          document.body.appendChild(a);
          a.click();
          a.remove();
        };

        shareWhatsBtn.onclick = () => {
          const checkinUrl = json.checkin_url || `${location.origin}/checkin/${json.guest_id}`;
          shareOnWhatsApp(`My RSVP: ${checkinUrl}`);
        };

        scanInfo.textContent = `Scans allowed: ${json.scans_left ?? payload.attendees_count}`;
      } else {
        alert(json.message || 'Failed to submit RSVP');
      }
    } catch (err) {
      console.error(err);
      alert('Network or server error.');
    }
  });
});
