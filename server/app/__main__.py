"""python -m app – serverni ishga tushiradi va brauzerni ochadi."""
import os
import socket
import subprocess
import sys
import threading
import webbrowser

import uvicorn

from . import config


def lan_ips():
    """Kompyuterning mahalliy tarmoqdagi (Wi-Fi) IP manzillari."""
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith("127."))


def app_browser():
    """Windows'da Edge yoki Chrome – dastur alohida ilova oynasida ochiladi."""
    if sys.platform != "win32":
        return None
    pf = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for base in pf:
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            exe = os.path.join(base, rel) if base else ""
            if exe and os.path.isfile(exe):
                return exe
    return None


def open_window(url):
    if os.environ.get("RAQAMETIKA_NO_BROWSER") == "1":
        return
    exe = app_browser()
    if exe:
        prof = os.path.join(os.environ.get("LOCALAPPDATA", str(config.DATA_DIR)), "RaqamEtika", "oyna")
        try:
            subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={prof}", "--window-size=1280,820",
                              "--no-first-run", "--no-default-browser-check"])
            return
        except OSError:
            pass
    webbrowser.open(url)


def main():
    url = f"http://127.0.0.1:{config.PORT}"
    # Dastur allaqachon ishlayapti – faqat oynani ochamiz
    try:
        with socket.create_connection(("127.0.0.1", config.PORT), timeout=0.5):
            print(" RaqamEtika allaqachon ishlayapti, oyna ochilmoqda...")
            open_window(url)
            return
    except OSError:
        pass
    print("=" * 60)
    print(" RaqamEtika – raqamli etika tahliliy platformasi")
    print(f" Kompyuterda: {url}")
    if config.HOST == "0.0.0.0":
        for ip in lan_ips():
            print(f" Telefonda (shu Wi-Fi tarmog‘ida): http://{ip}:{config.PORT}")
    print(" To‘xtatish uchun shu oynada Ctrl+C bosing.")
    print("=" * 60)
    threading.Timer(1.5, lambda: open_window(url)).start()
    uvicorn.run("app.main:app", host=config.HOST, port=config.PORT, log_level="warning")


if __name__ == "__main__":
    main()
