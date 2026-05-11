#!/usr/bin/env python3
"""
Unified launcher for DBD League Bot and Web UI.
Allows running the bot, web UI, or both simultaneously.
"""

import argparse
import subprocess
import sys
import os
from typing import List, Optional
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# Initialize killer data file on startup
def initialize_killer_data():
    """Initialize killer data file if it doesn't exist."""
    sys.path.insert(0, os.path.join(PROJECT_ROOT, 'src'))
    try:
        from data.persistence import save_killer_data_to_file, KILLER_DATA_FILE
        if not os.path.exists(KILLER_DATA_FILE):
            print("Initializing killer data file...")
            save_killer_data_to_file()
            print(f"✓ Killer data initialized at {KILLER_DATA_FILE}")
    except Exception as e:
        print(f"Warning: Could not initialize killer data: {e}")

def run_webui():
    """Run the web UI."""
    print("\n" + "="*60)
    print("Starting DBD League Bot Web UI...")
    print("Open your browser to http://localhost:5000")
    print("="*60 + "\n")
    
    webui_dir = os.path.join(PROJECT_ROOT, 'webui')
    subprocess.run([
        sys.executable, 'app.py'
    ], cwd=webui_dir)

def run_bot(token_mode: str = '2'):
    """Run the Discord bot."""
    print("\n" + "="*60)
    print(f"Starting DBD League Bot (mode: {token_mode})...")
    print("Bot is now running. Press Ctrl+C to stop.")
    print("="*60 + "\n")
    
    subprocess.run([
        sys.executable, 'src/main.py', token_mode
    ], cwd=PROJECT_ROOT)

def run_both(token_mode: str = '2'):
    """Run both the web UI and bot simultaneously."""
    print("\n" + "="*60)
    print("Starting DBD League Bot Web UI and Bot...")
    print("Web UI: http://localhost:5000")
    print(f"Bot mode: {token_mode} (1=test, 2=live)")
    print("Press Ctrl+C to stop all services.")
    print("="*60 + "\n")
    
    processes = []
    
    try:
        # Start web UI in a subprocess
        webui_dir = os.path.join(PROJECT_ROOT, 'webui')
        webui_process = subprocess.Popen([
            sys.executable, 'app.py'
        ], cwd=webui_dir)
        processes.append(('Web UI', webui_process))
        print("✓ Web UI started on http://localhost:5000")
        
        # Give web UI a moment to start
        time.sleep(2)
        
        # Start bot in a subprocess
        bot_process = subprocess.Popen([
            sys.executable, 'src/main.py', token_mode
        ], cwd=PROJECT_ROOT)
        processes.append(('Bot', bot_process))
        print("✓ Bot started\n")
        
        # Keep both running
        while True:
            time.sleep(1)
            for name, proc in processes:
                if proc.poll() is not None:
                    print(f"\n⚠ {name} process stopped unexpectedly!")
                    raise KeyboardInterrupt
    
    except KeyboardInterrupt:
        print("\n\nShutting down services...")
        for name, proc in processes:
            try:
                proc.terminate()
                proc.wait(timeout=5)
                print(f"✓ {name} stopped")
            except subprocess.TimeoutExpired:
                proc.kill()
                print(f"✓ {name} force stopped")
    except Exception as e:
        print(f"\nError: {e}")
        for name, proc in processes:
            try:
                proc.kill()
            except:
                pass
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(
        description='DBD League Bot Launcher - Run the bot, web UI, or both',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python launcher.py --webui              # Run only web UI
  python launcher.py --bot                # Run only bot (live mode)
  python launcher.py --bot --test         # Run only bot (test mode)
  python launcher.py --both               # Run both web UI and bot
  python launcher.py --both --test        # Run both (bot in test mode)
        """
    )
    
    parser.add_argument('--webui', action='store_true', help='Launch web UI')
    parser.add_argument('--bot', action='store_true', help='Launch Discord bot')
    parser.add_argument('--both', action='store_true', help='Launch both web UI and bot')
    parser.add_argument('--test', action='store_true', help='Use test bot token (default: live)')
    
    args = parser.parse_args()
    
    # Default to both if nothing specified
    if not args.webui and not args.bot and not args.both:
        args.both = True
    
    token_mode = '1' if args.test else '2'
    
    # Initialize killer data file
    initialize_killer_data()
    
    try:
        if args.both:
            run_both(token_mode)
        elif args.webui and args.bot:
            # Both flags set
            run_both(token_mode)
        elif args.webui:
            run_webui()
        elif args.bot:
            run_bot(token_mode)
    except KeyboardInterrupt:
        print("\n\nLauncher stopped.")
        sys.exit(0)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
