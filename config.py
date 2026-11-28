from pathlib import Path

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

# I2S audio capture and WebRTC frame settings.
AUDIO_SAMPLE_RATE = 48000
AUDIO_CHANNELS = 2
AUDIO_SAMPLES_PER_FRAME = 960
AUDIO_CARD_NAME_HINTS = ("voicehat", "i2s")
AUDIO_MIC_GAIN = 2
AUDIO_S32_MIN = -(1 << 31)
AUDIO_S32_MAX = (1 << 31) - 1
AUDIO_NOISE_MODEL_PATH = (
    Path(__file__).resolve().parent / "audio" / "models" / "bd.rnnn"
)
# FFmpeg arnndn mix: 1.0 uses the denoised signal; lower values blend input back in.
AUDIO_NOISE_MIX = 1.0

# Software PWM settings. Excluded GPIOs overlap I2S or its hardware PWM peers.
MOTOR_PWM_FREQUENCY = 1000
MOTOR_PWM_CONFLICT_PINS = frozenset({12, 13, 18, 19, 20, 21})