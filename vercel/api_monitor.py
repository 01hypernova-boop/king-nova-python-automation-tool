import time
import requests
from datetime import datetime, timedelta

class APIMonitor:
    def __init__(self, url, subscription_plan="free"):
        self.url = url
        self.subscription_plan = subscription_plan
        self.start_time = datetime.now()
        self.trial_period = timedelta(days=7)  # Free trial lasts 7 days
        self.response_times = []
        self.uptime_checks = 0
        self.downtime_checks = 0

    def is_trial_active(self):
        if self.subscription_plan == "free":
            return datetime.now() - self.start_time <= self.trial_period
        return True  # Paid plans have no trial restrictions

    def check_api(self):
        if not self.is_trial_active():
            print("Free trial expired. Please upgrade to a paid plan.")
            return

        try:
            start = time.time()
            response = requests.get(self.url, timeout=10)
            response_time = time.time() - start
            self.response_times.append(response_time)

            if response.status_code == 200:
                self.uptime_checks += 1
                print(f"API is up. Response time: {response_time:.2f} seconds.")
            else:
                self.downtime_checks += 1
                print(f"API is down. Status code: {response.status_code}")
        except requests.RequestException as e:
            self.downtime_checks += 1
            print(f"API is down. Error: {e}")

    def get_uptime_percentage(self):
        total_checks = self.uptime_checks + self.downtime_checks
        if total_checks == 0:
            return 0.0
        return (self.uptime_checks / total_checks) * 100

    def get_average_response_time(self):
        if not self.response_times:
            return 0.0
        return sum(self.response_times) / len(self.response_times)

    def display_summary(self):
        print("\n--- API Monitoring Summary ---")
        print(f"URL: {self.url}")
        print(f"Subscription Plan: {self.subscription_plan}")
        print(f"Uptime Percentage: {self.get_uptime_percentage():.2f}%")
        print(f"Average Response Time: {self.get_average_response_time():.2f} seconds")
        print(f"Total Uptime Checks: {self.uptime_checks}")
        print(f"Total Downtime Checks: {self.downtime_checks}")

# Example usage
if __name__ == "__main__":
    # Replace 'https://example.com' with the API URL you want to monitor
    monitor = APIMonitor("https://example.com", subscription_plan="free")

    # Simulate periodic checks
    for _ in range(5):
        monitor.check_api()
        time.sleep(5)  # Wait 5 seconds between checks

    # Display monitoring summary
    monitor.display_summary()