"""Entry point: python main.py [seed]"""
import sys

from racer.app import Application

if __name__ == "__main__":
    Application(seed=sys.argv[1] if len(sys.argv) > 1 else None).run()
