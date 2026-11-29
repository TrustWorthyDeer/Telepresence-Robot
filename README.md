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
  <li>⚡ <strong>Low-Latency Streaming:</strong> WebRTC/WHEP video from MediaMTX, plus a separate bidirectional WebRTC audio connection.</li>
  <li>🎙️ <strong>Two-Way I²S Audio:</strong> INMP441 microphone audio with Pi-side spectral noise reduction streams to the browser; browser push-to-talk sends audio to the MAX98357A amplifier and 3W, 8Ω speaker.</li>
  <li>📱 <strong>Mobile Dual-Thumb Cockpit UI:</strong> Touch-first joystick tracks with dynamic viewport notch handling (<code>dvh</code>) and custom landscape/portrait views.</li>
  <li>🔒 <strong>Secure Browser Access:</strong> Optional HTTPS/WSS for the controller and MediaMTX WebRTC signaling; the certificate must be trusted by the phone or computer using the page.</li>
  <li>🕹️ <strong>Control Safety:</strong> Single-driver lockout, stale-command rejection, 10Hz WebSocket heartbeats, and a watchdog that zeros motion commands when heartbeats stop. Motor output remains disabled until hardware is wired and explicitly enabled.</li>
  <li>⚙️ <strong>Software PWM Motor Driver:</strong> An <code>lgpio</code>-based software-PWM driver avoids the I²S hardware PWM pins; motor control is disabled by default pending hardware integration.</li>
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
      <td><strong>I²S Speaker Amplifier</strong></td>
      <td>MAX98357A mono amplifier module</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>I²S Microphone</strong></td>
      <td>INMP441 MEMS microphone module</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Speaker</strong></td>
      <td>3W, 8Ω speaker connected to the MAX98357A</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Power Bank</strong></td>
      <td>USB-C PD-capable power bank with a 12V output profile and sufficient power capacity for the robot</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>USB-C PD Trigger</strong></td>
      <td>Type-C QC/AFC/PD 2.0/3.0 to DC trigger board (the PD trigger module used in this build), configured to request 12V from the power bank</td>
      <td>1</td>
    </tr>
    <tr>
      <td><strong>Voltage Step-Down (Power)</strong></td>
      <td>LM2596 DC-to-DC Buck Converters (One tuned to 5V for Pi, one tuned to 6V for Motors)</td>
      <td>2</td>
    </tr>
  </tbody>
</table>

<h3>Direct Drive &amp; Power Architecture</h3>
<p>The system utilizes a direct-control topology with dedicated power isolation:</p>
<ul>
  <li><strong>Motor Control Pipeline:</strong> The Raspberry Pi receives high-level user commands from the web UI, calculates differential drive (skid steer) mixing, and outputs software-timed PWM via <code>lgpio</code> to the <strong>ZK-5AD Motor Driver</strong>.</li>
  <li><strong>Power Distribution:</strong> A USB-C PD-capable power bank supplies 12V through a PD trigger board configured to request that profile. Separate <strong>LM2596 buck converters</strong> step this supply down to 5V for the Pi and 6V for the motor driver. Verify that the bank, trigger board, wiring, and converters are rated for the combined load; keep the Pi and motor power rails appropriately isolated to reduce motor noise.</li>
  <li><strong>Audio:</strong> The INMP441 microphone and MAX98357A amplifier share the Pi's I²S clock lines; the amplifier drives the 3W 8Ω speaker.</li>
</ul>

<h3>Circuit Diagram &amp; Robot Photos</h3>
<p><em>[Insert schematic diagram here outlining Pi-to-ZK-5AD GPIO wiring, I²S audio wiring, the PD trigger, and buck-converter power rails.]</em></p>
<p><em>[Insert photos of the physical 4WD chassis and internal electronics bay here.]</em></p>

<hr />

<h2>📋 To Implement (Pending Hardware Integration)</h2>
<ul>
  <li><strong>Power Telemetry (Optional):</strong> If supply monitoring is desired in the UI, add a suitable voltage/current monitor for the 12V PD supply.</li>
</ul>

<hr />

<h2>📁 Repository Structure</h2>
<pre><code>├── app.py                  # Main entrypoint (launches MediaMTX &amp; HTTP(S)/WS server)
├── config.py               # Shared control, audio, and motor settings
├── audio/
│   ├── __init__.py
│   └── audio.py            # I2S microphone/speaker bridge
├── web/
│   ├── __init__.py
│   ├── webrtc.py           # WebRTC audio signaling and peer lifecycle
│   └── websocket.py        # Control WebSocket and state updates
├── mediamtx                # MediaMTX executable binary for Pi architecture
├── mediamtx.yml            # MediaMTX camera and streaming configuration
├── requirements.txt        # Minimal Python dependencies
├── LICENSE.md              # Non-Commercial License (PolyForm Noncommercial 1.0.0)
├── THIRD_PARTY_LICENSES.md # MediaMTX and third-party attributions
├── index.html              # Mobile/Desktop Web Cockpit UI
├── robot/
│   ├── motors.py           # Direct GPIO PWM motor driver control (ZK-5AD)
│   ├── state.py            # Robot state management
│   └── watchdog.py         # Safety watchdog and heartbeat monitor
├── start.sh                  # Starts the HTTPS server using the saved TLS files
├── static/
│   ├── css/
│   │   └── style.css       # Responsive touch layout &amp; viewport CSS
│   └── js/
│       ├── script.js       # Touch joystick UI logic
│       ├── webrtc.js       # WHEP video and bidirectional WebRTC audio client
│       └── websocket.js    # Telemetry connection &amp; heartbeat loop
└── tests/                  # Focused regression tests</code></pre>
<p>The focused regression tests are kept in <code>tests/</code>; they cover audio conversion, control freshness, motor PWM setup, shutdown, and watchdog behavior.</p>

