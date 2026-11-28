<div align="center">
  <h1>🤖 WebRTC Telepresence Robot Controller</h1>
  <p>An ultra-low-latency, mobile-responsive WebRTC &amp; WebSocket control suite for Raspberry Pi telepresence robots.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/WebRTC-WHEP-333333?style=for-the-badge&amp;logo=webrtc&amp;logoColor=white" alt="WebRTC" />
    <img src="https://img.shields.io/badge/aiohttp-AsyncIO-2C5BB4?style=for-the-badge" alt="aiohttp" />
    <img src="https://img.shields.io/badge/Open%20Source-Yes-success?style=for-the-badge" alt="Open Source" />
    <img src="https://img.shields.io/badge/License-Non--Commercial-red?style=for-the-badge" alt="License" />
  </p>
</div>

<hr />

<h2>🌟 Key Features</h2>
<ul>
  <li>📹 <strong>Full 4:3 Uncropped Sensor Feed:</strong> Configured for native <code>1280x960 @ 30fps</code> camera capture to maximize vertical ground visibility ahead of the robot.</li>
  <li>🚀 <strong>Embedded MediaMTX Subprocess:</strong> The Python backend automatically manages, launches, and monitors the MediaMTX binary—no separate terminal processes required.</li>
  <li>⚡ <strong>Ultra-Low Latency Video &amp; Audio:</strong> Hardware-accelerated WebRTC (WHEP) video streaming and bidirectional WebRTC audio.</li>
  <li>🎙️ <strong>Bidirectional I²S Audio:</strong> Push-to-talk browser microphone audio to the Pi speaker and live Pi microphone audio to the browser.</li>
  <li>📱 <strong>Mobile Dual-Thumb Cockpit UI:</strong> Touch-first joystick tracks with dynamic viewport notch handling (<code>dvh</code>) and custom landscape/portrait views.</li>
  <li>🔒 <strong>Single-Client Lockout:</strong> Hardware safety enforcement ensuring only one active driver can control the robot at a time.</li>
  <li>📡 <strong>10Hz Telemetry &amp; Safety Watchdog:</strong> Continuous WebSocket heartbeat loop that automatically halts motors if signal is lost.</li>
</ul>

<hr />

<h2>🛠 Hardware &amp; Architecture</h2>

<h3>Bill of Materials (BOM) &amp; Components</h3>
<table border="1" cellpadding="8" cellspacing="0" style="border-collapse: collapse; width: 100%;">
  <thead>
    <tr style="background-color: rgba(255,255,255,0.05);">
      <th>Component</th>
      <th>Description</th>
      <th>Qty</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Main Controller</strong></td>
      <td>Raspberry Pi (4, 5, or Zero 2W) running Raspberry Pi OS (hosts web backend, video server, &amp; direct GPIO motor control)</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Camera Module</strong></td>
      <td>Raspberry Pi Camera Module (Wide-angle recommended, capturing 1280x960 @ 30fps)</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Motor Driver</strong></td>
      <td>ZK-5AD H-Bridge Motor Driver (wired directly to Raspberry Pi GPIOs)</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Chassis</strong></td>
      <td>4WD differential drive robot chassis and motors</td>
      <td>1 set</td>
    </tr>
    <tr>
      <td><strong>Battery Management</strong></td>
      <td>20A 3S BMS module for battery protection and balancing</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Voltage Step-Down (Power)</strong></td>
      <td>LM2596 DC-to-DC Buck Converters (One tuned to 5V for Pi, one tuned to 6V for Motors)</td>
      <td>2</td>
    </tr>
    <tr>
      <td><strong>Voltage Step-Down (Charging)</strong></td>
      <td>XL4015 DC-to-DC Buck Converter (Steps down 15-20V input source to 12.6V for 3S battery charging)</td>
      <td>1</td>
    </tr>
  </tbody>
</table>

<h3>Direct Drive &amp; Power Architecture</h3>
<p>The system utilizes a direct-control topology with dedicated power isolation:</p>
<ul>
  <li><strong>Motor Control Pipeline:</strong> The Raspberry Pi receives high-level user commands from the web UI, calculates differential drive (skid steer) mixing, and outputs software-timed PWM via <code>lgpio</code> to the <strong>ZK-5AD Motor Driver</strong>.</li>
  <li><strong>Power Distribution:</strong> The robot is powered by a 3S lithium pack managed safely by a <strong>20A 3S BMS</strong>. To prevent motor noise from resetting the Pi, power is split using two isolated <strong>LM2596 buck converters</strong>: one supplying a steady 5V to the Pi, and the other supplying 6V to the ZK-5AD.</li>
  <li><strong>Onboard Charging:</strong> An <strong>XL4015 buck converter</strong> is integrated into the chassis to act as a charging regulator, taking higher-voltage inputs (15-20V) and stepping them down to a safe 12.6V to charge the 3S pack through the BMS.</li>
