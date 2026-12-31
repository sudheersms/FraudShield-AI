import os, socket, threading, webbrowser, time
from pathlib import Path
from urllib.request import build_opener, ProxyHandler
import uvicorn


def open_when_ready(url):
    client = build_opener(ProxyHandler({}))
    for _ in range(180):
        try:
            with client.open(url + "/health", timeout=1) as r:
                if r.status == 200:
                    print("Open", url, flush=True)
                    if os.environ.get("OPEN_BROWSER", "1") == "1":
                        webbrowser.open(url)
                    return
        except OSError:
            time.sleep(1)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", 8501))
        except OSError:
            s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    threading.Thread(
        target=open_when_ready, args=(f"http://127.0.0.1:{port}",), daemon=True
    ).start()
    uvicorn.run("fraudshield.api:app", host="127.0.0.1", port=port)
