"""Tests for recurrence(): a schedule only on the frequencies Power Automate accepts it on, and the checker rule."""

import unittest

from flowkit import Actions, Flow, check, recurrence


class RecurrenceTest(unittest.TestCase):
    """recurrence() refuses a schedule Power Automate would refuse when the flow is turned on."""

    def test_hourly_with_minutes_raises(self) -> None:
        """Minutes on Hour is InvalidWorkflowTriggerRecurrenceSchedule in Power Automate."""
        with self.assertRaises(ValueError):
            recurrence("Hour", 1, minutes=[0])

    def test_week_days_need_week(self) -> None:
        """Week days on Day are refused too."""
        with self.assertRaises(ValueError):
            recurrence("Day", 1, week_days=["Monday"])

    def test_day_and_week_take_a_schedule(self) -> None:
        """A daily time and a weekly day are kept in the schedule."""
        tz = "Eastern Standard Time"
        self.assertEqual(
            recurrence("Day", 1, hours=[7], minutes=[30]),
            {
                "Recurrence": {
                    "type": "Recurrence",
                    "recurrence": {
                        "frequency": "Day",
                        "interval": 1,
                        "timeZone": tz,
                        "schedule": {"hours": [7], "minutes": [30]},
                    },
                }
            },
        )
        self.assertEqual(
            recurrence("Week", 1, hours=[7], week_days=["Monday"]),
            {
                "Recurrence": {
                    "type": "Recurrence",
                    "recurrence": {
                        "frequency": "Week",
                        "interval": 1,
                        "timeZone": tz,
                        "schedule": {"hours": [7], "weekDays": ["Monday"]},
                    },
                }
            },
        )

    def test_the_checker_flags_a_written_schedule_on_hour(self) -> None:
        """A definition not made with recurrence() (imported, edited) is checked too."""
        trigger: Actions = {
            "Recurrence": {
                "type": "Recurrence",
                "recurrence": {"frequency": "Hour", "interval": 1, "schedule": {"minutes": [0]}},
            }
        }
        problems = check(Flow(name="T", key="T", trigger=trigger, actions={}).definition())
        self.assertIn("Recurrence: a schedule's hours/minutes need frequency Day or Week, not Hour", problems)


if __name__ == "__main__":
    unittest.main()
