from time import sleep

from gpiozero import DigitalOutputDevice
from gpiozero.pins.lgpio import LGPIOFactory

from config import D0, D1, D2, D3


# BCM GPIO number (not physical header pin number).
GPIO_PIN = 22
MOTOR_GPIO_PINS = (D0, D1, D2, D3)


def main():
    if GPIO_PIN not in MOTOR_GPIO_PINS:
        raise ValueError(
            f"GPIO{GPIO_PIN} is not one of the configured motor GPIOs: "
            f"{MOTOR_GPIO_PINS}"
        )

    pin_factory = LGPIOFactory()
    outputs = {}
    try:
        for pin in MOTOR_GPIO_PINS:
            outputs[pin] = DigitalOutputDevice(
                pin,
                initial_value=False,
                pin_factory=pin_factory,
            )

        outputs[GPIO_PIN].on()
        print(
            f"BCM GPIO{GPIO_PIN} is HIGH; other motor GPIOs are LOW. "
            "Press Ctrl+C to stop."
        )
        while True:
            sleep(1)
    finally:
        for output in outputs.values():
            output.off()
            output.close()
        pin_factory.close()


if __name__ == "__main__":
    main()