</ul>

<h3>Circuit Diagram &amp; Robot Photos</h3>
<p><em>[Insert schematic diagram here outlining Pi-to-ZK-5AD GPIO wiring, buck converter power rails, and BMS integration.]</em></p>
<p><em>[Insert photos of the physical 4WD chassis and internal electronics bay here.]</em></p>

<hr />

<h2>📋 To Implement (Pending Hardware Integration)</h2>
<ul>
  <li><strong>Dashboard Telemetry (Optional):</strong> If battery monitoring is desired in the UI in the future, integrate an I2C ADC (like an INA219) to read the 3S voltage pack directly to the Pi.</li>
</ul>

<hr />

<h2>📁 Repository Structure</h2>
<pre><code>├── app.py                  # Main entrypoint (launches MediaMTX &amp; HTTP(S)/WS server)
├── config.py               # Application configuration parameters
├── mediamtx                # MediaMTX executable binary for Pi architecture
├── mediamtx.yml            # MediaMTX camera and streaming configuration
├── requirements.txt        # Minimal Python dependencies
├── LICENSE                 # Non-Commercial License (PolyForm Noncommercial 1.0.0)
├── THIRD_PARTY_LICENSES.md # MediaMTX and third-party attributions
├── index.html              # Mobile/Desktop Web Cockpit UI
├── robot/
│   ├── audio.py            # I2S microphone/speaker bridge for WebRTC audio
│   ├── motors.py           # Direct GPIO PWM motor driver control (ZK-5AD)
│   ├── state.py            # Robot state management
│   ├── watchdog.py         # Safety watchdog and heartbeat monitor
│   ├── webrtc.py           # WebRTC audio signaling and peer lifecycle
│   └── websocket.py        # Async Python WebSocket handler &amp; safety lock
└── static/
    ├── css/
    │   └── style.css       # Responsive touch layout &amp; viewport CSS
    └── js/
        ├── script.js       # Touch joystick UI logic
        ├── webrtc.js       # WHEP video and bidirectional WebRTC audio client
        └── websocket.js    # Telemetry connection &amp; heartbeat loop</code></pre>

<hr />

<h2>🚀 Installation &amp; Setup</h2>

<h3>1. Prerequisites</h3>
<ul>
  <li><strong>Hardware:</strong> Raspberry Pi (3B+, 4, 5, or Zero 2W) running Raspberry Pi OS.</li>
  <li><strong>Camera:</strong> Raspberry Pi Camera Module connected and enabled.</li>
  <li><strong>MediaMTX Binary:</strong> Ensure the <code>mediamtx</code> binary matching your Raspberry Pi architecture is placed in the root directory and made executable:
    <pre><code>chmod +x mediamtx</code></pre>
  </li>
</ul>

<hr />

<h3>2. Enable the I²S Audio Hardware</h3>
<p>For the MAX98357A speaker amplifier and INMP441 microphone on the shared I²S bus, use the Raspberry Pi <code>googlevoicehat-soundcard</code> overlay. It provides the full-duplex 48 kHz stereo interface used by the software; the MAX98357A receives playback data directly from GPIO 21.</p>
<p><strong>Do not also enable <code>dtoverlay=max98357a</code>.</strong> Both overlays register a sound card on the same I²S sound node, so loading both conflicts. The MAX98357A breakout handles its SD/MODE state on-board.</p>
<ol>
  <li>Edit <code>/boot/firmware/config.txt</code> on Bookworm/Trixie (older Raspberry Pi OS versions use <code>/boot/config.txt</code>).</li>
  <li>Comment out <code>dtparam=audio=on</code> if it is enabled, and add:
    <pre><code>dtoverlay=googlevoicehat-soundcard</code></pre>
  </li>
  <li>Reboot once after saving:
    <pre><code>sudo reboot</code></pre>
  </li>
</ol>
<p>Adafruit's INMP441-compatible I²S microphone guide calls for one reboot after enabling its overlay. Its MAX98357A manual setup also calls for one reboot. The second reboot mentioned in Adafruit's older installer instructions is only for desktop volume-control detection after testing; it is not required for this headless robot setup.</p>
<p>After reboot, confirm the sound card appears in both <code>aplay -l</code> and <code>arecord -l</code>. Use the card number shown there in <code>speaker-test -D plughw:&lt;card&gt;,0 -c 2 -r 48000</code> to test speaker output, and <code>arecord -D plughw:&lt;card&gt;,0 -c 2 -r 48000 -f S32_LE -d 5 /tmp/i2s-mic-test.wav</code> to test the microphone.</p>
<p>The wiring is: MAX98357A DIN=GPIO21, INMP441 SD=GPIO20, and shared BCLK=GPIO18 / LRC or WS=GPIO19. Keep the microphone powered from 3.3V and the amplifier from 5V. A single mono INMP441 occupies one channel of the stereo I²S capture stream.</p>
<p>The browser microphone track selects the INMP441's left channel (L/R is grounded) and applies 2x digital gain with clipping protection. This is roughly 12 dB louder than the previous stereo-to-mono average; digital gain also raises noise and cannot replace microphone placement.</p>

