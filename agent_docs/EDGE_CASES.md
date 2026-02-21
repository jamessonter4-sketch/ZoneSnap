# ZoneSnap — Edge Cases & Gotchas

## Overlapping Zones
- **Prevention:** The zone editor must not allow overlapping zones. Validate on save.
- **Fallback:** If zones overlap in manually edited JSON, the last zone in the array wins (highest z-index) when a window is dropped in the overlap area.
- **Editor indicator:** Show a warning highlight on overlapping zones in the editor.

## Monitor Disconnected / Resolution Change
- **MVP scope:** Single monitor only. Multi-monitor is out of scope.
- **Resolution change:** If the screen resolution changes while ZoneSnap is running (e.g. RDP session, display settings change), hide the overlay and show a notification that layouts may need re-editing.
- **Detection:** Use Win32 WM_DISPLAYCHANGE message or PySide6's QScreen.geometryChanged signal.
- **Don't crash** if the current layout has zones outside the new screen bounds.

## Windows That Refuse to Resize
- Some applications (Spotify, certain UWP apps, some dialog windows) have minimum size constraints enforced by the OS.
- **Handling:** Call SetWindowPos with the zone bounds. If the window doesn't reach the expected size, accept whatever size it settled at. Log a debug message. Don't retry in a loop. Don't crash.
- **Detection:** After SetWindowPos, call GetWindowRect and compare. If the actual size differs from requested by >10px, the window has constraints.

## Fullscreen / Game Windows
- Don't attempt to snap fullscreen exclusive windows.
- **Detection:** Check window style flags (WS_POPUP without WS_CAPTION) and compare window rect to monitor rect.
- **Handling:** Skip silently during overlay interaction.

## Admin-Elevated Windows
- A non-elevated process cannot move or resize an elevated (Run as Administrator) window.
- **Detection:** Compare process integrity levels using OpenProcessToken / GetTokenInformation.
- **Handling:** Show a brief warning: "Cannot snap [window name] — it's running as administrator."
- **Don't** request UAC elevation for ZoneSnap itself just to move other windows.

## Overlay Click-Through
- The overlay must not block normal mouse interaction when not in active snap mode.
- **Implementation:** Use WS_EX_TRANSPARENT and WS_EX_LAYERED window styles on the overlay. Only intercept mouse events when snap mode is active (Shift held during drag).
- **Risk:** If click-through breaks, the user's entire desktop becomes unresponsive behind the overlay. Test this thoroughly.

## Multiple Instances
- Prevent multiple instances of ZoneSnap from running simultaneously.
- **Implementation:** Use a named Win32 mutex (e.g. "ZoneSnap_SingleInstance"). If the mutex already exists on startup, show a message and exit.
- **Don't** silently ignore the second instance — tell the user.

## Taskbar
- The Windows taskbar is typically ~48px at the bottom, but this can vary (auto-hide, moved to top/sides, different sizes).
- **Detection:** Use SystemParametersInfo with SPI_GETWORKAREA to get the usable screen rect excluding the taskbar.
- **Never hardcode** 48px or any taskbar size.

## Windows with Extended Frames (DWM)
- Some windows have invisible borders added by Desktop Window Manager (DWM).
- **Impact:** GetWindowRect returns bounds including these invisible borders, so the window appears offset by ~7px on each side.
- **Fix:** Use DwmGetWindowAttribute with DWMWA_EXTENDED_FRAME_BOUNDS to get the actual visible bounds, and adjust SetWindowPos coordinates accordingly.
