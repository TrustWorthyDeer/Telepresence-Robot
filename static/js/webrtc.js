let pcVideo = null;
let pcAudio = null;
let audioSignal = null;
let localAudioStream = null;
let localAudioTrack = null;
let audioSession = 0;
let noiseSuppressionEnabled = false;
let microphoneMuted = true;
const noiseSuppressionButton = document.getElementById('noiseSuppressionBtn');
const microphoneMuteButton = document.getElementById('micMuteBtn');

function updateNoiseSuppressionButton(enabled, connected) {
  noiseSuppressionEnabled = enabled;
  noiseSuppressionButton.disabled = !connected;
  noiseSuppressionButton.classList.toggle('active', enabled);
  noiseSuppressionButton.setAttribute('aria-pressed', String(enabled));
  noiseSuppressionButton.innerText = `Suppression: ${enabled ? 'On' : 'Off'}`;
}

function updateMicrophoneMuteButton(muted, connected) {
  microphoneMuted = muted;
  if (localAudioTrack) localAudioTrack.enabled = !muted;
  microphoneMuteButton.disabled = !connected;
  microphoneMuteButton.classList.toggle('active', !muted);
  microphoneMuteButton.setAttribute('aria-pressed', String(!muted));
  microphoneMuteButton.innerText = `Mic: ${muted ? 'Muted' : 'Live'}`;
  microphoneMuteButton.title = muted ? 'Unmute microphone' : 'Mute microphone';
  microphoneMuteButton.setAttribute(
    'aria-label',
    muted
      ? 'Microphone muted. Activate to unmute.'
      : 'Microphone live. Activate to mute.',
  );
}

noiseSuppressionButton.addEventListener('click', () => {
  if (!audioSignal || audioSignal.readyState !== WebSocket.OPEN) return;

  noiseSuppressionButton.disabled = true;
  try {
    audioSignal.send(
      JSON.stringify({
        type: 'audio_settings',
        noise_suppression_enabled: !noiseSuppressionEnabled,
      }),
    );
  } catch (error) {
    console.error('Could not update noise suppression:', error);
    updateNoiseSuppressionButton(
      noiseSuppressionEnabled,
      audioSignal.readyState === WebSocket.OPEN,
    );
  }
});

microphoneMuteButton.addEventListener('click', () => {
  if (!localAudioTrack || microphoneMuteButton.disabled) return;
  updateMicrophoneMuteButton(!microphoneMuted, true);
});

const waitForIceGathering = (peer) => {
  if (peer.iceGatheringState === 'complete') return Promise.resolve();

  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => {
      peer.removeEventListener('icegatheringstatechange', onStateChange);
      reject(new Error('Timed out waiting for ICE candidates.'));
    }, 15000);

    const onStateChange = () => {
      if (peer.iceGatheringState === 'complete') {
        clearTimeout(timeout);
        peer.removeEventListener('icegatheringstatechange', onStateChange);
        resolve();
      }
    };

    peer.addEventListener('icegatheringstatechange', onStateChange);
  });
};

const connectAudioPeer = async (peer, session) => {
  const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const socket = new WebSocket(`${wsProtocol}//${window.location.host}/ws`);
  audioSignal = socket;

  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, { once: true });
    socket.addEventListener(
      'error',
      () => reject(new Error('Could not open audio signaling socket.')),
      { once: true },
    );
  });

  if (session !== audioSession) throw new Error('Audio connection was cancelled.');

  const offer = await peer.createOffer();
  await peer.setLocalDescription(offer);
  await waitForIceGathering(peer);

  return new Promise((resolve, reject) => {
    let answered = false;
    socket.onmessage = async (event) => {
      const message = JSON.parse(event.data);
      if (message.type === 'error') {
        if (answered) {
          console.error('Audio settings error:', message.message);
          updateNoiseSuppressionButton(noiseSuppressionEnabled, true);
          return;
        }
        reject(new Error(message.message));
        return;
      }
      if (message.type === 'answer') {
        try {
          await peer.setRemoteDescription({
            type: 'answer',
            sdp: message.sdp,
          });
          if (typeof message.noise_suppression_enabled !== 'boolean') {
            throw new Error('Audio response omitted noise suppression state.');
          }
          answered = true;
          updateNoiseSuppressionButton(
            message.noise_suppression_enabled,
            true,
          );
          resolve();
        } catch (error) {
          reject(error);
        }
        return;
      }
      if (
        message.type === 'audio_settings' &&
        typeof message.noise_suppression_enabled === 'boolean'
      ) {
        updateNoiseSuppressionButton(message.noise_suppression_enabled, true);
      }
    };
    socket.onerror = () => {
      updateNoiseSuppressionButton(noiseSuppressionEnabled, false);
      if (!answered) reject(new Error('Audio signaling failed.'));
    };
    socket.onclose = () => {
      updateNoiseSuppressionButton(noiseSuppressionEnabled, false);
      if (!answered) reject(new Error('Audio signaling disconnected.'));
    };
    socket.send(
      JSON.stringify({
        type: 'offer',
        sdp: peer.localDescription.sdp,
      }),
    );
  });
};

