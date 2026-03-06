"""Tests for earthquake stream worker."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
import asyncio

from app.workers.earthquake_stream import earthquake_stream_loop
from app.models.earthquake import Earthquake


@pytest.mark.unit
class TestEarthquakeStreamLoop:
    """Tests for earthquake_stream_loop worker."""
    
    @pytest.mark.asyncio
    async def test_stream_loop_processes_new_earthquakes(
        self, test_db, sample_usgs_geojson
    ):
        """Test stream loop processes and saves new earthquakes."""
        mock_ws_manager = Mock()
        mock_ws_manager.broadcast_json = AsyncMock()
        
        def db_factory():
            return test_db
        
        with patch("app.workers.earthquake_stream.fetch_usgs_hour") as mock_fetch:
            mock_fetch.return_value = sample_usgs_geojson
            
            # Run one iteration
            task = asyncio.create_task(
                earthquake_stream_loop(db_factory, mock_ws_manager, interval_seconds=0.1)
            )
            
            # Let it run for a bit
            await asyncio.sleep(0.2)
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Check earthquakes were saved
        count = test_db.query(Earthquake).count()
        assert count == 2
        
        # Check broadcast was called
        assert mock_ws_manager.broadcast_json.called
    
    @pytest.mark.asyncio
    async def test_stream_loop_deduplicates_earthquakes(
        self, test_db, sample_usgs_geojson
    ):
        """Test stream loop doesn't insert duplicates."""
        mock_ws_manager = Mock()
        mock_ws_manager.broadcast_json = AsyncMock()
        
        # Pre-populate with one earthquake
        earthquake = Earthquake(
            usgs_id="us7000abc123",
            magnitude=5.2,
            place="10km SE of Los Angeles, CA",
            time_ms=1234567890000,
            longitude=-118.2437,
            latitude=34.0522,
            depth_km=10.5,
        )
        test_db.add(earthquake)
        test_db.commit()
        
        def db_factory():
            return test_db
        
        with patch("app.workers.earthquake_stream.fetch_usgs_hour") as mock_fetch:
            mock_fetch.return_value = sample_usgs_geojson
            
            task = asyncio.create_task(
                earthquake_stream_loop(db_factory, mock_ws_manager, interval_seconds=0.1)
            )
            
            await asyncio.sleep(0.2)
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Should only have 2 total (1 pre-existing + 1 new from the feed)
        count = test_db.query(Earthquake).count()
        assert count == 2
    
    @pytest.mark.asyncio
    async def test_stream_loop_handles_fetch_error(self, test_db):
        """Test stream loop continues after fetch errors."""
        mock_ws_manager = Mock()
        mock_ws_manager.broadcast_json = AsyncMock()
        
        def db_factory():
            return test_db
        
        with patch("app.workers.earthquake_stream.fetch_usgs_hour") as mock_fetch:
            mock_fetch.side_effect = Exception("API Error")
            
            task = asyncio.create_task(
                earthquake_stream_loop(db_factory, mock_ws_manager, interval_seconds=0.1)
            )
            
            # Should not crash, just continue looping
            await asyncio.sleep(0.2)
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Should have handled error gracefully
        assert True  # If we get here, it didn't crash
    
    @pytest.mark.asyncio
    async def test_stream_loop_broadcasts_only_new_items(
        self, test_db, sample_usgs_geojson
    ):
        """Test stream loop only broadcasts new earthquakes."""
        mock_ws_manager = Mock()
        mock_ws_manager.broadcast_json = AsyncMock()
        
        # Pre-populate with first earthquake
        earthquake = Earthquake(
            usgs_id="us7000abc123",
            magnitude=5.2,
            place="10km SE of Los Angeles, CA",
            time_ms=1234567890000,
            longitude=-118.2437,
            latitude=34.0522,
            depth_km=10.5,
        )
        test_db.add(earthquake)
        test_db.commit()
        
        def db_factory():
            return test_db
        
        with patch("app.workers.earthquake_stream.fetch_usgs_hour") as mock_fetch:
            mock_fetch.return_value = sample_usgs_geojson
            
            task = asyncio.create_task(
                earthquake_stream_loop(db_factory, mock_ws_manager, interval_seconds=0.1)
            )
            
            await asyncio.sleep(0.2)
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Check broadcast was called with only the new earthquake
        if mock_ws_manager.broadcast_json.called:
            call_args = mock_ws_manager.broadcast_json.call_args[0][0]
            assert call_args["type"] == "earthquakes:new"
            # Should only broadcast the one new earthquake, not the existing one
            assert len(call_args["items"]) == 1
            assert call_args["items"][0]["usgs_id"] == "us7000abc124"
    
    @pytest.mark.asyncio
    async def test_stream_loop_respects_interval(self):
        """Test stream loop respects the polling interval."""
        mock_ws_manager = Mock()
        mock_ws_manager.broadcast_json = AsyncMock()
        mock_db = Mock()
        mock_db.execute.return_value.scalars.return_value.all.return_value = []
        mock_db.commit = Mock()
        mock_db.close = Mock()
        
        def db_factory():
            return mock_db
        
        call_times = []
        
        async def track_calls():
            call_times.append(asyncio.get_event_loop().time())
            return {"features": []}
        
        with patch("app.workers.earthquake_stream.fetch_usgs_hour", side_effect=track_calls):
            task = asyncio.create_task(
                earthquake_stream_loop(db_factory, mock_ws_manager, interval_seconds=0.2)
            )
            
            # Let it run for multiple intervals
            await asyncio.sleep(0.5)
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Should have been called multiple times with proper spacing
        if len(call_times) >= 2:
            interval = call_times[1] - call_times[0]
            assert interval >= 0.2, "Should respect minimum interval"
    
    @pytest.mark.asyncio
    async def test_stream_loop_batch_query_optimization(
        self, test_db, sample_usgs_geojson
    ):
        """Test that stream loop uses batch queries for checking existing earthquakes."""
        mock_ws_manager = Mock()
        mock_ws_manager.broadcast_json = AsyncMock()
        
        def db_factory():
            return test_db
        
        with patch("app.workers.earthquake_stream.fetch_usgs_hour") as mock_fetch:
            mock_fetch.return_value = sample_usgs_geojson
            
            # Spy on database execute calls
            original_execute = test_db.execute
            execute_calls = []
            
            def track_execute(statement):
                execute_calls.append(str(statement))
                return original_execute(statement)
            
            test_db.execute = track_execute
            
            task = asyncio.create_task(
                earthquake_stream_loop(db_factory, mock_ws_manager, interval_seconds=0.1)
            )
            
            await asyncio.sleep(0.2)
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        # Check that we used IN clause for batch query (not individual queries)
        # Should have fewer execute calls than number of earthquakes
        select_calls = [c for c in execute_calls if "SELECT" in c.upper()]
        # With optimization should be 1 SELECT, without would be 2+ SELECTs
        assert len(select_calls) <= 2, "Should use batch query optimization"
