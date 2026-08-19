#!/usr/bin/env python3
import asyncio
import json
import sys

from evdev import UInput, ecodes
from websockets.asyncio.server import serve

PORT = 8081  # WebSocket port

# Key mapping: Player 1 uses arrow keys, Player 2 uses WASD keys
PLAYER_KEYS = {
    1: {
        "LEFT":  ecodes.KEY_A,
        "RIGHT": ecodes.KEY_S,
    },
    2: {
        "LEFT":  ecodes.KEY_D,
        "RIGHT": ecodes.KEY_F,
    },
}

ALL_KEYS = sorted(set(key for mapping in PLAYER_KEYS.values() for key in mapping.values()))

try:
    ui = UInput({ecodes.EV_KEY: ALL_KEYS}, name="webpad-bridge", version=1)
except PermissionError:
    print("Could not create virtual keyboard (/dev/uinput).")
    print("Run the udev/input permission steps from the checklist, then retry.")
    sys.exit(1)

print("Virtual keyboard 'webpad-bridge' created.")

players = {}
pressed = set()

def inject(keycode, state: str):
    ui.write(ecodes.EV_KEY, keycode, 1 if state == "down" else 0)
    ui.syn()

async def handle_ws(websocket):
    assigned = None
    for p in (1, 2):
        if p not in players:
            players[p] = websocket
            assigned = p
            break

    if assigned is None:
        await websocket.close(code=4000, reason="Server full")
        return

    try:
        await websocket.send(json.dumps({"type": "assign", "player": assigned}))
        print(f"Phone connected as Player {assigned}")

        async for message in websocket:
            try:
                data = json.loads(message)
            except json.JSONDecodeError:
                continue

            player = data.get("player")
            button = str(data.get("button", "")).upper()
            state = data.get("state")

            if player != assigned or state not in ("down", "up"):
                continue

            keycode = PLAYER_KEYS.get(assigned, {}).get(button)
            if keycode is None:
                continue

            inject(keycode, state)
            print(f"P{assigned} {button} {state}")

            if state == "down":
                pressed.add((assigned, button))
            else:
                pressed.discard((assigned, button))
    finally:
        for p, btn in pressed:
            keycode = PLAYER_KEYS.get(p, {}).get(btn)
            if keycode:
                inject(keycode, "up")
        if assigned is not None and players.get(assigned) is websocket:
            del players[assigned]
            print(f"Player {assigned} disconnected")

async def main():
    print(f"Starting Web-Pad Bridge WebSocket server on 0.0.0.0:{PORT}")
    print("Run a separate HTTP server on port 8080 for the phone UI.")

    async with serve(handle_ws, "0.0.0.0", PORT):
        await asyncio.Future()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    finally:
        ui.close()
