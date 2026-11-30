import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from ev_feeder_reconstruction import FeederConfig, charging_power_kw, ev_demand_profile


class ProfileTests(unittest.TestCase):
    def test_daily_energy_is_conserved_by_schedule(self):
        config = FeederConfig(chargers=10, charger_kw=7, charging_duration_hours=5)
        self.assertAlmostEqual(sum(ev_demand_profile(config)), 70.0)

    def test_schedule_wraps_across_midnight(self):
        config = FeederConfig(chargers=1, charger_kw=7, charging_start_hour=22, charging_duration_hours=4)
        profile = ev_demand_profile(config)
        self.assertEqual(profile[22:24], [1.75, 1.75])
        self.assertEqual(profile[0:2], [1.75, 1.75])
        self.assertEqual(len(profile), 24)

    def test_constant_power_and_current_relationship(self):
        self.assertEqual(charging_power_kw(7, 0.9, "constant-power"), 7)
        self.assertAlmostEqual(charging_power_kw(7, 0.9, "constant-current"), 6.3)


if __name__ == "__main__":
    unittest.main()
