// =======================================================
// HAMBURGER MENU TOGGLE & LOGS CARD
// =======================================================
document.addEventListener("DOMContentLoaded", () => {

  // --- NEW: Auto-start webcam ---
  const videoElement = document.getElementById('webcam-video');
  const loadingText = document.getElementById('camera-loading-text');

  async function startWebcam() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      videoElement.srcObject = stream;
      loadingText.style.display = 'none'; // Hide the loading text
    } catch (err) {
      console.error("Error accessing webcam: ", err);
      loadingText.textContent = "Camera access denied or unavailable.";
    }
  }

  // Start the webcam when the page loads
  startWebcam();


  // --- Hamburger Menu ---
  const toggleBtn = document.getElementById("menu-toggle");
  const panel = document.getElementById("dropdown-panel");

  if (toggleBtn && panel) {
    toggleBtn.addEventListener("click", () => {
      toggleBtn.classList.toggle("active");
      panel.classList.toggle("active");

      const expanded = panel.classList.contains("active");
      panel.setAttribute("aria-hidden", String(!expanded));
      toggleBtn.setAttribute("aria-expanded", String(expanded));
    });
  }

  // --- Logs Card ---
  const logsContent = document.querySelector('.logs-card .card-content');
  if (!logsContent) return;

  const MAX_LOGS = 12; // show only the latest logs

  async function fetchAndDisplayLogs() {
    logsContent.innerHTML = '<p>Loading logs...</p>';

    try {
      const response = await fetch('/api/logs');
      if (!response.ok) throw new Error('Network response was not ok');

      const data = await response.json();
      const logs = data.logs || [];

      logsContent.innerHTML = '';

      if (logs.length === 0) {
        logsContent.innerHTML = '<p>No recent activity.</p>';
        return;
      }

      // Keep only the latest MAX_LOGS entries and reverse to show latest on top
      logs.slice(-MAX_LOGS).reverse().forEach(log => {
        const logEntry = document.createElement('p');
        logEntry.innerHTML = `${log.time}, <strong>${log.camera}</strong>, <strong style="color: ${log.direction === 'IN' ? '#4CAF50' : '#F44336'}">${log.direction}</strong>`;
        logsContent.appendChild(logEntry);
      });

    } catch (err) {
      logsContent.innerHTML = '<p>Could not load logs.</p>';
      console.error('Failed to fetch logs:', err);
    }
  }

  fetchAndDisplayLogs();
  setInterval(fetchAndDisplayLogs, 5000);

  // =======================================================
  // ✅ Active Alerts Auto Update
  // =======================================================
  const alertsContent = document.querySelector('.alerts-card .card-content');
  if (alertsContent) {
    async function fetchAndDisplayAlerts() {
      try {
        const response = await fetch('/api/active_alerts');
        if (!response.ok) throw new Error('Network response was not ok');

        const data = await response.json();
        const alerts = data.alerts || [];
        alertsContent.innerHTML = '';

        if (alerts.length === 0) {
          alertsContent.innerHTML = '<p>No active alerts.</p>';
          return;
        }

        alerts.slice(-10).reverse().forEach(alert => {
          const alertItem = document.createElement('div');
          alertItem.className = 'alert-item';
          alertItem.innerHTML = `
            <span class="alert-badge warning"><i class="fas fa-exclamation-triangle"></i></span>
            <span style="color:red; font-weight:bold;">${alert}</span>
          `;
          alertsContent.appendChild(alertItem);
        });
      } catch (err) {
        console.error('Failed to fetch alerts:', err);
      }
    }

    fetchAndDisplayAlerts();
    setInterval(fetchAndDisplayAlerts, 5000);
  }
});