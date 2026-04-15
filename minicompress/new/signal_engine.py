import time


class TrafficSignal:

    def __init__(self):

        self.state = "N_GREEN"
        self.start_time = time.time()

        self.min_green = 30
        self.max_green = 90
        self.yellow_duration = 5
        self.duration = 30

        self.counts = {"N": 0, "S": 0, "E": 0, "W": 0}

    def update(self, counts):

        self.counts = counts
        self.planned_durations = self.compute_planned_durations()

        total = sum(counts.values())

        if total == 0:
            self.duration = 60
            return

        if self.state.endswith("GREEN"):
            direction = self.state.split("_")[0]
            self.duration = self.planned_durations.get(direction, self.min_green)
        else:
            self.duration = self.yellow_duration

    def compute_planned_durations(self):

        total = sum(self.counts.values())
        durations = {}

        if total == 0:
            return {d: 60 for d in ["N", "E", "S", "W"]}

        for direction in ["N", "E", "S", "W"]:
            freq = self.counts.get(direction, 0)
            ratio = freq / total
            durations[direction] = max(self.min_green, min(self.max_green, int(self.min_green + ratio * (self.max_green - self.min_green))))

        return durations

    def next_green_direction(self):

        current = self.state.split("_")[0]
        sequence = ["N", "E", "S", "W"]
        current_index = sequence.index(current)
        next_index = (current_index + 1) % 4
        return sequence[next_index]

    def step(self):

        now = time.time()
        elapsed = now - self.start_time

        if elapsed < self.duration:
            return self.state

        if self.state.endswith("GREEN"):
            self.state = f"{self.state.split('_')[0]}_YELLOW"
        else:
            next_dir = self.next_green_direction()
            self.state = f"{next_dir}_GREEN"

        self.start_time = now
        return self.state

    def set_manual_direction(self, direction_code):
        """Set manual direction and immediately make it GREEN"""
        if direction_code in ["N", "E", "S", "W"]:
            self.state = f"{direction_code}_GREEN"
            self.start_time = time.time()
            # Use the planned duration for this direction
            self.duration = self.planned_durations.get(direction_code, self.min_green)

    def remaining_time(self):

        remaining = self.duration - (time.time() - self.start_time)
        return max(0, int(remaining))

    def progress(self):

        elapsed = time.time() - self.start_time
        if self.duration <= 0:
            return 0.0
        return min(1.0, max(0.0, elapsed / self.duration))

    def direction_status(self):

        if self.state == "N_GREEN":
            return {"N": "GREEN", "E": "RED", "S": "RED", "W": "RED"}
        if self.state == "N_YELLOW":
            return {"N": "YELLOW", "E": "RED", "S": "RED", "W": "RED"}
        if self.state == "E_GREEN":
            return {"N": "RED", "E": "GREEN", "S": "RED", "W": "RED"}
        if self.state == "E_YELLOW":
            return {"N": "RED", "E": "YELLOW", "S": "RED", "W": "RED"}
        if self.state == "S_GREEN":
            return {"N": "RED", "E": "RED", "S": "GREEN", "W": "RED"}
        if self.state == "S_YELLOW":
            return {"N": "RED", "E": "RED", "S": "YELLOW", "W": "RED"}
        if self.state == "W_GREEN":
            return {"N": "RED", "E": "RED", "S": "RED", "W": "GREEN"}
        if self.state == "W_YELLOW":
            return {"N": "RED", "E": "RED", "S": "RED", "W": "YELLOW"}
        return {"N": "RED", "S": "RED", "E": "RED", "W": "RED"}
