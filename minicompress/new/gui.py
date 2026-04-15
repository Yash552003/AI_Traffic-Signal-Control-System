import cv2
import os
import customtkinter as ctk
from PIL import Image
from customtkinter import CTkImage
import webbrowser

from detector import get_counts
from signal_engine import TrafficSignal
from data_logger import TrafficDataLogger
from analytics import TrafficAnalytics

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
        self.root.geometry("1980x1020")
        self.root.state("zoomed")
        self.root.configure(fg_color="#0f1724")

        BASE = os.path.dirname(__file__)

        # Control mode: AI or MANUAL
        self.control_mode = "AI"  # "AI" or "MANUAL"
        self.manual_direction = "N"  # Default manual selection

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

        # Initialize data logger
        self.logger = TrafficDataLogger()
        self.logger.log_mode_change("AI_MODE", "System started")
        self.last_logged_state = None

        # Initialize analytics
        self.analytics = TrafficAnalytics()

        # ---------------- UI ----------------
        # Header Frame for Mode Selection
        self.header_frame = ctk.CTkFrame(self.root, fg_color="#111827")
        self.header_frame.pack(fill="x", padx=12, pady=(12, 0))

        self.mode_label = ctk.CTkLabel(self.header_frame, text="Control Mode:", font=("Arial", 14, "bold"))
        self.mode_label.pack(side="left", padx=10)

        self.ai_btn = ctk.CTkButton(
            self.header_frame, 
            text="AI MODE", 
            width=120, 
            height=35,
            font=("Arial", 12, "bold"),
            command=self.switch_to_ai,
            fg_color="#22c55e" if self.control_mode == "AI" else "#374151"
        )
        self.ai_btn.pack(side="left", padx=5)

        self.manual_btn = ctk.CTkButton(
            self.header_frame, 
            text="MANUAL MODE", 
            width=120, 
            height=35,
            font=("Arial", 12, "bold"),
            command=self.switch_to_manual,
            fg_color="#22c55e" if self.control_mode == "MANUAL" else "#374151"
        )
        self.manual_btn.pack(side="left", padx=5)

        self.analytics_btn = ctk.CTkButton(
            self.header_frame, 
            text="📊 ANALYTICS", 
            width=120, 
            height=35,
            font=("Arial", 12, "bold"),
            command=self.show_analytics,
            fg_color="#8b5cf6"
        )
        self.analytics_btn.pack(side="left", padx=5)

        # Main content frame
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

        # Manual Control Panel (hidden by default, shown when MANUAL mode is active)
        self.manual_control_frame = ctk.CTkFrame(self.info_frame, fg_color="#1f2937", corner_radius=10)
        self.manual_control_frame.pack(fill="x", padx=10, pady=(10, 0))

        self.manual_title = ctk.CTkLabel(
            self.manual_control_frame,
            text="🚨 MANUAL CONTROL",
            font=("Arial", 14, "bold"),
            text_color="#fbbf24"
        )
        self.manual_title.pack(pady=8)

        # Direction buttons grid
        self.manual_buttons_frame = ctk.CTkFrame(self.manual_control_frame, fg_color="transparent")
        self.manual_buttons_frame.pack(fill="x", padx=8, pady=8)

        self.manual_direction_buttons = {}
        directions_info = [
            ("NORTH", "N", "#ef4444"),
            ("EAST", "E", "#f97316"),
            ("SOUTH", "S", "#eab308"),
            ("WEST", "W", "#06b6d4"),
        ]

        for dir_name, dir_code, color in directions_info:
            btn = ctk.CTkButton(
                self.manual_buttons_frame,
                text=f"▶ {dir_name}",
                width=60,
                height=35,
                font=("Arial", 11, "bold"),
                fg_color=color,
                hover_color="#374151",
                command=lambda d=dir_code: self.set_manual_direction(d)
            )
            btn.pack(side="left", fill="x", expand=True, padx=3, pady=3)
            self.manual_direction_buttons[dir_code] = btn

        self.manual_status_label = ctk.CTkLabel(
            self.manual_control_frame,
            text="Selected: NORTH",
            font=("Arial", 11),
            text_color="#34d399"
        )
        self.manual_status_label.pack(pady=(0, 8))

        # Hide manual control panel initially (shown only in MANUAL mode)
        self.manual_control_frame.pack_forget()

        self.loop()
        self.root.mainloop()

    def switch_to_ai(self):
        """Switch to AI controlled mode"""
        self.control_mode = "AI"
        self.ai_btn.configure(fg_color="#22c55e")
        self.manual_btn.configure(fg_color="#374151")
        self.manual_control_frame.pack_forget()
        self.logger.log_mode_change("AI_MODE", "Switched from manual to automatic control")

    def switch_to_manual(self):
        """Switch to manual control mode"""
        self.control_mode = "MANUAL"
        self.manual_btn.configure(fg_color="#22c55e")
        self.ai_btn.configure(fg_color="#374151")
        self.manual_control_frame.pack(fill="x", padx=10, pady=(10, 0))
        self.logger.log_mode_change("MANUAL_MODE", "Switched from automatic to manual control")

    def set_manual_direction(self, direction_code):
        """Set the direction for manual control"""
        self.manual_direction = direction_code
        direction_names = {"N": "NORTH", "E": "EAST", "S": "SOUTH", "W": "WEST"}
        self.manual_status_label.configure(text=f"Selected: {direction_names[direction_code]}")
        # Update manual direction in signal engine
        self.signal.set_manual_direction(direction_code)
        # Log manual override
        self.logger.log_manual_override(direction_code, f"Manual control: {direction_names[direction_code]} signal activated")

    def show_analytics(self):
        """Display analytics report in new window"""
        # Generate HTML report
        report_file = "traffic_report_latest.html"
        self.analytics.generate_html_report(report_file)
        
        # Open in default browser
        report_path = os.path.abspath(report_file)
        webbrowser.open(f'file://{report_path}')
        
        # Also print to console
        self.analytics.print_daily_report()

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

        # Handle AI vs Manual mode
        if self.control_mode == "AI":
            self.signal.update(counts)
            self.signal.step()
        else:
            # Manual mode: only update count info, don't advance signal
            self.signal.update(counts)
            # Manual direction is already set via set_manual_direction()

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

        # Log vehicle counts
        self.logger.log_vehicle_counts(counts)

        # Log signal changes (when state changes)
        if self.last_logged_state != self.signal.state:
            self.logger.log_signal_change(self.signal.state, duration, counts)
            self.last_logged_state = self.signal.state

        # Determine timer color based on current signal state
        if self.signal.state.endswith("GREEN"):
            timer_color = "#34d399"  # Green
            progress_color = "#34d399"
        elif self.signal.state.endswith("YELLOW"):
            timer_color = "#fbbf24"  # Yellow
            progress_color = "#fbbf24"
        else:
            timer_color = "#ef4444"  # Red
            progress_color = "#ef4444"

        self.state_label.configure(
            text=state_title,
            text_color=timer_color
        )
        self.timer_label.configure(
            text=f"Remaining: {remaining}s",
            text_color=timer_color
        )
        self.duration_label.configure(
            text=f"Current green length: {duration}s",
            text_color=timer_color
        )
        self.progress.set(progress)
        self.progress.configure(progress_color=progress_color)

        self.stats_labels["Total vehicles"].configure(text=f"Total vehicles: {total}")
        self.stats_labels["NS flow"].configure(text=f"NS flow: {ns_flow}")
        self.stats_labels["EW flow"].configure(text=f"EW flow: {ew_flow}")
        self.stats_labels["NORTH"].configure(text=f"NORTH: {counts['N']}")
        self.stats_labels["EAST"].configure(text=f"EAST: {counts['E']}")
        self.stats_labels["WEST"].configure(text=f"WEST: {counts['W']}")
        self.stats_labels["SOUTH"].configure(text=f"SOUTH: {counts['S']}")

        # Update timing labels with direction-specific colors
        direction_codes = {"NORTH": "N", "EAST": "E", "SOUTH": "S", "WEST": "W"}
        for dir_name, dir_code in direction_codes.items():
            dir_status = statuses[dir_code]
            if dir_status == "GREEN":
                dir_color = "#34d399"  # Green
            elif dir_status == "YELLOW":
                dir_color = "#fbbf24"  # Yellow
            else:
                dir_color = "#ef4444"  # Red
            
            timing_text = f"{dir_name} green time: {self.signal.planned_durations.get(dir_code, 0)}s"
            self.timing_labels[dir_name].configure(
                text=timing_text,
                text_color=dir_color
            )

        if final is not None:
            img = Image.fromarray(cv2.cvtColor(final, cv2.COLOR_BGR2RGB))
            imgtk = CTkImage(light_image=img, size=(960, 640))
            self.video_label.configure(image=imgtk)
            self.video_label.image = imgtk

        self.root.after(50, self.loop)


# ---------------- RUN ----------------
if __name__ == "__main__":
    App()
