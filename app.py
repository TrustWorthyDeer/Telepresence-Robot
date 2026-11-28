import os
import signal
import ssl
import subprocess
import asyncio
from aiohttp import WSCloseCode, web

import robot.state as state
from audio.audio import AudioBridge
from robot.watchdog import watchdog_loop
from robot.motors import DirectPiMotorDriver
from web.webrtc import websocket_handler as audio_ws_handler
from web.websocket import control_websocket_handler

from config import D0, D1, D2, D3, MOTOR_CONTROL_ENABLED, PWM_MAX, PWM_MIN


async def index(request):
    # Serves the frontend HTML interface.
    return web.FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


async def start_mediamtx(app):
    # Starts MediaMTX as a subprocess when the web server starts.
    print("Starting MediaMTX subprocess...")
    
    # Get the directory where app.py is located
    base_dir = os.path.dirname(os.path.abspath(__file__))
    mediamtx_path = os.path.join(base_dir, "mediamtx")
    environment = os.environ.copy()
    if app["tls_cert"] is not None:
        environment.update(
            {
                "MTX_WEBRTCENCRYPTION": "yes",
                "MTX_WEBRTCSERVERCERT": app["tls_cert"],
                "MTX_WEBRTCSERVERKEY": app["tls_key"],
            }
        )
    
    try:
        # Popen runs the process in the background without blocking Python.
        # cwd ensures MediaMTX finds its mediamtx.yml config file.
        app["mediamtx_process"] = subprocess.Popen(
            [mediamtx_path],
            cwd=base_dir,
            env=environment,
            start_new_session=True,
        )
        print("MediaMTX started successfully.")
    except FileNotFoundError:
        print(f"Error: Could not find MediaMTX binary at {mediamtx_path}")


async def motor_control_loop(app):
    # Background task: Reads the central state every 50ms (20Hz) 
    # and applies it to the motor driver.
    motor_driver = app["motor_driver"]
    try:
        while True:
            try:
                # 1. Read the latest state updated by WebSockets or Watchdog
                throttle = state.robot_state.get("throttle", 0.0)
                steering = state.robot_state.get("steering", 0.0)
                
                # The rear-facing camera reverses forward and reverse.
                motor_driver.set_motors(throttle=-throttle, steering=steering)
            except Exception as e:
                print(f"[Motor Error] Failed to update motor PWM: {e}")
            
            # 3. Yield control back to the event loop (20Hz refresh rate)
            await asyncio.sleep(0.05) 
    except asyncio.CancelledError:
        pass # Graceful exit on server shutdown


async def start_background_tasks(app):
    # Starts Watchdog task in background.
    app["watchdog_task"] = asyncio.create_task(watchdog_loop(app))
    if "motor_driver" in app:
        app["motor_task"] = asyncio.create_task(motor_control_loop(app))


async def cleanup_background_tasks(app):
    # Stop background loops before releasing the hardware they use.
    tasks = [
        app[task_name]
        for task_name in ("watchdog_task", "motor_task")
        if task_name in app
    ]
    for task in tasks:
        if not task.done():
            task.cancel()

    results = await asyncio.gather(*tasks, return_exceptions=True)
    for result in results:
        if isinstance(result, BaseException) and not isinstance(
            result, asyncio.CancelledError
        ):
            raise result


async def on_shutdown(app):
    # Frees hardware resources when the server stops.
    if state.active_client is not None and not state.active_client.closed:
        await state.active_client.close(
            code=WSCloseCode.GOING_AWAY,
            message=b"Server shutting down",
        )
    for ws in tuple(app["audio_websockets"]):
        if not ws.closed:
            await ws.close(
                code=WSCloseCode.GOING_AWAY,
                message=b"Server shutting down",
            )
    await cleanup_background_tasks(app)

    motor_driver = app.get("motor_driver")
    if motor_driver is not None:
        print("Stopping Motors...")
        motor_driver.close()

    # Terminate MediaMTX
    mtx_process = app.get("mediamtx_process")
    if mtx_process is not None:
        print("Stopping MediaMTX...")
        try:
            os.killpg(mtx_process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            mtx_process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(mtx_process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            mtx_process.wait()
        
    print("Shutdown complete.")


async def cleanup_audio_bridge(app):
    app["audio_bridge"].shutdown()


def main():
    app = web.Application()

    if MOTOR_CONTROL_ENABLED:
        app["motor_driver"] = DirectPiMotorDriver(
            in1=D0,
            in2=D1,
            in3=D2,
            in4=D3,
            min_pwm=PWM_MIN,
            max_pwm=PWM_MAX,
        )
    app["audio_bridge"] = AudioBridge()
    app["audio_websockets"] = set()

    tls_cert = os.environ.get("TELEPRESENCE_TLS_CERT")
    tls_key = os.environ.get("TELEPRESENCE_TLS_KEY")
    if bool(tls_cert) != bool(tls_key):
        raise RuntimeError(
            "Set both TELEPRESENCE_TLS_CERT and TELEPRESENCE_TLS_KEY, or neither."
        )
    ssl_context = None
    app["tls_cert"] = os.path.abspath(tls_cert) if tls_cert else None
    app["tls_key"] = os.path.abspath(tls_key) if tls_key else None
    if app["tls_cert"] is not None:
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ssl_context.load_cert_chain(app["tls_cert"], app["tls_key"])
    
    # Register the startup and teardown functions
    app.on_startup.append(start_mediamtx)
    app.on_startup.append(start_background_tasks)
    app.on_shutdown.append(on_shutdown)
    app.on_cleanup.append(cleanup_audio_bridge)

    # Setup web routes
    app.router.add_get("/", index)
    app.router.add_get("/ws", audio_ws_handler)
    app.router.add_get("/ws/control", control_websocket_handler)

    # Mounts the static directory containing css/ and js/
    base_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir = os.path.join(base_dir, "static")
    app.router.add_static("/static/", path=static_dir, name="static")

    scheme = "https" if ssl_context is not None else "http"
    print(f"Modular Telepresence Server running on {scheme}://0.0.0.0:8080")
    web.run_app(app, host="0.0.0.0", port=8080, ssl_context=ssl_context)


if __name__ == "__main__":
    main()