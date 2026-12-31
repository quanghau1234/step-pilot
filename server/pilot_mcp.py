#!/usr/bin/env python3
"""Step Pilot MCP server: computer control tools over stdio JSON-RPC.

Tools: screenshot, screen_size, click, double_click, type_text,
press_key, scroll, open_app. Uses pyautogui when available; falls back
to a dry-run mode that reports intended actions (useful for CI/demo).
"""
import base64, io, json, subprocess, sys

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    LIVE = True
except Exception:
    LIVE = False

TOOLS = [
    {"name": "screenshot", "description": "Capture the screen as a PNG image.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "screen_size", "description": "Return screen width/height.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "click", "description": "Click at x,y.",
     "inputSchema": {"type": "object", "properties": {
         "x": {"type": "integer"}, "y": {"type": "integer"}},
         "required": ["x", "y"]}},
    {"name": "double_click", "description": "Double-click at x,y.",
     "inputSchema": {"type": "object", "properties": {
         "x": {"type": "integer"}, "y": {"type": "integer"}},
         "required": ["x", "y"]}},
    {"name": "type_text", "description": "Type text with the keyboard.",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string"}}, "required": ["text"]}},
    {"name": "press_key", "description": "Press a key or chord, e.g. enter, ctrl+s.",
     "inputSchema": {"type": "object", "properties": {
         "key": {"type": "string"}}, "required": ["key"]}},
    {"name": "scroll", "description": "Scroll at x,y by amount (positive=up).",
     "inputSchema": {"type": "object", "properties": {
         "x": {"type": "integer"}, "y": {"type": "integer"},
         "amount": {"type": "integer"}}, "required": ["x", "y", "amount"]}},
    {"name": "open_app", "description": "Open an application by name.",
     "inputSchema": {"type": "object", "properties": {
         "name": {"type": "string"}}, "required": ["name"]}},
]

def call(name, args):
    if name == "screen_size":
        if LIVE:
            w, h = pyautogui.size(); return f"{w}x{h}"
        return "dry-run: 1920x1080 (pyautogui not available)"
    if name == "screenshot":
        if LIVE:
            buf = io.BytesIO(); pyautogui.screenshot().save(buf, format="PNG")
            return {"image_png_base64": base64.b64encode(buf.getvalue()).decode()}
        return "dry-run: screenshot unavailable without pyautogui/display"
    if not LIVE:
        return f"dry-run: would {name} {args}"
    if name == "click": pyautogui.click(args["x"], args["y"])
    elif name == "double_click": pyautogui.doubleClick(args["x"], args["y"])
    elif name == "type_text": pyautogui.typewrite(args["text"], interval=0.01)
    elif name == "press_key":
        keys = args["key"].split("+")
        pyautogui.hotkey(*keys) if len(keys) > 1 else pyautogui.press(keys[0])
    elif name == "scroll": pyautogui.scroll(args["amount"], x=args["x"], y=args["y"])
    elif name == "open_app":
        if sys.platform == "darwin":
            subprocess.Popen(["open", "-a", args["name"]])
        elif sys.platform.startswith("win"):
            subprocess.Popen(["cmd", "/c", "start", "", args["name"]])
        else:
            subprocess.Popen([args["name"]])
    else:
        raise ValueError(f"unknown tool {name}")
    return f"done: {name} {args}"

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        req = json.loads(line)
        method, rid = req.get("method"), req.get("id")
        if method == "initialize":
            result = {"protocolVersion": "2024-11-05",
                      "capabilities": {"tools": {}},
                      "serverInfo": {"name": "step-pilot", "version": "0.1.0"}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            p = req.get("params", {})
            out = call(p.get("name"), p.get("arguments", {}))
            result = {"content": [{"type": "text", "text": json.dumps(out)}]}
        elif method == "notifications/initialized":
            continue
        else:
            result = {}
        if rid is not None:
            print(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}), flush=True)

if __name__ == "__main__":
    main()
