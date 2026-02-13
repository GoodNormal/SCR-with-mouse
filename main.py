import time
import threading
import logging
import os
import keyboard
import uiautomation as auto
from pynput import mouse
import queue

# Setup logging
log_file = 'selection_log.txt'
logging.basicConfig(
    filename=log_file, 
    level=logging.INFO, 
    format='%(message)s', 
    encoding='utf-8'
)

print("="*50)
print(f"Tool started (Smart Scrolling Mode).")
print(f"Log file: {os.path.abspath(log_file)}")
print("Instructions:")
print("1. Drag mouse to select text (Supports Page Turning!).")
print("2. Text is recorded AS YOU DRAG.")
print("3. Press 'F9' to toggle Pause/Resume.")
print("4. Press 'F10' to Exit.")
print("="*50)

# Global variables
current_session_text = ""
is_paused = False
is_mouse_down = False
lock = threading.Lock()

def get_selected_text():
    try:
        control = auto.GetFocusedControl()
        if not control:
            return None

        text_pattern = control.GetPattern(auto.PatternId.TextPattern)
        if text_pattern:
            selections = text_pattern.GetSelection()
            if selections:
                return selections[0].GetText()
        return None
    except Exception:
        return None

def find_overlap_and_diff(old_text, new_text):
    """
    Finds the suffix of old_text that matches the prefix of new_text.
    Returns the new part of new_text.
    """
    if not old_text:
        return new_text
    
    # Optimization: Check if it's a direct extension
    if new_text.startswith(old_text):
        return new_text[len(old_text):]
    
    # Check for sliding window overlap (handle scrolling loss)
    # We look for the longest suffix of old_text that starts new_text
    # We limit the search to reasonable window size to avoid performance hit on huge texts
    search_window = min(len(old_text), 1000) 
    
    for i in range(search_window):
        # Suffix from i to end
        suffix = old_text[-(search_window-i):]
        if new_text.startswith(suffix):
            return new_text[len(suffix):]
            
    return new_text

def worker():
    global current_session_text
    # Initialize COM for this thread
    with auto.UIAutomationInitializerInThread():
        while True:
            if is_paused:
                time.sleep(0.1)
                continue
                
            if is_mouse_down:
                try:
                    full_text = get_selected_text()
                    
                    if full_text:
                        with lock:
                            # If new text is just a subset of old (user unselecting), ignore
                            if full_text in current_session_text:
                                pass
                            else:
                                new_part = find_overlap_and_diff(current_session_text, full_text)
                                
                                if new_part:
                                    print(f"{new_part}", end="", flush=True)
                                    logging.info(new_part)
                                    current_session_text = full_text
                                     
                except Exception as e:
                    pass
            
            # Poll rate
            time.sleep(0.05)

# Start worker thread
t = threading.Thread(target=worker, daemon=True)
t.start()

# Mouse Listener Callback
def on_click(x, y, button, pressed):
    global is_mouse_down, current_session_text
    
    if button == mouse.Button.left:
        if pressed:
            # Mouse Down: Start of a new selection gesture
            is_mouse_down = True
            with lock:
                current_session_text = "" # Reset buffer
                print("\nRecording: ", end="", flush=True) # New line for new selection
        else:
            # Mouse Up: End of gesture
            is_mouse_down = False
            # Optionally log a newline or separator in file?
            # logging.info("\n") 
            pass

def stop_program():
    print("\nExiting...")
    os._exit(0)

def toggle_pause():
    global is_paused
    is_paused = not is_paused
    status = "PAUSED" if is_paused else "RESUMED"
    print(f"\n[{status}] Recording is now {status.lower()}.")

# Hotkeys
keyboard.add_hotkey('f10', stop_program)
keyboard.add_hotkey('f9', toggle_pause)

# Start Mouse Listener
mouse_listener = mouse.Listener(on_click=on_click)
mouse_listener.start()

# Keep main thread alive
try:
    keyboard.wait()
except KeyboardInterrupt:
    stop_program()
