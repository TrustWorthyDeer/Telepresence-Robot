from gpiozero import PWMOutputDevice

from config import (
    D0,
    D1,
    D2,
    D3,
    MOTOR_PWM_CONFLICT_PINS,
    MOTOR_PWM_FREQUENCY,
    PWM_MAX,
    PWM_MIN,
)


def _create_software_pwm_factory():
    try:
        from gpiozero.pins.lgpio import LGPIOFactory
    except ImportError as exc:
        raise RuntimeError(
            "lgpio is required for software PWM; install python3-lgpio."
        ) from exc
    return LGPIOFactory()


class DirectPiMotorDriver:
    def __init__(
        self,
        in1=D0,
        in2=D1,
        in3=D2,
        in4=D3,
        min_pwm=PWM_MIN,
        max_pwm=PWM_MAX,
    ):
        pins = (in1, in2, in3, in4)
        if len(set(pins)) != len(pins):
            raise ValueError("Each motor input must use a distinct GPIO pin.")
        conflicts = set(pins) & MOTOR_PWM_CONFLICT_PINS
        if conflicts:
            raise ValueError(
                f"Motor GPIO pins conflict with I2S or its hardware PWM channels: "
                f"{sorted(conflicts)}"
            )

        self.pin_factory = _create_software_pwm_factory()
        self.devices = []
        try:
            self.left_in1 = self._create_pwm_device(in1)
            self.left_in2 = self._create_pwm_device(in2)
            self.right_in3 = self._create_pwm_device(in3)
            self.right_in4 = self._create_pwm_device(in4)
        except Exception:
            for device in reversed(self.devices):
                device.close()
            self.pin_factory.close()
            raise

        # Minimum PWM required to overcome motor/chassis static friction
        self.min_pwm = min_pwm
        self.max_pwm = max_pwm

    def _create_pwm_device(self, pin):
        device = PWMOutputDevice(
            pin,
            initial_value=0,
            frequency=MOTOR_PWM_FREQUENCY,
            pin_factory=self.pin_factory,
        )
        self.devices.append(device)
        return device

    def set_motors(self, throttle: float, steering: float):
        
        # throttle: [-1.0 to 1.0]
        # steering: [-1.0 to 1.0]

        # Differential drive (skid steer) calculations
        left_speed = throttle + steering
        right_speed = throttle - steering

        # Normalize speeds within [-1.0, 1.0]
        max_val = max(abs(left_speed), abs(right_speed))
        if max_val > 1.0:
            left_speed /= max_val
            right_speed /= max_val

        # LEFT MOTOR FIX: IN2 is Forward, IN1 is Reverse
        self._drive_side(self.left_in2, self.left_in1, left_speed)
        
        # RIGHT MOTOR FIX: IN3 is Forward, IN4 is Reverse
        self._drive_side(self.right_in3, self.right_in4, right_speed)

    def _drive_side(self, pwm_fwd, pwm_rev, speed: float):
        speed = max(-1.0, min(1.0, speed))  # Clamp between -1.0 and 1.0
        abs_speed = abs(speed)

        if abs_speed > 0.001:  # Non-zero speed input
            # Map [0.0 ... 1.0] to [min_pwm ... max_pwm] and convert to gpiozero duty cycle [0.0 ... 1.0]
            pwm_value = (self.min_pwm + abs_speed * (self.max_pwm - self.min_pwm)) / 255.0

            if speed > 0:  # Forward
                pwm_fwd.value = pwm_value
                pwm_rev.value = 0.0
            else:          # Reverse
                pwm_fwd.value = 0.0
                pwm_rev.value = pwm_value
        else:  # Stop
            pwm_fwd.value = 0.0
            pwm_rev.value = 0.0

    def stop(self):
        self.left_in1.value = 0.0
        self.left_in2.value = 0.0
        self.right_in3.value = 0.0
        self.right_in4.value = 0.0

    def close(self):
        self.stop()
        for device in self.devices:
            device.close()
        self.pin_factory.close()