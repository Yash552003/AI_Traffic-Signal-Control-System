"""
Historical Data Logging for Traffic Signal System

Tracks:
- Signal state changes
- Vehicle counts per direction
- Manual mode activations
- System performance metrics

Usage:
    logger = TrafficDataLogger()
    logger.log_signal_change("N_GREEN", 45)
    logger.log_vehicle_counts({"N": 10, "E": 25, "S": 5, "W": 20})
    logger.log_manual_override("E", "Officer response")
"""

import csv
import os
from datetime import datetime
from pathlib import Path


class TrafficDataLogger:
    """Logs traffic signal and vehicle data for analysis"""

    def __init__(self, log_dir="traffic_logs"):
        """Initialize logger with directory for storing logs"""
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        # Create today's log files
        today = datetime.now().strftime("%Y-%m-%d")
        self.signal_log = self.log_dir / f"signals_{today}.csv"
        self.vehicle_log = self.log_dir / f"vehicles_{today}.csv"
        self.event_log = self.log_dir / f"events_{today}.csv"

        # Initialize CSV files if they don't exist
        self._init_csv_files()

        print(f"📊 Data Logger initialized in {self.log_dir}/")

    def _init_csv_files(self):
        """Create CSV headers if files don't exist"""
        # Signal log header
        if not self.signal_log.exists():
            with open(self.signal_log, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Timestamp', 'Signal_State', 'Green_Duration(s)',
                    'Total_Vehicles', 'N_Count', 'E_Count', 'S_Count', 'W_Count'
                ])

        # Vehicle log header (continuous tracking)
        if not self.vehicle_log.exists():
            with open(self.vehicle_log, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Timestamp', 'NORTH', 'EAST', 'SOUTH', 'WEST', 'Total'
                ])

        # Event log header (manual overrides, system events)
        if not self.event_log.exists():
            with open(self.event_log, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'Timestamp', 'Event_Type', 'Direction', 'Description'
                ])

    def log_signal_change(self, state, duration, counts=None):
        """
        Log signal state change

        Args:
            state: Signal state (e.g., "N_GREEN", "E_YELLOW")
            duration: Green time duration in seconds
            counts: Optional dict with vehicle counts {"N": 10, "E": 25, ...}
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        if counts is None:
            counts = {"N": 0, "E": 0, "S": 0, "W": 0}

        total = sum(counts.values())

        with open(self.signal_log, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                state,
                duration,
                total,
                counts.get("N", 0),
                counts.get("E", 0),
                counts.get("S", 0),
                counts.get("W", 0)
            ])

    def log_vehicle_counts(self, counts):
        """
        Log continuous vehicle counts

        Args:
            counts: Dict with counts {"N": 10, "E": 25, "S": 5, "W": 20}
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        total = sum(counts.values())

        with open(self.vehicle_log, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                counts.get("N", 0),
                counts.get("E", 0),
                counts.get("S", 0),
                counts.get("W", 0),
                total
            ])

    def log_manual_override(self, direction, reason=""):
        """
        Log manual mode override event

        Args:
            direction: Direction code (N, E, S, W)
            reason: Reason for override (optional)
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        with open(self.event_log, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                "MANUAL_OVERRIDE",
                direction,
                reason or "Traffic officer override"
            ])

    def log_mode_change(self, mode, description=""):
        """
        Log mode change (AI to Manual or vice versa)

        Args:
            mode: Mode name (AI_MODE, MANUAL_MODE)
            description: Additional description
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        with open(self.event_log, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                "MODE_CHANGE",
                "-",
                f"{mode}: {description}" if description else mode
            ])

    def log_system_event(self, event_type, description=""):
        """
        Log system event (errors, anomalies, etc.)

        Args:
            event_type: Type of event (ERROR, WARNING, ANOMALY, etc.)
            description: Event description
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

        with open(self.event_log, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                timestamp,
                f"SYSTEM_{event_type}",
                "-",
                description
            ])

    def get_statistics(self):
        """Generate statistics from today's logs"""
        stats = {
            'total_vehicles': 0,
            'peak_direction': None,
            'peak_count': 0,
            'average_vehicles': 0,
            'manual_overrides': 0,
            'mode_changes': 0,
        }

        # Read vehicle log
        if self.vehicle_log.exists():
            with open(self.vehicle_log, 'r') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                if rows:
                    totals = {"N": 0, "E": 0, "S": 0, "W": 0}
                    for row in rows:
                        for direction in ["N", "E", "S", "W"]:
                            try:
                                totals[direction] += int(row.get(direction, 0))
                            except:
                                pass

                    stats['peak_direction'] = max(totals, key=totals.get)
                    stats['peak_count'] = totals[stats['peak_direction']]
                    stats['total_vehicles'] = sum(totals.values())
                    stats['average_vehicles'] = stats['total_vehicles'] / len(rows) if rows else 0

        # Read event log
        if self.event_log.exists():
            with open(self.event_log, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    event = row.get('Event_Type', '')
                    if 'MANUAL_OVERRIDE' in event:
                        stats['manual_overrides'] += 1
                    elif 'MODE_CHANGE' in event:
                        stats['mode_changes'] += 1

        return stats

    def print_daily_summary(self):
        """Print summary of today's traffic data"""
        stats = self.get_statistics()

        print("\n" + "="*50)
        print("📊 DAILY TRAFFIC SUMMARY")
        print("="*50)
        print(f"Total Vehicles Detected: {stats['total_vehicles']}")
        print(f"Peak Direction: {stats['peak_direction']} with {stats['peak_count']} vehicles")
        print(f"Average Vehicles per Reading: {stats['average_vehicles']:.1f}")
        print(f"Manual Overrides: {stats['manual_overrides']}")
        print(f"Mode Changes: {stats['mode_changes']}")
        print("="*50 + "\n")

        return stats


# Example usage
if __name__ == "__main__":
    logger = TrafficDataLogger()

    # Log some sample data
    logger.log_mode_change("AI_MODE", "System started")
    logger.log_signal_change("N_GREEN", 45, {"N": 10, "E": 5, "S": 3, "W": 2})
    logger.log_vehicle_counts({"N": 10, "E": 5, "S": 3, "W": 2})

    logger.log_signal_change("N_YELLOW", 5, {"N": 10, "E": 5, "S": 3, "W": 2})
    logger.log_signal_change("E_GREEN", 60, {"N": 2, "E": 25, "S": 8, "W": 15})
    logger.log_vehicle_counts({"N": 2, "E": 25, "S": 8, "W": 15})

    logger.log_manual_override("S", "Emergency response")
    logger.log_mode_change("MANUAL_MODE", "Emergency situation")

    logger.print_daily_summary()

    print("✅ Sample logs created in 'traffic_logs/' directory")
