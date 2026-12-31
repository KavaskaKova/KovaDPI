"""KovaDPI - GUI для обхода DPI-блокировок (движок winws из проекта zapret)."""
import ctypes, json, os, queue, subprocess, sys, threading, time
import tkinter as tk
import urllib.error, urllib.request
from tkinter import ttk, messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(BASE, "config.json")
NOWIN = 0x08000000  # CREATE_NO_WINDOW

# сервис: (домены, адреса для проверки)
SERVICES = {
    "YouTube": ("youtube.com youtu.be googlevideo.com ytimg.com ggpht.com youtubei.googleapis.com "
                "youtube.googleapis.com youtube-nocookie.com yt3.googleusercontent.com",
                ["https://www.youtube.com/generate_204", "https://i.ytimg.com/vi/jNQXAC9IVRw/hqdefault.jpg",
                 "https://redirector.googlevideo.com/report_mapping"]),
    "Discord": ("discord.com discord.gg discordapp.com discordapp.net discord.media discordcdn.com "
                "discord.co discord.app discord.dev discordstatus.com dis.gd",
                ["https://discord.com/api/v10/gateway", "https://cdn.discordapp.com/embed/avatars/0.png"]),
    "Instagram / Facebook": ("instagram.com cdninstagram.com facebook.com facebook.net fbcdn.net fb.com",
                             ["https://www.instagram.com/", "https://www.facebook.com/"]),
    "X (Twitter)": ("x.com twitter.com twimg.com t.co", ["https://x.com/"]),
    "Другое (rutracker, Proton, медиа)": ("rutracker.org rutracker.cc proton.me soundcloud.com medium.com "
                "meduza.io bbc.com dw.com", ["https://rutracker.org/forum/index.php"]),
}

FAKE_G = "bin/tls_clienthello_www_google_com.bin"
STRATEGIES = {
    "1. Multisplit": "--dpi-desync=multisplit --dpi-desync-split-seqovl=681 --dpi-desync-split-pos=1 "
                     f"--dpi-desync-split-seqovl-pattern={FAKE_G}",
    "2. Fake + FakedSplit": "--dpi-desync=fake,fakedsplit --dpi-desync-repeats=6 --dpi-desync-fooling=ts "
                            f"--dpi-desync-fakedsplit-pattern=0x00 --dpi-desync-fake-tls={FAKE_G}",
    "3. Fake TLS + HostFakeSplit": "--dpi-desync=fake,hostfakesplit --dpi-desync-fake-tls-mod=rnd,dupsid,sni=www.google.com "
                                   "--dpi-desync-hostfakesplit-mod=host=www.google.com,altorder=1 --dpi-desync-fooling=ts",
    "4. MultiDisorder + badseq": "--dpi-desync=fake,multidisorder --dpi-desync-split-pos=1,midsld --dpi-desync-repeats=11 "
                                 "--dpi-desync-fooling=badseq --dpi-desync-fake-tls=0x00000000 --dpi-desync-fake-tls=! "
                                 "--dpi-desync-fake-tls-mod=rnd,dupsid,sni=www.google.com",
    "5. Simple Fake": f"--dpi-desync=fake --dpi-desync-repeats=6 --dpi-desync-fooling=ts --dpi-desync-fake-tls={FAKE_G}",
    "6. HostFakeSplit": "--dpi-desync=hostfakesplit --dpi-desync-repeats=4 --dpi-desync-fooling=ts,md5sig "
                        "--dpi-desync-hostfakesplit-mod=host=ozon.ru",
}

# Порядок перебора. Это стартовые предположения: DPI различается даже у одного провайдера.
PROVIDERS = {
    "Ростелеком": [2, 4, 3, 1, 5, 6], "МТС / МГТС": [4, 2, 1, 3, 6, 5],
    "Билайн": [1, 2, 4, 3, 5, 6], "МегаФон / Yota": [3, 4, 2, 1, 5, 6],
    "Tele2 / T2": [5, 2, 3, 1, 4, 6], "Дом.ру": [2, 1, 3, 4, 5, 6],
    "ТТК": [6, 1, 2, 3, 4, 5], "Другой провайдер": [1, 2, 3, 4, 5, 6],
}