<hr />

<h3>3. Install Dependencies</h3>
<ol>
  <li>
    Clone the repository to your Raspberry Pi:
    <pre><code>git clone https://github.com/TrustWorthyDeer/telepresence-robot.git
cd telepresence-robot</code></pre>
  </li>
  <li>
    Install the PortAudio headers needed to build PyAudio:
    <pre><code>sudo apt install -y portaudio19-dev python3-gpiozero python3-lgpio</code></pre>
  </li>
  <li>
    Create a clean virtual environment with system site-packages (required for GPIO):
    <pre><code>python3 -m venv --system-site-packages .venv
source .venv/bin/activate</code></pre>
  </li>
  <li>
    Install required packages:
    <pre><code>pip install -r requirements.txt</code></pre>
  </li>
</ol>

<hr />

<h3>4. HTTPS Setup</h3>
<p>Browser microphone access requires a secure context. The app supports HTTPS for its UI/control/audio-signaling endpoints and enables HTTPS on MediaMTX's WebRTC signaling endpoint when certificate paths are supplied. Use a certificate trusted by the browser and valid for the Pi's hostname; a browser warning for an untrusted/self-signed certificate can still prevent microphone access.</p>
<p>Set the certificate and private-key paths before starting the app (do not commit the key):</p>
<pre><code>export TELEPRESENCE_TLS_CERT=/path/to/pi-fullchain.pem
export TELEPRESENCE_TLS_KEY=/path/to/pi-private-key.pem</code></pre>
<p>Run both exports in the same shell before <code>python app.py</code>. If either variable is missing, the app serves plain HTTP; opening that listener with <code>https://</code> causes a browser SSL protocol error. Then browse to <code>https://&lt;certificate-hostname&gt;:8080</code>. The certificate must include that exact hostname (for example, <code>rcpi.local</code>) and be trusted by the browser. A self-signed certificate warning is not sufficient for microphone access. HTTPS MediaMTX signaling uses port <code>8889</code>; WebRTC media continues over its configured ICE/UDP port.</p>

<hr />

<h3>5. Execution</h3>
<p>Run the main application script:</p>
<pre><code>python app.py</code></pre>

<blockquote>
  <p><strong>Note:</strong> Executing <code>app.py</code> automatically initializes and manages the background MediaMTX instance, starts the WebSockets control pipeline, and serves the browser UI.</p>
</blockquote>

<p>Once running, access the controller from a trusted browser using the HTTPS URL above. Connect, allow microphone access, and hold <strong>Hold to Talk</strong> to transmit to the robot. Audio from the Pi microphone plays in the browser.</p>
<p>Motor PWM is generated in software by gpiozero's <code>LGPIOFactory</code> (lgpio's software PWM), not by the Pi's hardware PWM channels. If reconnecting the motor driver, wire its four inputs to BCM GPIO 5, 6, 16, and 26 (physical header pins 29, 31, 36, and 37). GPIO 12/13 share the PWM channels associated with I²S clock pins 18/19, so those pins and I²S GPIOs 18-21 are intentionally rejected. Motor control remains disabled in <code>config.py</code> until the driver is rewired and tested safely.</p>
<p>If MediaMTX reports that the camera is busy, stop any other camera application or MediaMTX instance. The app now starts its managed MediaMTX process in its own process group and stops that group on shutdown so its camera helper is not left running.</p>

<hr />

<h2>🤖 AI Assistance Disclaimer</h2>
<p>Portions of this codebase, documentation, and interface layout were developed with the assistance of artificial intelligence (AI) tools. The architecture, implementation, and logic have been reviewed and tested for use in this telepresence robot control system.</p>

<hr />

<h2>📜 License &amp; Usage Rights</h2>
<p>This project is licensed under the <strong>PolyForm Noncommercial License 1.0.0</strong>.</p>
<ul>
  <li><strong>Non-Commercial Use Only:</strong> You are free to view, modify, and run this code for personal, educational, or research purposes.</li>
  <li><strong>Commercial Restriction:</strong> Any commercial use, monetization, or incorporation into paid products/services is strictly prohibited.</li>
</ul>
<p>See the full text in the <a href="LICENSE.md">LICENSE.md</a> file. Third-party software licenses are acknowledged in <a href="THIRD_PARTY_LICENSES.md">THIRD_PARTY_LICENSES.md</a>.</p>
