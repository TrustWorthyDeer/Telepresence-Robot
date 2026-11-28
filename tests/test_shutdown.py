import asyncio
import signal
import unittest
from unittest.mock import patch
from unittest.mock import AsyncMock, Mock

import robot.state as state
from app import cleanup_audio_bridge, on_shutdown


class ShutdownTests(unittest.IsolatedAsyncioTestCase):
    async def test_background_tasks_stop_before_motor_driver_closes(self):
        events = []
        original_client = state.active_client
        self.addCleanup(setattr, state, "active_client", original_client)
        state.active_client = None

        async def background_task():
            try:
                await asyncio.Event().wait()
            finally:
                events.append("task-stopped")

        app = {
            "watchdog_task": asyncio.create_task(background_task()),
            "motor_task": asyncio.create_task(background_task()),
            "motor_driver": Mock(),
            "audio_bridge": Mock(),
            "audio_websockets": set(),
        }
        app["motor_driver"].close.side_effect = lambda: events.append(
            "motor-driver-closed"
        )
        await asyncio.sleep(0)

        await on_shutdown(app)

        self.assertEqual(events.count("task-stopped"), 2)
        self.assertEqual(events[-1], "motor-driver-closed")

    async def test_audio_websockets_close_before_audio_backend_cleanup(self):
        original_client = state.active_client
        self.addCleanup(setattr, state, "active_client", original_client)
        state.active_client = None

        websocket = Mock(closed=False, close=AsyncMock())
        app = {
            "audio_websockets": {websocket},
            "audio_bridge": Mock(),
        }

        await on_shutdown(app)

        websocket.close.assert_awaited_once()
        app["audio_bridge"].shutdown.assert_not_called()

        await cleanup_audio_bridge(app)
        app["audio_bridge"].shutdown.assert_called_once()

    async def test_mediamtx_shutdown_signals_its_process_group(self):
        original_client = state.active_client
        self.addCleanup(setattr, state, "active_client", original_client)
        state.active_client = None
        process = Mock(pid=4321, poll=Mock(return_value=None))
        app = {
            "audio_websockets": set(),
            "mediamtx_process": process,
        }

        with patch("app.os.killpg") as kill_process_group:
            await on_shutdown(app)

        kill_process_group.assert_called_once_with(4321, signal.SIGTERM)
        process.wait.assert_called_once_with(timeout=10)
