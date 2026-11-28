import unittest
from unittest.mock import Mock, call, patch

from config import MOTOR_PWM_CONFLICT_PINS, MOTOR_PWM_FREQUENCY
from robot.motors import DirectPiMotorDriver


class SoftwareMotorDriverTests(unittest.TestCase):
    def test_uses_lgpio_software_pwm_on_safe_gpio_pins(self):
        factory = Mock()
        devices = [Mock() for _ in range(4)]
        with (
            patch("robot.motors._create_software_pwm_factory", return_value=factory),
            patch("robot.motors.PWMOutputDevice", side_effect=devices) as pwm_device,
        ):
            driver = DirectPiMotorDriver()

        self.assertEqual(
            pwm_device.call_args_list,
            [
                call(
                    pin,
                    initial_value=0,
                    frequency=MOTOR_PWM_FREQUENCY,
                    pin_factory=factory,
                )
                for pin in (5, 6, 22, 26)
            ],
        )
        self.assertTrue(set((5, 6, 22, 26)).isdisjoint(MOTOR_PWM_CONFLICT_PINS))

        driver.close()
        factory.close.assert_called_once()

    def test_rejects_i2s_and_hardware_pwm_peer_pins(self):
        with patch("robot.motors._create_software_pwm_factory") as factory:
            with self.assertRaisesRegex(ValueError, "conflict with I2S"):
                DirectPiMotorDriver(in1=12)

        factory.assert_not_called()

    def test_rejects_duplicate_motor_pins(self):
        with patch("robot.motors._create_software_pwm_factory") as factory:
            with self.assertRaisesRegex(ValueError, "distinct GPIO"):
                DirectPiMotorDriver(in1=5, in2=5)

        factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
