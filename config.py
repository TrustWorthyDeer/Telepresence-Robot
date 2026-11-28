# Robot Safety & Watchdog Settings
COMMAND_TIMEOUT_MS = 500  # Stop robot if no command/heartbeat received within 500ms
MAX_CONTROL_AGE_MS = 500  # Reject control frames queued for longer than the watchdog timeout
WATCHDOG_INTERVAL = 0.1   # Watchdog loop check frequency in seconds (100ms)

# Motors Min & Max Threshold to overcome friction
PWM_MIN = 70
PWM_MAX = 255

# H-Bridge pin assignment (BCM). Software PWM pins avoid I2S and its PWM peers.
D0 = 5
D1 = 6
D2 = 16
D3 = 26

# Keep disabled until the motor driver is rewired to D0-D3 and tested safely.
MOTOR_CONTROL_ENABLED = False