<hr />

<h2>📚 Technical Resources &amp; Documentation</h2>
<p>These are the main libraries, protocols, algorithms, and hardware references used by the project.</p>
<ul>
  <li><strong>Backend and networking:</strong>
    <a href="https://docs.python.org/3/library/asyncio.html">Python asyncio</a> (async event loop),
    <a href="https://docs.aiohttp.org/en/stable/">aiohttp</a> (HTTP/HTTPS and WebSocket server),
    <a href="https://aiortc.readthedocs.io/en/latest/">aiortc</a> (Python WebRTC),
    and <a href="https://www.rfc-editor.org/rfc/rfc6455">WebSocket protocol (RFC 6455)</a>.
    Project entry point and configuration: <a href="./app.py"><code>app.py</code></a>,
    <a href="./config.py"><code>config.py</code></a>,
    <a href="./web/webrtc.py"><code>web/webrtc.py</code></a>,
    <a href="./web/websocket.py"><code>web/websocket.py</code></a>.
  </li>
  <li><strong>Browser communication:</strong>
    <a href="https://developer.mozilla.org/en-US/docs/Web/API/RTCPeerConnection">WebRTC RTCPeerConnection</a>,
    <a href="https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia">microphone capture with getUserMedia</a>,
    and <a href="https://datatracker.ietf.org/doc/draft-ietf-wish-whep/">WebRTC-HTTP Egress Protocol (WHEP)</a>
    for viewing the MediaMTX camera stream.
  </li>
  <li><strong>Video streaming:</strong>
    <a href="https://mediamtx.org/docs/kickoff/introduction">MediaMTX documentation</a>,
    <a href="https://mediamtx.org/docs/publish/raspberry-pi-cameras">Raspberry Pi camera publishing guide</a>,
    and <a href="https://github.com/bluenviron/mediamtx">MediaMTX source repository</a>.
    Project configuration: <a href="./mediamtx.yml"><code>mediamtx.yml</code></a>.
  </li>
  <li><strong>Audio capture, playback, and processing:</strong>
    <a href="https://pyav.org/docs/stable/">PyAV</a> (FFmpeg bindings),
    <a href="https://ffmpeg.org/ffmpeg-filters.html#arnndn">FFmpeg arnndn filter</a> (RNNoise-based neural noise suppression),
    <a href="https://github.com/xiph/rnnoise">RNNoise algorithm and library</a>,
    and <a href="https://github.com/GregorR/rnnoise-models/tree/master/beguiling-drafter-2018-08-30">the included speech model and its training notes</a>.
    The model's provenance is recorded in <a href="./THIRD_PARTY_LICENSES.md"><code>THIRD_PARTY_LICENSES.md</code></a>.
    <a href="https://people.csail.mit.edu/hubert/pyaudio/">PyAudio</a> and
    <a href="https://www.alsa-project.org/wiki/Main_Page">ALSA</a> are used for I²S audio-device access.
    Project audio pipeline: <a href="./audio/audio.py"><code>audio/audio.py</code></a>.
  </li>
  <li><strong>I²S hardware:</strong>
    <a href="https://learn.adafruit.com/adafruit-i2s-mems-microphone-breakout">Adafruit I²S MEMS microphone guide</a>
    (INMP441 wiring and setup) and
    <a href="https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp">Adafruit MAX98357A guide</a>
    (I²S amplifier wiring and setup).
  </li>
  <li><strong>GPIO and Raspberry Pi configuration:</strong>
    <a href="https://gpiozero.readthedocs.io/en/stable/">gpiozero</a> and its
    <a href="https://gpiozero.readthedocs.io/en/stable/api_pins.html#lgpio">LGPIO pin factory</a>
    (software PWM), <a href="http://abyz.me.uk/lg/lgpio.html">lgpio documentation</a>,
    and <a href="https://www.raspberrypi.com/documentation/computers/config_txt.html">Raspberry Pi <code>config.txt</code> reference</a>
    (device-tree overlays, including I²S). Project motor logic: <a href="./robot/motors.py"><code>robot/motors.py</code></a>.
  </li>
  <li><strong>Remote HTTPS access:</strong>
    <a href="https://github.com/FiloSottile/mkcert">mkcert</a> for locally trusted development certificates
    and <a href="https://tailscale.com/kb/1081/magicdns">Tailscale MagicDNS</a> for resolving devices on a tailnet.
    See <a href="#https-setup">HTTPS Setup</a> for certificate generation and device-trust instructions.
  </li>
