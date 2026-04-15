import cv2
import os
import customtkinter as ctk
from PIL import Image
from customtkinter import CTkImage

from detector import get_counts
from signal_engine import TrafficSignal

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ---------------- SIMPLE HEADER (CLEAN CCTV STYLE) ----------------
def add_header(frame, text):

    cv2.rectangle(frame, (0, 0), (300, 25), (0, 0, 0), -1)

    cv2.putText(
        frame,
        text,
        (8, 18),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1,
        cv2.LINE_AA
    )

    return frame


# ---------------- SPACING BORDER ----------------
def add_border(frame):

    return cv2.copyMakeBorder(
        frame,
        5, 5, 8, 8,
        cv2.BORDER_CONSTANT,
        value=[25, 25, 25]
    )


def add_overlay(frame, counts, state, remaining, duration):

    if frame is None:
        return frame

    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], 100), (18, 35, 66), -1)
    cv2.addWeighted(overlay, 0.5, frame, 0.5, 0, frame)

    cv2.putText(frame, f"ACTIVE PHASE: {state}", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(frame, f"REMAINING: {remaining}s", (20, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (220, 220, 220), 1, cv2.LINE_AA)
    cv2.putText(frame, f"DURATION: {duration}s", (280, 62), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (220, 220, 220), 1, cv2.LINE_AA)

    cv2.putText(frame, f"N: {counts['N']}", (20, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 147), 2, cv2.LINE_AA)
    cv2.putText(frame, f"E: {counts['E']}", (340, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 147), 2, cv2.LINE_AA)
    cv2.putText(frame, f"W: {counts['W']}", (20, 360), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 147), 2, cv2.LINE_AA)
    cv2.putText(frame, f"S: {counts['S']}", (340, 360), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 147), 2, cv2.LINE_AA)

    return frame


class App:

    def __init__(self):

        self.root = ctk.CTk()
        self.root.title("🚦 SMART TRAFFIC SIGNAL CONTROL")
        self.root.geometry("1280x820")
        self.root.configure(fg_color="#0f1724")

        BASE = os.path.dirname(__file__)

        # ---------------- CAMERAS ----------------
        self.caps = {
            "NORTH": cv2.VideoCapture(os.path.join(BASE, "videos/cam1.mp4")),
            "EAST": cv2.VideoCapture(os.path.join(BASE, "videos/cam2.mp4")),
            "WEST": cv2.VideoCapture(os.path.join(BASE, "videos/cam3.mp4")),
            "SOUTH": cv2.VideoCapture(os.path.join(BASE, "videos/cam4.mp4")),
        }

        self.signal = TrafficSignal()

        # ---------------- UI ----------------
        self.main_frame = ctk.CTkFrame(self.root, fg_color="#111827")
        self.main_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self.main_frame.grid_columnconfigure(0, weight=3)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)

        self.video_frame = ctk.CTkFrame(self.main_frame, fg_color="#111827")
        self.video_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=10)

        self.info_frame = ctk.CTkFrame(self.main_frame, fg_color="#111827")
        self.info_frame.grid(row=0, column=1, sticky="nsew", pady=10)

        self.video_label = ctk.CTkLabel(self.video_frame, text="", corner_radius=15)
        self.video_label.pack(fill="both", expand=True, padx=10, pady=10)

        self.title_label = ctk.CTkLabel(self.info_frame, text="TRAFFIC CONTROL DASHBOARD", font=("Arial", 18, "bold"))
        self.title_label.pack(pady=(20, 8))

        self.state_label = ctk.CTkLabel(self.info_frame, text="Phase: NS", font=("Arial", 20, "bold"))
        self.state_label.pack(pady=10)

        self.timer_label = ctk.CTkLabel(self.info_frame, text="Remaining: 0s", font=("Arial", 16))
        self.timer_label.pack(pady=4)

        self.duration_label = ctk.CTkLabel(self.info_frame, text="Green duration: 30s", font=("Arial", 14))
        self.duration_label.pack(pady=4)

        self.progress = ctk.CTkProgressBar(self.info_frame, width=280)
        self.progress.set(0.0)
        self.progress.pack(padx=20, pady=12)

        self.stats_labels = {}
        for label_text in ["Total vehicles", "NS flow", "EW flow", "NORTH", "EAST", "WEST", "SOUTH"]:
            label = ctk.CTkLabel(self.info_frame, text=f"{label_text}: 0", anchor="w", font=("Arial", 14))
            label.pack(fill="x", padx=18, pady=3)
            self.stats_labels[label_text] = label

        self.help_label = ctk.CTkLabel(
            self.info_frame,
            text="High traffic gets adaptive green time.\nLow traffic is still cleared quickly for balanced flow.",
            font=("Arial", 12),
            wraplength=280,
            justify="left"
        )
        self.help_label.pack(pady=(20, 10), padx=18)

        self.loop()
        self.root.mainloop()

    # ---------------- SAFE FRAME ----------------
    def read(self, cap):

        ret, frame = cap.read()

        if not ret or frame is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = cap.read()

        return frame

    # ---------------- MAIN LOOP ----------------
    def loop(self):

        n = cv2.resize(self.read(self.caps["NORTH"]), (300, 200))
        e = cv2.resize(self.read(self.caps["EAST"]), (300, 200))
        w = cv2.resize(self.read(self.caps["WEST"]), (300, 200))
        s = cv2.resize(self.read(self.caps["SOUTH"]), (300, 200))

        n = add_header(n, "NORTH")
        e = add_header(e, "EAST")
        w = add_header(w, "WEST")
        s = add_header(s, "SOUTH")

        n = add_border(n)
        e = add_border(e)
        w = add_border(w)
        s = add_border(s)

        top = cv2.hconcat([n, e])
        bottom = cv2.hconcat([w, s])
        final = cv2.vconcat([top, bottom])

        counts, final = get_counts(final)

        self.signal.update(counts)
        state = self.signal.step()
        remaining = self.signal.remaining_time()
        duration = self.signal.duration
        progress = self.signal.progress()

        final = add_overlay(final, counts, state, remaining, duration)

        total = sum(counts.values())
        ns_flow = counts["N"] + counts["S"]
        ew_flow = counts["E"] + counts["W"]

        self.state_label.configure(
            text=f"Phase: {state}",
            text_color="#34d399" if state == "NS" else "#60a5fa"
        )
        self.timer_label.configure(text=f"Remaining: {remaining}s")
        self.duration_label.configure(text=f"Green duration: {duration}s")
        self.progress.set(progress)
        self.progress.configure(progress_color="#34d399" if state == "NS" else "#60a5fa")

        self.stats_labels["Total vehicles"].configure(text=f"Total vehicles: {total}")
        self.stats_labels["NS flow"].configure(text=f"NS flow: {ns_flow}")
        self.stats_labels["EW flow"].configure(text=f"EW flow: {ew_flow}")
        self.stats_labels["NORTH"].configure(text=f"NORTH: {counts['N']}")
        self.stats_labels["EAST"].configure(text=f"EAST: {counts['E']}")
        self.stats_labels["WEST"].configure(text=f"WEST: {counts['W']}")
        self.stats_labels["SOUTH"].configure(text=f"SOUTH: {counts['S']}")

        img = Image.fromarray(cv2.cvtColor(final, cv2.COLOR_BGR2RGB))
        imgtk = CTkImage(light_image=img, size=(960, 640))

        self.video_label.configure(image=imgtk)
        self.video_label.image = imgtk

        self.root.after(50, self.loop)


# ---------------- RUN ----------------
if __name__ == "__main__":
    App()
