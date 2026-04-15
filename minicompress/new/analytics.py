"""
Traffic Analytics Module - Phase 2

Analyzes historical traffic data from logs and generates:
- Daily/weekly reports
- Peak hour identification
- Bottleneck analysis
- Signal efficiency metrics
- Vehicle flow patterns
- Visualization charts

Usage:
    analytics = TrafficAnalytics()
    report = analytics.generate_daily_report()
    analytics.generate_html_report("report.html")
"""

import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
import statistics
from collections import defaultdict


class TrafficAnalytics:
    """Analyzes traffic data from CSV logs"""

    def __init__(self, log_dir="traffic_logs"):
        self.log_dir = Path(log_dir)
        self.today = datetime.now().strftime("%Y-%m-%d")
        self.signal_log = self.log_dir / f"signals_{self.today}.csv"
        self.vehicle_log = self.log_dir / f"vehicles_{self.today}.csv"
        self.event_log = self.log_dir / f"events_{self.today}.csv"

    def read_csv(self, filepath):
        """Safely read CSV file"""
        if not filepath.exists():
            return []
        try:
            with open(filepath, 'r') as f:
                reader = csv.DictReader(f)
                return list(reader)
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
            return []

    def get_vehicle_statistics(self):
        """Analyze vehicle count statistics"""
        rows = self.read_csv(self.vehicle_log)
        if not rows:
            return None

        stats = {
            'N': [], 'E': [], 'S': [], 'W': [], 'total': []
        }

        for row in rows:
            try:
                stats['N'].append(int(row.get('NORTH', 0)))
                stats['E'].append(int(row.get('EAST', 0)))
                stats['S'].append(int(row.get('SOUTH', 0)))
                stats['W'].append(int(row.get('WEST', 0)))
                stats['total'].append(int(row.get('Total', 0)))
            except ValueError:
                continue

        # Calculate metrics for each direction
        results = {}
        for direction in ['N', 'E', 'S', 'W', 'total']:
            if stats[direction]:
                results[direction] = {
                    'count': len(stats[direction]),
                    'total': sum(stats[direction]),
                    'average': statistics.mean(stats[direction]),
                    'max': max(stats[direction]),
                    'min': min(stats[direction]),
                    'stdev': statistics.stdev(stats[direction]) if len(stats[direction]) > 1 else 0,
                }

        return results

    def get_signal_statistics(self):
        """Analyze signal state transitions"""
        rows = self.read_csv(self.signal_log)
        if not rows:
            return None

        signal_durations = defaultdict(list)
        state_changes = 0
        direction_active_time = defaultdict(float)

        for i, row in enumerate(rows):
            try:
                state = row.get('Signal_State', '')
                duration = int(row.get('Green_Duration(s)', 0))
                direction = state.split('_')[0]

                if state.endswith('GREEN'):
                    signal_durations[direction].append(duration)
                    direction_active_time[direction] += duration

                if i > 0:
                    state_changes += 1
            except:
                continue

        # Calculate metrics
        results = {
            'total_state_changes': state_changes,
            'total_cycle_time': sum(direction_active_time.values()) + (state_changes * 5),  # 5s yellow per change
            'direction_timings': {}
        }

        for direction in ['N', 'E', 'S', 'W']:
            if signal_durations[direction]:
                results['direction_timings'][direction] = {
                    'avg_green_time': statistics.mean(signal_durations[direction]),
                    'max_green_time': max(signal_durations[direction]),
                    'min_green_time': min(signal_durations[direction]),
                    'total_green_time': sum(signal_durations[direction]),
                    'active_percentage': (direction_active_time[direction] / results['total_cycle_time'] * 100) if results['total_cycle_time'] > 0 else 0,
                }

        return results

    def get_bottleneck_analysis(self):
        """Identify bottlenecks (directions with consistently high traffic)"""
        vehicle_stats = self.get_vehicle_statistics()
        if not vehicle_stats:
            return None

        bottlenecks = []
        overall_avg = vehicle_stats['total']['average']

        for direction in ['N', 'E', 'S', 'W']:
            dir_avg = vehicle_stats[direction]['average']
            variance = ((dir_avg - overall_avg) / overall_avg * 100) if overall_avg > 0 else 0

            bottlenecks.append({
                'direction': direction,
                'avg_vehicles': dir_avg,
                'max_vehicles': vehicle_stats[direction]['max'],
                'variance_from_mean': variance,
                'severity': 'HIGH' if variance > 20 else 'MEDIUM' if variance > 10 else 'LOW'
            })

        # Sort by variance (highest to lowest)
        bottlenecks.sort(key=lambda x: x['variance_from_mean'], reverse=True)
        return bottlenecks

    def get_peak_hours(self, interval_minutes=30):
        """Identify peak traffic hours"""
        rows = self.read_csv(self.vehicle_log)
        if not rows:
            return None

        time_buckets = defaultdict(list)

        for row in rows:
            try:
                timestamp = row.get('Timestamp', '')
                if not timestamp:
                    continue

                # Parse time
                time_obj = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S.%f")
                hour = time_obj.hour
                minute = (time_obj.minute // interval_minutes) * interval_minutes
                bucket_key = f"{hour:02d}:{minute:02d}"

                total = int(row.get('Total', 0))
                time_buckets[bucket_key].append(total)
            except:
                continue

        # Calculate average for each time bucket
        peak_hours = []
        for time_key, values in sorted(time_buckets.items()):
            avg = statistics.mean(values)
            peak_hours.append({
                'time': time_key,
                'avg_vehicles': avg,
                'max_vehicles': max(values),
                'readings': len(values)
            })

        # Sort by average vehicles
        peak_hours.sort(key=lambda x: x['avg_vehicles'], reverse=True)
        return peak_hours

    def get_event_summary(self):
        """Summary of events (manual overrides, mode changes)"""
        rows = self.read_csv(self.event_log)
        if not rows:
            return None

        summary = {
            'manual_overrides': 0,
            'mode_changes': 0,
            'system_events': 0,
            'overrides_by_direction': defaultdict(int),
            'mode_change_log': []
        }

        for row in rows:
            event_type = row.get('Event_Type', '')
            direction = row.get('Direction', '')
            timestamp = row.get('Timestamp', '')

            if 'MANUAL_OVERRIDE' in event_type:
                summary['manual_overrides'] += 1
                if direction and direction != '-':
                    summary['overrides_by_direction'][direction] += 1

            elif 'MODE_CHANGE' in event_type:
                summary['mode_changes'] += 1
                summary['mode_change_log'].append({
                    'timestamp': timestamp,
                    'description': row.get('Description', '')
                })

            elif 'SYSTEM' in event_type:
                summary['system_events'] += 1

        return summary

    def generate_daily_report(self):
        """Generate comprehensive daily report"""
        report = {
            'date': self.today,
            'generated_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'vehicle_analysis': self.get_vehicle_statistics(),
            'signal_analysis': self.get_signal_statistics(),
            'bottleneck_analysis': self.get_bottleneck_analysis(),
            'peak_hours': self.get_peak_hours(),
            'event_summary': self.get_event_summary(),
        }

        return report

    def print_daily_report(self):
        """Print formatted daily report to console"""
        report = self.generate_daily_report()

        print("\n" + "="*70)
        print(f"📊 TRAFFIC ANALYTICS REPORT - {report['date']}")
        print("="*70)

        # Vehicle Statistics
        if report['vehicle_analysis']:
            print("\n🚗 VEHICLE STATISTICS")
            print("-" * 70)
            for direction in ['N', 'E', 'S', 'W']:
                stats = report['vehicle_analysis'][direction]
                print(f"  {direction:8s}: Avg={stats['average']:5.1f} | Max={stats['max']:3d} | "
                      f"Min={stats['min']:3d} | Total={stats['total']:5d}")

        # Signal Analysis
        if report['signal_analysis']:
            print("\n🚦 SIGNAL CONTROL ANALYSIS")
            print("-" * 70)
            print(f"  Total State Changes: {report['signal_analysis']['total_state_changes']}")
            print(f"  Total Cycle Time: {report['signal_analysis']['total_cycle_time']:.1f}s")
            print("\n  Direction Timing Breakdown:")
            for direction, timing in report['signal_analysis']['direction_timings'].items():
                print(f"    {direction}: Avg={timing['avg_green_time']:.1f}s | "
                      f"Active={timing['active_percentage']:.1f}%")

        # Bottleneck Analysis
        if report['bottleneck_analysis']:
            print("\n⚠️  BOTTLENECK ANALYSIS")
            print("-" * 70)
            for bottleneck in report['bottleneck_analysis'][:3]:  # Top 3
                print(f"  {bottleneck['direction']}: "
                      f"Avg={bottleneck['avg_vehicles']:.1f} vehicles | "
                      f"Severity={bottleneck['severity']}")

        # Peak Hours
        if report['peak_hours']:
            print("\n📈 PEAK HOURS (Top 5)")
            print("-" * 70)
            for peak in report['peak_hours'][:5]:
                print(f"  {peak['time']}: Avg={peak['avg_vehicles']:.1f} vehicles | "
                      f"Max={peak['max_vehicles']:3d} vehicles")

        # Event Summary
        if report['event_summary']:
            print("\n📋 EVENT SUMMARY")
            print("-" * 70)
            print(f"  Manual Overrides: {report['event_summary']['manual_overrides']}")
            print(f"  Mode Changes: {report['event_summary']['mode_changes']}")
            print(f"  System Events: {report['event_summary']['system_events']}")

        print("\n" + "="*70 + "\n")

        return report

    def generate_html_report(self, filename="traffic_report.html"):
        """Generate HTML report with styling"""
        report = self.generate_daily_report()

        html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Traffic Analytics Report - {report['date']}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        .header p {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        .content {{
            padding: 40px;
        }}
        .section {{
            margin-bottom: 40px;
        }}
        .section-title {{
            font-size: 1.8em;
            color: #333;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #667eea;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        .card {{
            background: #f8f9fa;
            border-radius: 10px;
            padding: 20px;
            border-left: 5px solid #667eea;
        }}
        .card-title {{
            font-weight: bold;
            color: #333;
            margin-bottom: 10px;
            font-size: 1.1em;
        }}
        .card-value {{
            font-size: 1.8em;
            color: #667eea;
            font-weight: bold;
        }}
        .card-subtitle {{
            color: #666;
            font-size: 0.9em;
            margin-top: 5px;
        }}
        .table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        .table th {{
            background: #667eea;
            color: white;
            padding: 12px;
            text-align: left;
        }}
        .table td {{
            padding: 12px;
            border-bottom: 1px solid #ddd;
        }}
        .table tr:hover {{
            background: #f5f5f5;
        }}
        .badge {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
        }}
        .badge-high {{
            background: #ff6b6b;
            color: white;
        }}
        .badge-medium {{
            background: #ffd93d;
            color: #333;
        }}
        .badge-low {{
            background: #51cf66;
            color: white;
        }}
        .footer {{
            background: #f8f9fa;
            padding: 20px;
            text-align: center;
            color: #666;
            border-top: 1px solid #ddd;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚦 Traffic Signal Analytics</h1>
            <p>Daily Report - {report['date']}</p>
            <p style="font-size: 0.9em; margin-top: 10px;">Generated: {report['generated_at']}</p>
        </div>

        <div class="content">
"""

        # Vehicle Statistics Section
        if report['vehicle_analysis']:
            html_content += '<div class="section">\n'
            html_content += '<h2 class="section-title">🚗 Vehicle Statistics</h2>\n'
            html_content += '<div class="grid">\n'

            for direction in ['N', 'E', 'S', 'W']:
                stats = report['vehicle_analysis'][direction]
                dir_names = {'N': 'NORTH', 'E': 'EAST', 'S': 'SOUTH', 'W': 'WEST'}
                html_content += f'''
                <div class="card">
                    <div class="card-title">↔️ {dir_names[direction]}</div>
                    <div class="card-value">{stats['average']:.1f}</div>
                    <div class="card-subtitle">Avg Vehicles | Max: {stats['max']}</div>
                </div>
'''
            html_content += '</div>\n</div>\n'

        # Signal Analysis Section
        if report['signal_analysis']:
            html_content += '<div class="section">\n'
            html_content += '<h2 class="section-title">🚦 Signal Control Analysis</h2>\n'
            html_content += '<table class="table">\n'
            html_content += '<tr><th>Direction</th><th>Avg Green Time</th><th>Active Time %</th></tr>\n'

            for direction, timing in report['signal_analysis']['direction_timings'].items():
                html_content += f'''
                <tr>
                    <td><strong>{direction}</strong></td>
                    <td>{timing['avg_green_time']:.1f}s</td>
                    <td>{timing['active_percentage']:.1f}%</td>
                </tr>
'''
            html_content += '</table>\n</div>\n'

        # Bottleneck Analysis Section
        if report['bottleneck_analysis']:
            html_content += '<div class="section">\n'
            html_content += '<h2 class="section-title">⚠️ Bottleneck Analysis</h2>\n'
            html_content += '<table class="table">\n'
            html_content += '<tr><th>Direction</th><th>Avg Vehicles</th><th>Max Vehicles</th><th>Severity</th></tr>\n'

            for bottleneck in report['bottleneck_analysis']:
                severity_class = f"badge-{bottleneck['severity'].lower()}"
                html_content += f'''
                <tr>
                    <td><strong>{bottleneck['direction']}</strong></td>
                    <td>{bottleneck['avg_vehicles']:.1f}</td>
                    <td>{bottleneck['max_vehicles']}</td>
                    <td><span class="badge {severity_class}">{bottleneck['severity']}</span></td>
                </tr>
'''
            html_content += '</table>\n</div>\n'

        # Peak Hours Section
        if report['peak_hours']:
            html_content += '<div class="section">\n'
            html_content += '<h2 class="section-title">📈 Peak Hours</h2>\n'
            html_content += '<table class="table">\n'
            html_content += '<tr><th>Time</th><th>Avg Vehicles</th><th>Max Vehicles</th></tr>\n'

            for peak in report['peak_hours'][:10]:
                html_content += f'''
                <tr>
                    <td><strong>{peak['time']}</strong></td>
                    <td>{peak['avg_vehicles']:.1f}</td>
                    <td>{peak['max_vehicles']}</td>
                </tr>
'''
            html_content += '</table>\n</div>\n'

        # Event Summary Section
        if report['event_summary']:
            html_content += '<div class="section">\n'
            html_content += '<h2 class="section-title">📋 Event Summary</h2>\n'
            html_content += '<div class="grid">\n'
            html_content += f'''
                <div class="card">
                    <div class="card-title">🔔 Manual Overrides</div>
                    <div class="card-value">{report['event_summary']['manual_overrides']}</div>
                </div>
                <div class="card">
                    <div class="card-title">🔄 Mode Changes</div>
                    <div class="card-value">{report['event_summary']['mode_changes']}</div>
                </div>
                <div class="card">
                    <div class="card-title">⚙️ System Events</div>
                    <div class="card-value">{report['event_summary']['system_events']}</div>
                </div>
'''
            html_content += '</div>\n</div>\n'

        html_content += '''
        </div>

        <div class="footer">
            <p>🚦 AI Traffic Signal Control System - Analytics Dashboard</p>
            <p style="margin-top: 10px; font-size: 0.9em;">For more information and detailed analysis, check the CSV logs in traffic_logs/ directory</p>
        </div>
    </div>
</body>
</html>
'''

        # Write HTML file
        output_path = Path(filename)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"✅ HTML report generated: {output_path}")
        return output_path


# Example usage
if __name__ == "__main__":
    analytics = TrafficAnalytics()
    analytics.print_daily_report()
    analytics.generate_html_report()
