import argparse
import threading
import time
import urllib.request
import webbrowser

import uvicorn


def open_console():
    url = "http://127.0.0.1:8765/"
    for _ in range(40):
        time.sleep(0.25)
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if b"JARVIS" in response.read(1024):
                    webbrowser.open(url)
                return
        except OSError:
            continue


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", action="store_true")
    if parser.parse_args().open:
        threading.Thread(target=open_console, daemon=True).start()
    uvicorn.run(
        "jarvis.api:app", host="127.0.0.1", port=8765, proxy_headers=False, access_log=False
    )


if __name__ == "__main__":
    main()
