import time


class TrafficSignal:

    def __init__(self):

        self.state = "NS"
        self.start_time = time.time()

        self.min_green = 10
        self.max_green = 90
        self.duration = 30

        self.counts = {"N": 0, "S": 0, "E": 0, "W": 0}

    def update(self, counts):

        self.counts = counts

        ns = counts["N"] + counts["S"]
        ew = counts["E"] + counts["W"]
        total = ns + ew

        if total == 0:
            self.duration = 30
            return

        if self.state == "NS":
            active = ns
        else:
            active = ew

        ratio = active / total
        self.duration = max(self.min_green, min(self.max_green, int(20 + ratio * 70)))

    def step(self):

        now = time.time()
        elapsed = now - self.start_time

        if elapsed < self.min_green:
            return self.state

        if elapsed >= self.duration:
            self.state = "EW" if self.state == "NS" else "NS"
            self.start_time = now

        return self.state

    def remaining_time(self):

        remaining = self.duration - (time.time() - self.start_time)
        return max(0, int(remaining))

    def progress(self):

        elapsed = time.time() - self.start_time
        if self.duration <= 0:
            return 0.0
        return min(1.0, max(0.0, elapsed / self.duration))
