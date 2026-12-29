"""Launch Delivery Flow with Python 3.10+."""
import argparse
from pathlib import Path
import sys


def main():
    if sys.version_info<(3,10):
        sys.exit("Python 3.10 or newer is required.")
    from flow.server import Server
    args=argparse.ArgumentParser(description="Delivery Flow · local video operations")
    args.add_argument("--port",type=int,default=8751)
    args.add_argument("--data",type=Path,default=Path(__file__).resolve().parent/".flow")
    args.add_argument("--empty",action="store_true",help="Start without generated cases in a new directory")
    opts=args.parse_args()
    if not 0<=opts.port<=65535:
        args.error("Invalid port.")
    try:
        server=Server(opts.port,opts.data,opts.empty)
    except OSError as exc:
        sys.exit(f"Cannot start: {exc}. Try --port 8752 or --data <directory>.")
    with server:
        print(f"Delivery Flow · http://127.0.0.1:{server.server_port}  ·  Ctrl+C to stop",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