def build_args(strategy, services):
    os.makedirs(os.path.join(BASE, "lists"), exist_ok=True)
    domains = [d for s in services for d in SERVICES[s][0].split()]
    user = os.path.join(BASE, "my_sites.txt")
    if os.path.exists(user):
        with open(user, encoding="utf-8-sig") as f:
            domains += [l.strip() for l in f if l.strip() and not l.startswith("#")]
    with open(os.path.join(BASE, "lists", "hosts.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(domains) + "\n")
    hl = "--hostlist=lists/hosts.txt"
    a = ["--wf-tcp=80,443,2053,2083,2087,2096,8443", "--wf-udp=443,19294-19344,50000-50100",
         "--filter-udp=443", hl, "--dpi-desync=fake", "--dpi-desync-repeats=6",
         "--dpi-desync-fake-quic=bin/quic_initial_www_google_com.bin", "--new"]
    if "Discord" in services:  # голосовые каналы
        fake = "bin/quic_initial_dbankcloud_ru.bin"
        a += ["--filter-udp=19294-19344,50000-50100", "--filter-l7=discord,stun", "--dpi-desync=fake",
              f"--dpi-desync-fake-discord={fake}", f"--dpi-desync-fake-stun={fake}",
              "--dpi-desync-repeats=6", "--new"]
    a += ["--filter-tcp=80,443,2053,2083,2087,2096,8443", hl] + STRATEGIES[strategy].split()
    return a

class Engine:
    proc = None

    def start(self, strategy, services):
        self.stop()
        with open(os.path.join(BASE, "winws.log"), "w") as log:
            self.proc = subprocess.Popen([os.path.join(BASE, "bin", "winws.exe")] + build_args(strategy, services),
                                         cwd=BASE, stdout=log, stderr=log, creationflags=NOWIN)
        time.sleep(2)
        return self.proc.poll() is None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        self.proc = None

class Telegram:
    """Локальный MTProto-прокси tg-ws-proxy (автор Flowseal)."""
    proc = None

    def start(self, secret):
        if not (self.proc and self.proc.poll() is None):
            with open(os.path.join(BASE, "tg.log"), "w") as log:
                self.proc = subprocess.Popen(
                    [sys.executable, "-m", "proxy.tg_ws_proxy", "--port", "1443", "--secret", secret],
                    cwd=BASE, stdout=log, stderr=log, creationflags=NOWIN)
            time.sleep(2)
        return self.proc.poll() is None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        self.proc = None

def reachable(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=6) as r:
            r.read(65536)
        return True
    except urllib.error.HTTPError:
        return True  # сервер ответил, значит соединение прошло
    except Exception:
        return False

def check(services):
    result = {}
    for s in services:
        urls = SERVICES[s][1]
        result[s] = (sum(map(reachable, urls)), len(urls))
    return result

class App:
    def __init__(self, root):
        self.root, self.engine, self.q = root, Engine(), queue.Queue()
        self.cancel, self.busy = threading.Event(), False
        try:
            with open(CFG, encoding="utf-8") as f:
                cfg = json.load(f)
        except (OSError, ValueError):
            cfg = {}
        self.saved = cfg.get("saved", {})
        self.tg = Telegram()
        self.secret = cfg.get("tg_secret") or os.urandom(16).hex()
        root.title("KovaDPI")
        root.resizable(False, False)
        f = ttk.Frame(root, padding=12)
        f.pack()
        ttk.Label(f, text="Провайдер").grid(row=0, column=0, sticky="w")
        self.prov = ttk.Combobox(f, values=list(PROVIDERS), state="readonly", width=34)
        self.prov.set(cfg.get("provider", "Другой провайдер"))
        self.prov.grid(row=0, column=1, pady=3)
        self.prov.bind("<<ComboboxSelected>>", lambda e: self.pick_saved())
        ttk.Label(f, text="Стратегия").grid(row=1, column=0, sticky="w")
        self.strat = ttk.Combobox(f, values=list(STRATEGIES), state="readonly", width=34)
        self.strat.grid(row=1, column=1, pady=3)
        self.pick_saved()
        self.vars = {}
        for i, s in enumerate(SERVICES):
            self.vars[s] = tk.BooleanVar(value=s in cfg.get("services", list(SERVICES)))
            ttk.Checkbutton(f, text=s, variable=self.vars[s]).grid(row=2 + i, column=0, columnspan=2, sticky="w")
        b = ttk.Frame(f)
        b.grid(row=8, column=0, columnspan=2, pady=8)
        for text, cmd in (("Запустить", self.on_start), ("Автоподбор", self.on_auto),
                          ("Проверить", self.on_check), ("Стоп", self.on_stop)):
            ttk.Button(b, text=text, command=cmd).pack(side="left", padx=3)
        ttk.Button(f, text="Telegram: запустить прокси и подключить", command=self.on_telegram).grid(
            row=10, column=0, columnspan=2, pady=(0, 8))
        self.log = tk.Text(f, width=58, height=12, state="disabled")
        self.log.grid(row=11, column=0, columnspan=2)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def pick_saved(self):
        p = self.prov.get()
        self.strat.set(self.saved.get(p) or list(STRATEGIES)[PROVIDERS.get(p, [1])[0] - 1])

    def say(self, text):
        self.q.put(text)

    def poll(self):
        while not self.q.empty():
            self.log["state"] = "normal"
            self.log.insert("end", self.q.get() + "\n")
            self.log.see("end")
            self.log["state"] = "disabled"
        self.root.after(150, self.poll)

    def selected(self):
        return [s for s, v in self.vars.items() if v.get()]

    def save(self):
        with open(CFG, "w", encoding="utf-8") as f:
            json.dump({"provider": self.prov.get(), "services": self.selected(), "saved": self.saved, "tg_secret": self.secret},
                      f, ensure_ascii=False, indent=2)

    def run(self, job):
        if self.busy:
            return self.say("Подожди, идёт другая операция (или нажми Стоп).")
        services = self.selected()
        if not services:
            return self.say("Отметь хотя бы один сервис.")
        self.busy = True
        self.cancel.clear()
        prov, strat = self.prov.get(), self.strat.get()

        def wrapper():
            try:
                job(services, prov, strat)
            except Exception as e:
                self.say(f"Ошибка: {e}")
            finally:
                self.busy = False
        threading.Thread(target=wrapper, daemon=True).start()

    def report(self, res):
        for s, (ok, n) in res.items():
            self.say(f"   {s}: {ok}/{n}")

    def on_telegram(self):
        self.save()
        if not self.tg.start(self.secret):
            return self.say("Прокси не запустился, подробности в tg.log (занят порт 1443?)")
        link = f"tg://proxy?server=127.0.0.1&port=1443&secret=dd{self.secret}"
        self.root.clipboard_clear()
        self.root.clipboard_append(link)
        self.say("Прокси Telegram работает. Подтверди подключение в Telegram.")
        self.say("Ссылка скопирована в буфер: " + link)
        try:
            os.startfile(link)
        except OSError:
            self.say("Telegram не открылся, открой ссылку вручную.")

    def on_start(self):
        def job(services, prov, strat):
            if self.engine.start(strat, services):
                self.say(f"Работает: {strat}. Перезапусти браузер и Discord.")
            else:
                self.say("winws не запустился, подробности в winws.log")
        self.save()
        self.run(job)

    def on_check(self):
        self.run(lambda services, p, s: (self.say("Проверка..."), self.report(check(services))))

    def on_auto(self):
        def job(services, prov, _):
            best, best_score = None, -1
            names = list(STRATEGIES)
            for i in PROVIDERS[prov]:
                if self.cancel.is_set():
                    return
                name = names[i - 1]
                self.say(f"Пробую {name}")
                if not self.engine.start(name, services):
                    self.say("   не запустилась, см. winws.log")
                    continue
                res = check(services)
                self.report(res)
                score = sum(ok / n for ok, n in res.values())
                if score > best_score:
                    best, best_score = name, score
                if score == len(res):
                    break
            self.engine.stop()
            if self.cancel.is_set() or best is None or best_score <= 0:
                return self.say("Рабочая стратегия не найдена.")
            self.saved[prov] = best
            self.q_best = best
            if self.engine.start(best, services):
                self.say(f"Выбрана и запущена: {best}")
        self.q_best = None
        self.run(job)
        self.wait_best()

    def wait_best(self):
        if self.busy:
            return self.root.after(300, self.wait_best)
        if self.q_best:
            self.strat.set(self.q_best)
            self.save()

    def on_stop(self):
        self.cancel.set()
        self.engine.stop()
        self.tg.stop()
        self.say("Остановлено.")

    def close(self):
        self.cancel.set()
        self.engine.stop()
        self.tg.stop()
        self.save()
        self.root.destroy()

def main():
    if os.name != "nt":
        sys.exit("Только Windows.")
    if not ctypes.windll.shell32.IsUserAnAdmin():
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, f'"{os.path.abspath(__file__)}"', BASE, 1)
        return
    root = tk.Tk()
    if not os.path.exists(os.path.join(BASE, "bin", "winws.exe")):
        messagebox.showerror("KovaDPI", "Нет bin/winws.exe. Проверь антивирус и распакуй архив заново.")
        return
    # нужно для fooling=ts
    subprocess.run("netsh interface tcp set global timestamps=enabled", creationflags=NOWIN, capture_output=True)
    App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
