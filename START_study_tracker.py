"""Study tracker with buttons, a timer dial and a weekly chart."""
import csv
import os
import time
import tkinter as tk
from tkinter import messagebox
from datetime import date, timedelta

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "study_log.csv")
GOOD = 15                             # minutes before a "good" remark
BG, HEAD, TEAL, RED = "#fffaf3", "#e76f51", "#2a9d8f", "#d1495b"
SUBJECTS = {"Physics": "#1a237e", "Chemistry": "#2a9d8f",
            "Maths": "#7b2cbf", "Computer Science": "#f4a261"}


def read_log():
    rows = []
    try:
        with open(FILE, newline="", encoding="utf-8") as f:
            for row in csv.reader(f):
                try:
                    rows.append((row[0], row[1], float(row[2])))
                except (IndexError, ValueError):
                    pass                      # skip a damaged line
    except FileNotFoundError:
        pass
    return rows


def button(parent, text, command, colour="white", ink="black"):
    """A clickable Label. Macs ignore the colours of ordinary Tk buttons."""
    widget = tk.Label(parent, text=text, bg=colour, fg=ink, padx=14, pady=10,
                      font=("Arial", 15, "bold"), relief="solid", bd=1, cursor="hand2")
    widget.bind("<Button-1>", lambda _: command())
    return widget


def label(parent, text, size=15, bg=BG, fg="black", **kw):
    return tk.Label(parent, text=text, bg=bg, fg=fg, font=("Arial", size, "bold"), **kw)


class Tracker:
    def __init__(self, root):
        self.root = root
        self.subject, self.started = "Physics", None
        self.dial = None
        self.last = None              # (subject, minutes) of the latest session
        root.title("Study Tracker")
        root.geometry("1000x650")
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        label(root, "Study Tracker", 24, HEAD, "white", pady=10).pack(fill="x")
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True, padx=30, pady=10)
        self.draw()
        self.tick()

    def pick(self, name):
        if not self.started:                  # no switching while timing
            self.subject = name
            self.draw()

    def toggle(self):
        if self.started:
            self.save()
        else:
            self.started = time.time()
        self.draw()

    def save(self):
        minutes = round((time.time() - self.started) / 60, 1)
        with open(FILE, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([date.today().isoformat(), self.subject, minutes])
        self.last = (self.subject, minutes)
        self.started = None

    def close(self):
        if self.started:
            self.save()
        self.root.destroy()

    def draw(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        row = tk.Frame(self.body, bg=BG)
        row.pack(pady=5)
        for name, colour in SUBJECTS.items():
            on = name == self.subject
            button(row, name, lambda n=name: self.pick(n), colour if on else "white",
                   "white" if on else colour).pack(side="left", padx=8)

        rows = read_log()
        today = sum(m for d, _, m in rows if d == date.today().isoformat())
        h, m = divmod(round(today), 60)
        # Praise only a session (or a day) of 15 minutes or more
        if self.last:
            subject, minutes = self.last
            note = (f"Good work on {subject}!" if minutes >= GOOD else
                    f"{subject} is looking forward to your return for more.")
        elif today >= GOOD:
            note = "Nice work, keep going!"
        else:
            note = "Your subjects are waiting for you."
        label(self.body, f"Today: {h} h {m} min.  {note}", 16, "#fdebd9",
              pady=12).pack(side="bottom", fill="x", pady=8)

        left = tk.Frame(self.body, bg=BG)
        left.pack(side="left", padx=20)
        self.dial = tk.Canvas(left, width=270, height=270, bg=BG,
                              highlightthickness=0)
        self.dial.pack()
        self.dial.bind("<Configure>", lambda _: self.draw_dial())
        button(left, "■ Stop and save" if self.started else "▶ Start", self.toggle,
               RED if self.started else TEAL, "white").pack(pady=10)

        chart = tk.Frame(self.body, bg=BG)
        chart.pack(side="left", padx=30)
        label(chart, "Last 7 days (hours)", 18).grid(row=0, column=0, columnspan=2,
                                                     pady=10)
        first = (date.today() - timedelta(days=6)).isoformat()
        hours = {n: sum(m for d, s, m in rows if d >= first and s == n) / 60
                 for n in SUBJECTS}
        longest = max(1, max(hours.values()))
        for i, (name, colour) in enumerate(SUBJECTS.items(), 1):
            label(chart, name).grid(row=i, column=0, sticky="w", padx=(0, 10))
            line = tk.Frame(chart, bg=BG, width=320, height=50)
            line.grid(row=i, column=1)
            line.pack_propagate(False)
            width = int(230 * hours[name] / longest) + 4
            bar = tk.Frame(line, bg=colour, width=width, height=32)
            bar.pack(side="left")
            label(line, f"{hours[name]:.1f}").pack(side="left", padx=8)

    def draw_dial(self):
        c = self.dial
        c.delete("all")
        seconds = int(time.time() - self.started) if self.started else 0
        c.create_oval(10, 10, 260, 260, fill="#e3f2ef", outline="")
        turn = min(359.9, (seconds % 3600) / 10)   # the ring fills once an hour
        if turn:
            c.create_arc(20, 20, 250, 250, start=90, extent=-turn, style="arc",
                         outline=TEAL, width=18)
        c.create_text(135, 125, text=f"{seconds // 60:02}:{seconds % 60:02}",
                      fill="black", font=("Arial", 40, "bold"))
        c.create_text(135, 175, text=self.subject, fill="black", font=("Arial", 14))

    def tick(self):
        if self.started:
            self.draw_dial()
        self.root.after(500, self.tick)


if __name__ == "__main__":
    window = tk.Tk()
    # Show any error in a box, so that it can be reported
    window.report_callback_exception = lambda kind, error, trace: (
        messagebox.showerror("Something went wrong", f"{kind.__name__}: {error}"))
    Tracker(window)
    window.lift()
    # Some Macs paint a new window only after it changes size
    window.after(200, lambda: window.geometry("1000x651"))
    window.mainloop()
