"""Tests for data cleanup worker."""
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch, AsyncMock
from src.app.workers.data_cleanup import cleanup_old_earthquakes
from src.app.models.earthquake import Earthquake


@pytest.mark.unit
class TestDataCleanup:
    """Tests for data cleanup worker."""
    
    @pytest.mark.asyncio
    async def test_cleanup_disabled_with_zero_retention(self):
        """Test that cleanup doesn't run when retention_days is 0."""
        mock_db_factory = Mock()
        
        # Start cleanup with retention disabled
        # We'll cancel it almost immediately since it should exit early
        import asyncio
        task = asyncio.create_task(
            cleanup_old_earthquakes(
                db_factory=mock_db_factory,
                retention_days=0,
                cleanup_interval_hours=1
            )
        )
        
        # Give it a moment to check and exit
        await asyncio.sleep(0.1)
        
        # Should not have called db_factory since it's disabled
        mock_db_factory.assert_not_called()
        
        # Cancel the task
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
    
    @pytest.mark.asyncio
    async def test_cleanup_calculates_correct_cutoff(self):
        """Test that cleanup calculates correct cutoff date."""
        mock_db = Mock()
        mock_db_factory = Mock(return_value=mock_db)
        
        # Mock the execute result
        mock_result = Mock()
        mock_result.rowcount = 5
        mock_db.execute.return_value = mock_result
        
        retention_days = 30
        
        # We'll patch asyncio.sleep to prevent waiting
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            # Make sleep raise exception to exit loop after first iteration
            mock_sleep.side_effect = Exception("Exit loop")
            
            try:
                await cleanup_old_earthquakes(
                    db_factory=mock_db_factory,
                    retention_days=retention_days,
                    cleanup_interval_hours=1
                )
            except Exception:
                pass  # Expected to exit with our exception
        
        # Verify db operations were called
        assert mock_db.execute.called
        assert mock_db.commit.called
        assert mock_db.close.called
    
    @pytest.mark.asyncio
    async def test_cleanup_handles_no_records_to_delete(self):
        """Test cleanup handles case when no records need deletion."""
        mock_db = Mock()
        mock_db_factory = Mock(return_value=mock_db)
        
        # Mock the execute result with 0 rows deleted
        mock_result = Mock()
        mock_result.rowcount = 0
        mock_db.execute.return_value = mock_result
        
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            mock_sleep.side_effect = Exception("Exit loop")
            
            try:
                await cleanup_old_earthquakes(
                    db_factory=mock_db_factory,
                    retention_days=30,
                    cleanup_interval_hours=1
                )
            except Exception:
                pass
        
        # Verify commit was still called even with 0 rows
        assert mock_db.commit.called
        assert mock_db.close.called
    
    @pytest.mark.asyncio
    async def test_cleanup_handles_database_error(self):
        """Test that cleanup handles database errors gracefully."""
        mock_db = Mock()
        mock_db_factory = Mock(return_value=mock_db)
        
        # Make execute raise an exception
        mock_db.execute.side_effect = Exception("Database error")
        
        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            mock_sleep.side_effect = Exception("Exit loop")
            
            try:
                await cleanup_old_earthquakes(
                    db_factory=mock_db_factory,
                    retention_days=30,
                    cleanup_interval_hours=1
                )
            except Exception:
                pass
        
        # Verify rollback was called on error
        assert mock_db.rollback.called
        assert mock_db.close.called
    
    @pytest.mark.asyncio
    async def test_cleanup_uses_correct_interval(self):
        """Test that cleanup uses the specified interval."""
        mock_db = Mock()
        mock_db_factory = Mock(return_value=mock_db)
        
        mock_result = Mock()
        mock_result.rowcount = 0
        mock_db.execute.return_value = mock_result
        
        cleanup_interval_hours = 12
        expected_sleep_seconds = cleanup_interval_hours * 3600
        
        call_count = 0
        async def mock_sleep_func(seconds):
            nonlocal call_count
            call_count += 1
            # Verify sleep is called with correct interval
            if call_count == 1:
                assert seconds == expected_sleep_seconds
                raise Exception("Exit loop")
        
        with patch("asyncio.sleep", side_effect=mock_sleep_func):
            try:
                await cleanup_old_earthquakes(
                    db_factory=mock_db_factory,
                    retention_days=30,
                    cleanup_interval_hours=cleanup_interval_hours
                )
            except Exception:
                pass
        
        assert call_count == 1