async function startWebRTC() {
  const videoElement = document.getElementById('background-video');
  const audioElement = document.getElementById('audioElement');
  const statusDiv = document.getElementById('status');
  const session = ++audioSession;

  const mediaPromise =
    window.isSecureContext && navigator.mediaDevices?.getUserMedia
      ? navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: true,
            noiseSuppression: true,
            autoGainControl: true,
          },
          video: false,
        })
      : Promise.reject(
          new Error('Microphone access requires a trusted HTTPS connection.'),
        );

  try {
    statusDiv.innerText = 'Status: Connecting Video...';
    const videoProtocol =
      window.location.protocol === 'https:' ? 'https:' : 'http:';
    pcVideo = new RTCPeerConnection();
    pcVideo.addTransceiver('video', { direction: 'recvonly' });
    pcVideo.ontrack = (event) => {
      videoElement.srcObject = event.streams[0];
    };

    const videoOffer = await pcVideo.createOffer();
    await pcVideo.setLocalDescription(videoOffer);
    await waitForIceGathering(pcVideo);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    let response;
    try {
      response = await fetch(
        `${videoProtocol}//${window.location.hostname}:8889/cam/whep`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/sdp' },
          body: pcVideo.localDescription.sdp,
          signal: controller.signal,
        },
      );
    } catch (error) {
      if (error.name === 'AbortError') {
        throw new Error('Video signaling timed out on port 8889.');
      }
      throw error;
    } finally {
      clearTimeout(timeout);
    }
    if (!response.ok) {
      throw new Error(`Video signaling failed: ${response.status}`);
    }
    await pcVideo.setRemoteDescription({
      type: 'answer',
      sdp: await response.text(),
    });
  } catch (error) {
    console.error('Video streaming error:', error);
    statusDiv.innerText = `Status: Video unavailable (${error.message})`;
  }

  try {
    localAudioStream = await mediaPromise;
    if (session !== audioSession) {
      localAudioStream.getTracks().forEach((track) => track.stop());
      return;
    }

    localAudioTrack = localAudioStream.getAudioTracks()[0];
    updateMicrophoneMuteButton(true, false);
    pcAudio = new RTCPeerConnection();
    pcAudio.addTrack(localAudioTrack, localAudioStream);
    pcAudio.ontrack = (event) => {
      audioElement.srcObject =
        event.streams[0] || new MediaStream([event.track]);
      audioElement.play().catch((error) => {
        console.error('Pi audio playback failed:', error);
      });
    };

    statusDiv.innerText = 'Status: Connecting Audio...';
    await connectAudioPeer(pcAudio, session);
    if (session === audioSession) {
      updateMicrophoneMuteButton(true, true);
      statusDiv.innerText = 'Status: Connected';
    }
  } catch (error) {
    console.error('Audio streaming error:', error);
    updateMicrophoneMuteButton(true, false);
    statusDiv.innerText = `Status: Audio unavailable (${error.message})`;
  }
}

function stopWebRTC() {
  audioSession += 1;
  updateMicrophoneMuteButton(true, false);
  updateNoiseSuppressionButton(noiseSuppressionEnabled, false);

  if (audioSignal) {
    audioSignal.onclose = null;
    audioSignal.close();
    audioSignal = null;
  }
  if (pcVideo) {
    pcVideo.close();
    pcVideo = null;
  }
  if (pcAudio) {
    pcAudio.close();
    pcAudio = null;
  }
  if (localAudioStream) {
    localAudioStream.getTracks().forEach((track) => track.stop());
    localAudioStream = null;
    localAudioTrack = null;
  }

  document.getElementById('background-video').srcObject = null;
  document.getElementById('audioElement').srcObject = null;
  document.getElementById('status').innerText = 'Status: Disconnected';
}
