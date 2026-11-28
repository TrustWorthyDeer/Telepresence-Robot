let pcVideo = null;
let pcAudio = null;
let audioSignal = null;
let localAudioStream = null;
let localAudioTrack = null;
let audioSession = 0;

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
    socket.onmessage = async (event) => {
      const message = JSON.parse(event.data);
      if (message.type === 'error') {
        reject(new Error(message.message));
        return;
      }
      if (message.type === 'answer') {
        try {
          await peer.setRemoteDescription({
            type: 'answer',
            sdp: message.sdp,
          });
          resolve();
        } catch (error) {
          reject(error);
        }
      }
    };
    socket.onerror = () => reject(new Error('Audio signaling failed.'));
    socket.onclose = () => reject(new Error('Audio signaling disconnected.'));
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
  const talkButton = document.getElementById('talkBtn');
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
    localAudioTrack.enabled = false;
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
      talkButton.disabled = false;
      statusDiv.innerText = 'Status: Connected';
    }
  } catch (error) {
    console.error('Audio streaming error:', error);
    talkButton.disabled = true;
    statusDiv.innerText = `Status: Audio unavailable (${error.message})`;
  }
}

function setPushToTalk(enabled) {
  if (!localAudioTrack) return;
  localAudioTrack.enabled = enabled;
  const button = document.getElementById('talkBtn');
  button.classList.toggle('active', enabled);
  button.setAttribute('aria-pressed', String(enabled));
  button.innerText = enabled ? 'Transmitting' : 'Hold to Talk';
}

const talkButton = document.getElementById('talkBtn');
talkButton.addEventListener('pointerdown', (event) => {
  event.preventDefault();
  if (!talkButton.disabled) {
    talkButton.setPointerCapture(event.pointerId);
    setPushToTalk(true);
  }
});
talkButton.addEventListener('pointerup', () => setPushToTalk(false));
talkButton.addEventListener('pointercancel', () => setPushToTalk(false));
talkButton.addEventListener('lostpointercapture', () => setPushToTalk(false));
window.addEventListener('blur', () => setPushToTalk(false));

function stopWebRTC() {
  audioSession += 1;
  setPushToTalk(false);
  document.getElementById('talkBtn').disabled = true;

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
