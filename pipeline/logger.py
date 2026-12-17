"""Logger: reads the WebSocket of the mod and stores every message."""
import argparse
import asyncio
import websockets
import json
from database import openDB, stopDB, writeAll


def processData(data):
    loaded = json.loads(data)
    writeAll(loaded)


async def connect_and_receive(uri):

    try:
        async with websockets.connect(uri, ping_timeout=None) as websocket:
            print("✅ Connected to WebSocket server")
            print("Waiting for data... (press Ctrl+C to stop)")
            while True:
                # Wait for data from the server
                data = await websocket.recv()
                processData(data)
    except websockets.exceptions.ConnectionClosed:
        print("🔌 Connection closed by server")
    except KeyboardInterrupt:
        print("\n⏹️ Stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
    stopDB()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record the power grid of a running game.")
    parser.add_argument("--db", default="recording.sqlite", help="SQLite file to write to")
    parser.add_argument("--uri", default="ws://localhost:12345/ws/both", help="WebSocket of the mod")
    args = parser.parse_args()
    openDB(args.db)
    try:
        asyncio.run(connect_and_receive(args.uri))
    except KeyboardInterrupt:
        print("\nStopped by user")
        stopDB()
