// static/js/main.js

/**
 * Copy given text to clipboard.
 * @param {string} text 
 */
function copyToClipboard(text) {
  if (!navigator.clipboard) {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.position = 'fixed';
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    try { document.execCommand('copy'); } catch (err) { console.error(err); }
    document.body.removeChild(textarea);
  } else {
    navigator.clipboard.writeText(text).catch(err => console.error(err));
  }
}

/**
 * Share text/url via WhatsApp
 */
function shareOnWhatsApp(text) {
  const url = `https://api.whatsapp.com/send?text=${encodeURIComponent(text)}`;
  window.open(url, '_blank');
}

/**
 * Share url via Facebook
 */
function shareOnFacebook(url) {
  const shareUrl = `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`;
  window.open(shareUrl, '_blank');
}

//for dashboard
/*fetch("http://localhost:5000/dashboard/create_event", {
    method: "POST",
    body: new FormData(eventForm)
})
.then(res => res.json())
.then(data => {
    if (data.redirect_url) {
        window.location.href = data.redirect_url;  // 🔥 actually open dashboard
    }
})
.catch(err => console.error(err));
*/

document.getElementById("createEventForm").addEventListener("submit", function(e) {
    e.preventDefault();

    const eventName = document.getElementById("eventName").value;
    const eventDate = document.getElementById("eventDate").value;
    const eventTime = document.getElementById("eventTime").value;
    const eventLocation = document.getElementById("eventLocation").value;

    fetch("/create_event", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            name: eventName,
            date: eventDate,
            time: eventTime,
            location: eventLocation
        })
    })
    .then(res => res.json())
    .then(data => {
        console.log(data); // Debugging

        // ✅ update dashboard button to point to THIS event
        document.getElementById("dashboardBtn").href = data.dashboard_url;

        // ✅ show RSVP link
        document.getElementById("linksSection").innerHTML = `
            <p>✅ Event Created Successfully!</p>
            <p>Share RSVP link with guests:</p>
            <input type="text" id="rsvpLink" value="${data.rsvp_url}" readonly style="width:80%">
            <button onclick="copyRSVP()">Copy RSVP Link</button>
        `;
    });
});

function copyRSVP() {
    const input = document.getElementById("rsvpLink");
    input.select();
    input.setSelectionRange(0, 99999); // for mobile
    document.execCommand("copy");
    alert("RSVP link copied!");
}




/*fetch("/create_event", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    name: document.getElementById("name").value,
    date: document.getElementById("date").value,
    time: document.getElementById("time").value,
    location: document.getElementById("location").value
  })
})
.then(res => res.json())
.then(data => {
  console.log(data); // Debugging

        // ✅ update dashboard button to point to THIS event
        document.getElementById("dashboardBtn").href = data.dashboard_url;

        // ✅ show RSVP link
        document.getElementById("linksSection").innerHTML = `
            <p>✅ Event Created Successfully!</p>
            <p>Share RSVP link with guests:</p>
            <input type="text" id="rsvpLink" value="${data.rsvp_url}" readonly style="width:80%">
            <button onclick="copyRSVP()">Copy RSVP Link</button>
        `;
});
function copyRSVP() {
    const input = document.getElementById("rsvpLink");
    input.select();
    input.setSelectionRange(0, 99999); // for mobile
    document.execCommand("copy");
    alert("RSVP link copied!");
}
if (data.redirect_url) {
    window.location.href = data.redirect_url;  // 🔑 Redirect to dashboard
    // ALSO store RSVP link somewhere (localStorage, modal, copy to clipboard, etc.)
    //localStorage.setItem("last_rsvp_url", data.rsvp_url);
    // Show RSVP + Dashboard buttons*/