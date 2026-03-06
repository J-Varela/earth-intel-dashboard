"""Tests for WebSocket manager."""
import pytest
from unittest.mock import Mock, AsyncMock, patch

from app.core.websocket_manager import WebSocketManager


@pytest.mark.unit
class TestWebSocketManager:
    """Tests for WebSocketManager class."""
    
    @pytest.fixture
    def manager(self):
        """Create a WebSocketManager instance."""
        return WebSocketManager()
    
    @pytest.mark.asyncio
    async def test_connect(self, manager, mock_websocket):
        """Test connecting a WebSocket."""
        mock_websocket.accept = AsyncMock()
        
        await manager.connect(mock_websocket)
        
        mock_websocket.accept.assert_called_once()
        assert mock_websocket in manager.active
        assert len(manager.active) == 1
    
    @pytest.mark.asyncio
    async def test_connect_multiple(self, manager):
        """Test connecting multiple WebSockets."""
        ws1 = Mock()
        ws1.accept = AsyncMock()
        ws1.client = ("127.0.0.1", 12345)
        
        ws2 = Mock()
        ws2.accept = AsyncMock()
        ws2.client = ("127.0.0.1", 12346)
        
        await manager.connect(ws1)
        await manager.connect(ws2)
        
        assert len(manager.active) == 2
        assert ws1 in manager.active
        assert ws2 in manager.active
    
    def test_disconnect(self, manager, mock_websocket):
        """Test disconnecting a WebSocket."""
        manager.active.add(mock_websocket)
        
        manager.disconnect(mock_websocket)
        
        assert mock_websocket not in manager.active
        assert len(manager.active) == 0
    
    def test_disconnect_not_connected(self, manager, mock_websocket):
        """Test disconnecting a WebSocket that isn't connected."""
        # Should not raise an error
        manager.disconnect(mock_websocket)
        assert len(manager.active) == 0
    
    @pytest.mark.asyncio
    async def test_broadcast_json_single_client(self, manager, mock_websocket):
        """Test broadcasting to a single client."""
        mock_websocket.send_json = AsyncMock()
        manager.active.add(mock_websocket)
        
        data = {"type": "test", "message": "hello"}
        await manager.broadcast_json(data)
        
        mock_websocket.send_json.assert_called_once_with(data)
    
    @pytest.mark.asyncio
    async def test_broadcast_json_multiple_clients(self, manager):
        """Test broadcasting to multiple clients."""
        ws1 = Mock()
        ws1.send_json = AsyncMock()
        ws1.client = ("127.0.0.1", 12345)
        
        ws2 = Mock()
        ws2.send_json = AsyncMock()
        ws2.client = ("127.0.0.1", 12346)
        
        manager.active.add(ws1)
        manager.active.add(ws2)
        
        data = {"type": "test", "message": "hello"}
        await manager.broadcast_json(data)
        
        ws1.send_json.assert_called_once_with(data)
        ws2.send_json.assert_called_once_with(data)
    
    @pytest.mark.asyncio
    async def test_broadcast_json_no_clients(self, manager):
        """Test broadcasting with no connected clients."""
        data = {"type": "test", "message": "hello"}
        # Should not raise an error
        await manager.broadcast_json(data)
    
    @pytest.mark.asyncio
    async def test_broadcast_json_client_error(self, manager):
        """Test broadcasting handles client errors gracefully."""
        ws_good = Mock()
        ws_good.send_json = AsyncMock()
        ws_good.client = ("127.0.0.1", 12345)
        
        ws_bad = Mock()
        ws_bad.send_json = AsyncMock(side_effect=Exception("Connection error"))
        ws_bad.client = ("127.0.0.1", 12346)
        
        manager.active.add(ws_good)
        manager.active.add(ws_bad)
        
        data = {"type": "test", "message": "hello"}
        await manager.broadcast_json(data)
        
        # Good client should receive message
        ws_good.send_json.assert_called_once_with(data)
        
        # Bad client should be disconnected
        assert ws_bad not in manager.active
        assert ws_good in manager.active
        assert len(manager.active) == 1
    
    @pytest.mark.asyncio
    async def test_broadcast_json_all_clients_fail(self, manager):
        """Test broadcasting when all clients fail."""
        ws1 = Mock()
        ws1.send_json = AsyncMock(side_effect=Exception("Error 1"))
        ws1.client = ("127.0.0.1", 12345)
        
        ws2 = Mock()
        ws2.send_json = AsyncMock(side_effect=Exception("Error 2"))
        ws2.client = ("127.0.0.1", 12346)
        
        manager.active.add(ws1)
        manager.active.add(ws2)
        
        data = {"type": "test", "message": "hello"}
        await manager.broadcast_json(data)
        
        # All clients should be disconnected
        assert len(manager.active) == 0
    
    @pytest.mark.asyncio
    async def test_send_safe_success(self, manager, mock_websocket):
        """Test _send_safe with successful send."""
        mock_websocket.send_json = AsyncMock()
        manager.active.add(mock_websocket)
        
        data = {"type": "test"}
        await manager._send_safe(mock_websocket, data)
        
        mock_websocket.send_json.assert_called_once_with(data)
        assert mock_websocket in manager.active
    
    @pytest.mark.asyncio
    async def test_send_safe_failure(self, manager, mock_websocket):
        """Test _send_safe handles errors and disconnects client."""
        mock_websocket.send_json = AsyncMock(side_effect=Exception("Send failed"))
        manager.active.add(mock_websocket)
        
        data = {"type": "test"}
        await manager._send_safe(mock_websocket, data)
        
        # Client should be disconnected after error
        assert mock_websocket not in manager.active
    
    @pytest.mark.asyncio
    async def test_parallel_broadcasting(self, manager):
        """Test that broadcasting happens in parallel."""
        import asyncio
        
        call_times = []
        
        async def slow_send(data):
            """Simulate slow network send."""
            call_times.append(asyncio.get_event_loop().time())
            await asyncio.sleep(0.1)
        
        ws1 = Mock()
        ws1.send_json = slow_send
        ws1.client = ("127.0.0.1", 12345)
        
        ws2 = Mock()
        ws2.send_json = slow_send
        ws2.client = ("127.0.0.1", 12346)
        
        manager.active.add(ws1)
        manager.active.add(ws2)
        
        data = {"type": "test"}
        start = asyncio.get_event_loop().time()
        await manager.broadcast_json(data)
        duration = asyncio.get_event_loop().time() - start
        
        # If parallel, should take ~0.1s, not ~0.2s
        assert duration < 0.15, "Broadcasting should be parallel"
        
        # Both sends should start at approximately the same time
        if len(call_times) == 2:
            assert abs(call_times[0] - call_times[1]) < 0.05
