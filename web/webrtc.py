import json

from aiohttp import WSCloseCode, web
from aiortc import RTCPeerConnection, RTCSessionDescription

from audio.audio import AudioBridge


async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    request.app["audio_websockets"].add(ws)

    peer = None
    mic_track = None
    speaker_sink = None

    try:
        async for message in ws:
            if message.type != web.WSMsgType.TEXT:
                if message.type == web.WSMsgType.ERROR:
                    print(f"[WebRTC Audio] Signaling error: {ws.exception()}")
                continue

            data = json.loads(message.data)
            if data.get("type") != "offer" or peer is not None:
                await ws.send_json(
                    {"type": "error", "message": "Expected one WebRTC offer."}
                )
                continue

            peer = RTCPeerConnection()
            try:
                audio_bridge: AudioBridge = request.app["audio_bridge"]
                mic_track = audio_bridge.create_mic_track()
                speaker_sink = audio_bridge.create_speaker_sink()
                peer.addTrack(mic_track)

                @peer.on("track")
                def on_track(track):
                    if track.kind == "audio":
                        speaker_sink.start(track)

                @peer.on("connectionstatechange")
                async def on_connectionstatechange():
                    if peer.connectionState == "failed":
                        await ws.close(
                            code=WSCloseCode.INTERNAL_ERROR,
                            message=b"WebRTC connection failed",
                        )

                offer = RTCSessionDescription(
                    sdp=data["sdp"],
                    type=data["type"],
                )
                await peer.setRemoteDescription(offer)
                answer = await peer.createAnswer()
                await peer.setLocalDescription(answer)
                await ws.send_json(
                    {
                        "type": "answer",
                        "sdp": peer.localDescription.sdp,
                    }
                )
            except Exception as exc:
                print(f"[WebRTC Audio] Failed to establish audio: {exc}")
                await ws.send_json(
                    {"type": "error", "message": f"Audio setup failed: {exc}"}
                )
                break
    finally:
        request.app["audio_websockets"].discard(ws)
        if speaker_sink is not None:
            await speaker_sink.stop()
        if mic_track is not None:
            mic_track.stop()
        if peer is not None:
            await peer.close()

    return ws
