import cv2
import os
import customtkinter as ctk
from PIL import Image
from customtkinter import CTkImage

from detector import get_counts
from signal_engine import TrafficSignal

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


def color_for_status(status):
    return {
        "GREEN": (0, 255, 0),
        "YELLOW": (0, 255, 255),
        "RED": (0, 0, 255),
    }.get(status, (255, 255, 255))


# ---------------- SIMPLE HEADER (CLEAN CCTV STYLE) ----------------
def add_header(frame, direction, status, remaining):

    cv2.rectangle(frame, (0, 0), (300, 25), (12, 18, 25), -1)
    badge_color = color_for_status(status)
    cv2.rectangle(frame, (4, 4), (16, 16), badge_color, -1)
    cv2.putText(
        frame,
        f"{direction} | {status}",
        (24, 18),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (220, 220, 220),
        1,
        cv2.LINE_AA
    )
    cv2.putText(
        frame,
        f"{remaining}s",
        (220, 18),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (180, 180, 180),
        1,
        cv2.LINE_AA
    )

    return frame


# ---------------- SPACING BORDER ----------------
def add_border(frame, color):

    return cv2.copyMakeBorder(
        frame,
        5, 5, 8, 8,
        cv2.BORDER_CONSTANT,
        value=color
    )


def add_screen_overlay(frame, direction, status, remaining):

    if frame is None:
        return frame

    label = f"{direction} | {status}"
    cv2.rectangle(frame, (0, 0), (220, 30), (0, 0, 0), -1)
    cv2.putText(frame, label, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(frame, f"{remaining}s", (230, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1, cv2.LINE_AA)

    if status == "RED":
        cv2.rectangle(frame, (10, 35), (290, 195), (0, 0, 255), 2)
    elif status == "YELLOW":
        cv2.rectangle(frame, (10, 35), (290, 195), (0, 255, 255), 2)
    else:
        cv2.rectangle(frame, (10, 35), (290, 195), (0, 255, 0), 2)

    return frame


class App:

    def __init__(self):

        self.root = ctk.CTk()
        self.root.title("🚦 SMART TRAFFIC SIGNAL CONTROL")
        self.root.geometry("1320x860")
        self.root.configure(fg_color="#0f1724")

        BASE = os.path.dirname(__file__)

        # ---------------- CAMERAS ----------------
        self.caps = {
            "NORTH": cv2.VideoCapture(os.path.join(BASE, "videos/cam1.mp4")),
            "EAST": cv2.VideoCapture(os.path.join(BASE, "videos/cam2.mp4")),
            "WEST": cv2.VideoCapture(os.path.join(BASE, "videos/cam3.mp4")),
            "SOUTH": cv2.VideoCapture(os.path.join(BASE, "videos/cam4.mp4")),
        }

        self.last_frames = {
            "NORTH": None,
            "EAST": None,
            "WEST": None,
            "SOUTH": None,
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

        self.state_label = ctk.CTkLabel(self.info_frame, text="Phase: NS_GREEN", font=("Arial", 20, "bold"))
        self.state_label.pack(pady=10)

        self.timer_label = ctk.CTkLabel(self.info_frame, text="Remaining: 0s", font=("Arial", 16))
        self.timer_label.pack(pady=4)

        self.duration_label = ctk.CTkLabel(self.info_frame, text="Current phase length: 30s", font=("Arial", 14))
        self.duration_label.pack(pady=4)

        self.progress = ctk.CTkProgressBar(self.info_frame, width=280)
        self.progress.set(0.0)
        self.progress.pack(padx=20, pady=12)

        self.stats_labels = {}
        for label_text in ["Total vehicles", "NS flow", "EW flow", "NORTH", "EAST", "WEST", "SOUTH"]:
            label = ctk.CTkLabel(self.info_frame, text=f"{label_text}: 0", anchor="w", font=("Arial", 14))
            label.pack(fill="x", padx=18, pady=3)
            self.stats_labels[label_text] = label

        self.timing_labels = {}
        for direction in ["NORTH", "EAST", "SOUTH", "WEST"]:
            label = ctk.CTkLabel(self.info_frame, text=f"{direction} green time: 0s", anchor="w", font=("Arial", 14))
            label.pack(fill="x", padx=18, pady=3)
            self.timing_labels[direction] = label

        self.help_label = ctk.CTkLabel(
            self.info_frame,
            text="Only one direction moves at a time. Green opens the active road, yellow clears it, then the next direction turns green.",
            font=("Arial", 12),
            wraplength=280,
            justify="left"
        )
        self.help_label.pack(pady=(20, 10), padx=18)

        self.loop()
        self.root.mainloop()

    def read(self, cap):

        ret, frame = cap.read()

        if not ret or frame is None:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = cap.read()

        return frame

    def loop(self):

        counts = {"N": 0, "E": 0, "W": 0, "S": 0}

        statuses = self.signal.direction_status()
        remaining = self.signal.remaining_time()
        duration = self.signal.duration
        progress = self.signal.progress()

        frames = {}
        for direction in ["NORTH", "EAST", "WEST", "SOUTH"]:
            status = statuses[direction[0]]
            if status == "RED" and self.last_frames[direction] is not None:
                frame = self.last_frames[direction].copy()
            else:
                frame = self.read(self.caps[direction])
                if frame is None:
                    frame = self.last_frames[direction] if self.last_frames[direction] is not None else None

            if frame is not None:
                frame = cv2.resize(frame, (300, 200))
                self.last_frames[direction] = frame.copy()
            frames[direction] = frame

        for direction in ["NORTH", "EAST", "WEST", "SOUTH"]:
            status = statuses[direction[0]]
            frame = frames[direction]
            if frame is not None:
                frame = add_header(frame, direction, status, remaining)
                frame = add_border(frame, color_for_status(status))
            frames[direction] = frame

        if any(f is None for f in frames.values()):
            valid_frames = [f for f in frames.values() if f is not None]
            final = valid_frames[0] if valid_frames else None
        else:
            top = cv2.hconcat([frames["NORTH"], frames["EAST"]])
            bottom = cv2.hconcat([frames["WEST"], frames["SOUTH"]])
            final = cv2.vconcat([top, bottom])

        if final is not None:
            counts, final = get_counts(final)
        else:
            counts = {"N": 0, "E": 0, "W": 0, "S": 0}

        self.signal.update(counts)
        self.signal.step()
        statuses = self.signal.direction_status()
        remaining = self.signal.remaining_time()
        duration = self.signal.duration
        progress = self.signal.progress()

        total = sum(counts.values())
        ns_flow = counts["N"] + counts["S"]
        ew_flow = counts["E"] + counts["W"]
        current_direction = self.signal.state.split("_")[0]

        state_title = f"Phase: {current_direction}"
        if self.signal.state.endswith("YELLOW"):
            state_title += " (YELLOW)"

        self.state_label.configure(
            text=state_title,
            text_color="#34d399" if self.signal.state.endswith("GREEN") else "#fbbf24"
        )
        self.timer_label.configure(text=f"Remaining: {remaining}s")
        self.duration_label.configure(text=f"Current green length: {duration}s")
        self.progress.set(progress)
        self.progress.configure(progress_color="#34d399" if self.signal.state.endswith("GREEN") else "#fbbf24")

        self.stats_labels["Total vehicles"].configure(text=f"Total vehicles: {total}")
        self.stats_labels["NS flow"].configure(text=f"NS flow: {ns_flow}")
        self.stats_labels["EW flow"].configure(text=f"EW flow: {ew_flow}")
        self.stats_labels["NORTH"].configure(text=f"NORTH: {counts['N']}")
        self.stats_labels["EAST"].configure(text=f"EAST: {counts['E']}")
        self.stats_labels["WEST"].configure(text=f"WEST: {counts['W']}")
        self.stats_labels["SOUTH"].configure(text=f"SOUTH: {counts['S']}")

        self.timing_labels["NORTH"].configure(text=f"NORTH green time: {self.signal.planned_durations.get('N', 0)}s")
        self.timing_labels["EAST"].configure(text=f"EAST green time: {self.signal.planned_durations.get('E', 0)}s")
        self.timing_labels["SOUTH"].configure(text=f"SOUTH green time: {self.signal.planned_durations.get('S', 0)}s")
        self.timing_labels["WEST"].configure(text=f"WEST green time: {self.signal.planned_durations.get('W', 0)}s")

        if final is not None:
            img = Image.fromarray(cv2.cvtColor(final, cv2.COLOR_BGR2RGB))
            imgtk = CTkImage(light_image=img, size=(960, 640))
            self.video_label.configure(image=imgtk)
            self.video_label.image = imgtk

        self.root.after(50, self.loop)


# ---------------- RUN ----------------
if __name__ == "__main__":
    App()