</ul>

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
<p>The Pi's outgoing microphone track selects the INMP441's left channel (L/R is grounded) and applies 2x digital gain with clipping protection. The in-session <strong>Mic: Muted/Live</strong> button toggles browser microphone transmission; the mic starts muted. Use <strong>Suppression: On/Off</strong> to toggle the FFmpeg RNNoise filter on the Pi; suppression starts disabled. Its included speech model is trained for voice with background sounds such as fans, air conditioning, and computers. Strong suppression can affect quiet or distant speech. Digital gain raises noise too, and processing cannot replace microphone placement or vibration isolation. The browser's microphone processing settings apply to the browser-to-Pi audio direction, not this Pi microphone stream.</p>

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

<h3 id="https-setup">4. HTTPS Setup</h3>
<p>Browser microphone access requires a secure context. The app supports HTTPS for its UI/control/audio-signaling endpoints and enables HTTPS on MediaMTX's WebRTC signaling endpoint when certificate paths are supplied. The certificate must be trusted by the phone or computer opening the page, and must include the exact hostname or IP address used in the URL.</p>
<p>Install <code>mkcert</code> and generate one certificate covering both the Pi's local hostname and its Tailscale IPv4 address:</p>
<pre><code>sudo apt install mkcert
mkcert -install
PI_LOCAL_HOST="$(hostname -s).local"
PI_TAILSCALE_IP="$(tailscale ip -4)"
mkcert -cert-file "$HOME/telepresence.pem" \
  -key-file "$HOME/telepresence-key.pem" \
  "$PI_LOCAL_HOST" "$PI_TAILSCALE_IP"</code></pre>
<p>If you prefer the Tailscale MagicDNS name instead of its IP, include the Pi's full MagicDNS hostname as another name in the <code>mkcert</code> command. If the LAN name is not <code>&lt;hostname&gt;.local</code>, replace <code>PI_LOCAL_HOST</code> with the actual name you use.</p>
<p>Start the app from the project directory with <code>./start.sh</code>. The script sets the TLS paths to <code>$HOME/telepresence.pem</code> and <code>$HOME/telepresence-key.pem</code>, then runs the app using <code>.venv/bin/python</code> if available (otherwise <code>python3</code> from your PATH). If needed, make the script executable once with <code>chmod +x start.sh</code>.</p>
<p>Use <code>https://&lt;pi-local-hostname&gt;.local:8080</code> on the LAN or <code>https://&lt;pi-tailscale-ip&gt;:8080</code> over Tailscale. The Tailscale IP is included as an IP subject alternative name, so it must match the address in the URL. Tailscale encrypts the network connection but does not automatically make a browser trust the HTTPS certificate. <code>mkcert -install</code> trusts its certificate authority on the Pi only; install/trust the public <code>rootCA.pem</code> from <code>mkcert -CAROOT</code> on each phone or computer that will open the page. On iPhone/iPad, install the CA profile and enable full trust under <strong>Settings → General → About → Certificate Trust Settings</strong>; Chrome on iOS uses the iOS trust store. Never copy or share <code>rootCA-key.pem</code>. Keep the generated certificate and private key on the Pi and do not commit them. If TLS variables are unset, the app serves HTTP; opening that listener with <code>https://</code> causes an SSL protocol error. HTTPS MediaMTX signaling uses port <code>8889</code>; WebRTC media uses its configured ICE/UDP port.</p>

<hr />

<h3>5. Execution</h3>
<p>Start the robot server from the project directory:</p>
<pre><code>./start.sh</code></pre>
<p>To stop it cleanly, press <kbd>Ctrl</kbd>+<kbd>C</kbd> in that terminal. The app will shut down its background MediaMTX process as well.</p>

<blockquote>
  <p><strong>Note:</strong> Executing <code>app.py</code> automatically initializes and manages the background MediaMTX instance, starts the WebSockets control pipeline, and serves the browser UI.</p>
</blockquote>

<p>Once running, access the controller from a trusted browser using the HTTPS URL above. Connect and allow microphone access. Click <strong>Mic: Muted</strong> to start transmitting to the robot and click again to mute. Audio from the Pi microphone plays in the browser.</p>
<p>Motor PWM is generated in software by gpiozero's <code>LGPIOFactory</code> (lgpio's software PWM), not by the Pi's hardware PWM channels. The four motor inputs are configured for BCM GPIO 5, 6, 22, and 26 (physical header pins 29, 31, 15, and 37); GPIO22 is used because the audio overlay claims GPIO16. GPIO 12/13 share the PWM channels associated with I²S clock pins 18/19, so those pins and I²S GPIOs 18-21 are intentionally rejected. Motor control is enabled in <code>config.py</code>; keep the wheels raised when starting and testing the robot.</p>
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
