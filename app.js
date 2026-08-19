let player = null;
let ws = null;
const statusEl = document.getElementById('status');
const activeButtons = new Map();

function connect() {
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
  ws = new WebSocket(`${protocol}//${location.hostname}:8081`);

  ws.onopen = () => {
    statusEl.textContent = 'Connected — waiting for player assignment...';
  };

  ws.onmessage = (event) => {
    let msg;
    try {
      msg = JSON.parse(event.data);
    } catch {
      return;
    }

    if (msg.type === 'assign') {
      player = msg.player;
      statusEl.textContent = `You are Player ${player}`;
      showPlayer(player);
    } else if (msg.type === 'error') {
      statusEl.textContent = msg.message;
    }
  };

  ws.onclose = () => {
    player = null;
    activeButtons.clear();
    statusEl.textContent = 'Disconnected — reconnecting...';
    hidePlayers();
    setTimeout(connect, 2000);
  };

  ws.onerror = () => {
    statusEl.textContent = 'Connection error — retrying...';
  };
}

function showPlayer(p) {
  hidePlayers();
  const section = document.getElementById(`player${p}`);
  if (section) {
    section.classList.remove('hidden');
  }
}

function hidePlayers() {
  document.querySelectorAll('.player').forEach((el) => el.classList.add('hidden'));
}

function send(button, state) {
  if (player === null || !ws || ws.readyState !== WebSocket.OPEN) return;
  ws.send(JSON.stringify({ player, button, state }));
}

function validButton(btn) {
  if (player === null) return false;
  const section = btn.closest('.player');
  return section && section.id === `player${player}`;
}

function onTouchStart(e) {
  for (const touch of e.changedTouches) {
    const target = touch.target;
    if (!target || typeof target.closest !== 'function') continue;

    const btn = target.closest('[data-button]');
    if (!btn || !validButton(btn)) continue;

    activeButtons.set(touch.identifier, btn);
    send(btn.dataset.button, 'down');
  }
  e.preventDefault();
}

function onTouchEnd(e) {
  for (const touch of e.changedTouches) {
    const btn = activeButtons.get(touch.identifier);
    if (btn) {
      send(btn.dataset.button, 'up');
      activeButtons.delete(touch.identifier);
    }
  }
  e.preventDefault();
}

document.addEventListener('touchstart', onTouchStart, { passive: false });
document.addEventListener('touchend', onTouchEnd, { passive: false });
document.addEventListener('touchcancel', onTouchEnd, { passive: false });
document.addEventListener('contextmenu', (e) => e.preventDefault());

connect();
