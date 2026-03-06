#!/usr/bin/env python3
"""Test WebSocket connection and initial data load"""
import asyncio
import json
import websockets

async def test_websocket():
    uri = "ws://localhost:8000/ws"
    print(f"Connecting to {uri}...")
    
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected! Waiting for initial data...")
            
            # Wait for initial message
            message = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            data = json.loads(message)
            
            print(f"\n✅ Received initial data!")
            print(f"Type: {data.get('type')}")
            print(f"Number of items: {len(data.get('items', []))}")
            
            if data.get('items'):
                print(f"\nFirst earthquake:")
                first = data['items'][0]
                for key, value in first.items():
                    print(f"  {key}: {value}")
            
            return True
    except asyncio.TimeoutError:
        print("❌ Timeout waiting for initial data")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_websocket())
    exit(0 if result else 1)
