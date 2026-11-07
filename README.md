# AirBoard AI

Turn a Windows laptop webcam into a virtual whiteboard. Move your index finger to position the cursor and pinch your thumb and index finger to draw. The desktop window shows a mirrored camera preview beside a white canvas. MediaPipe runs locally, and PNG exports contain only the canvas and its marks.

## 1. Set up Python on Windows

Use **64-bit CPython 3.12 on Windows x64** for the pinned dependencies in this MVP. A built-in webcam or a USB webcam works as the intended input. If you need Python, install the official Python install manager and run `py install 3.12`. Then open a fresh PowerShell window. [Python on Windows](https://docs.python.org/3/using/windows.html)

Extract `AirBoard-AI.zip` and open PowerShell in the extracted `AirBoard-AI` folder, where `requirements.txt` is located. If you opened the folder delivered alongside the ZIP, use it directly. Check your interpreter and install the packages into a project environment.

```powershell
py -3.12 -c "import platform, struct; print(platform.machine(), struct.calcsize('P') * 8)"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

The first command should print `AMD64 64` on an x64 installation. If you have Python 3.12 on PATH and no `py` command, confirm `python --version`, then substitute `python` for `py -3.12`. The explicit environment path in the other commands works without changing PowerShell execution policy.

MediaPipe requires `opencv-contrib-python`, which already includes `cv2` and desktop window support. Use a fresh environment if you previously installed a second OpenCV distribution such as `opencv-python` or a headless wheel. [MediaPipe package metadata](https://pypi.org/pypi/mediapipe/0.10.32/json) · [OpenCV package guidance](https://pypi.org/project/opencv-contrib-python/4.13.0.92/)

## 2. Download the hand model

From the same project folder, download Google's version 1 Hand Landmarker model. The app loads it from disk on each run and can run offline after setup. [Google Hand Landmarker model documentation](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker#models)

```powershell
New-Item -ItemType Directory -Force models | Out-Null
$modelUrl = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
Invoke-WebRequest -UseBasicParsing -Uri $modelUrl -OutFile models\hand_landmarker.task
.\.venv\Scripts\python.exe -m airboard --check-model
```

The check runs one test frame through MediaPipe without opening a camera. Look for `MediaPipe loaded the model and processed a test frame.` MediaPipe may also log informational messages. To use a model stored elsewhere, add `--model "C:\path\to\hand_landmarker.task"`.

## 3. Launch and draw

```powershell
.\.venv\Scripts\python.exe -m airboard
```

Click the AirBoard window so it receives keystrokes. Face the camera in even light and start with one hand visible. Move your open thumb and index finger to line up the cursor. Touch the tips together and move your hand to leave ink. Separate the tips to lift the pen. Repeat to start a separate stroke.

| Input | Action |
| --- | --- |
| Pinch thumb and index finger | Apply the selected pen or eraser |
| Release pinch | Lift the tool and reposition the cursor |
| `Space` | Lock Move mode or return to your previous tool |
| `D` / `E` | Select Pen / Eraser |
| `1`–`5` | Select Black, Blue, Red, Green, or Purple and switch to Pen |
| `C` | Clear the board |
| `S` | Save the canvas as a PNG in `exports/` |
| `Q` / `Esc` / window close | Quit and release the camera |

When switching tools or clearing while pinched, release before making the next mark. Move mode also lets you reposition while pinched. The terminal prints the full path of each saved image. The board lives in memory, so press `S` before quitting if you want to keep it. To choose a different export folder, add `--output-dir "C:\path\to\drawings"`.

### If the camera will not open

1. Check the physical shutter and verify the webcam works in the Windows Camera app. Close that app, video calls, and browser tabs using the camera before starting AirBoard.
2. In Windows 11, open **Settings → Privacy & security → Camera**. Enable **Camera access** and **Let desktop apps access your camera**. [Microsoft camera permissions guide](https://support.microsoft.com/en-au/windows/privacy/manage-app-permissions-for-a-camera-in-windows)
3. Try another camera index, then try a backend explicitly. Windows Auto mode tries DirectShow and then Media Foundation. Each backend must deliver a valid frame before AirBoard opens its window.

   ```powershell
   .\.venv\Scripts\python.exe -m airboard --camera 1
   .\.venv\Scripts\python.exe -m airboard --backend msmf
   .\.venv\Scripts\python.exe -m airboard --backend any
   ```

4. If the preview briefly loses frames, AirBoard lifts the tool and keeps checking the camera. After 20 consecutive failed reads it exits with a message. Reconnect the camera and relaunch. For a USB webcam, try reconnecting it before testing the alternative indices.

If the window shows a live feed but the pointer is missing, move your hand into the preview and improve the lighting. If the model smoke check fails, repeat the model download and verify that you are in the project folder.

## 4. Test the MVP

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m airboard --check-model
```

The automated suite uses synthetic landmarks and simulated camera failures. It checks the pinch thresholds, stroke continuity and breaks, tool changes, clearing, PNG export, camera fallback, and cleanup. The model check exercises the installed MediaPipe model separately.

Use this checklist on your laptop before publishing.

1. Start AirBoard with camera `0`. Move your hand left and right and check that the mirrored preview and board cursor follow naturally.
2. Draw two separate lines, releasing between them. Confirm no line connects them. While pinched, briefly take your hand out of frame and re-enter elsewhere. Check that the app starts a fresh mark when it reacquires the hand.
3. Press `Space`, pinch, and move. The pointer should move without drawing. Press `Space` again, then release and pinch to resume. Select a color with `2`–`5`, use `E` to erase part of a line, and use `D` to draw again.
4. Press `S` twice. Open both PNGs from `exports/` and verify that they show your marks on a white background without the camera preview or pointer. Hold a pinch while pressing `C` and check that the board stays blank until you release and pinch again.
5. Quit using `Q`, then reopen the app to verify the camera was released. Repeat with the window's close button. Try an unused index, for example `--camera 99`, and look for a camera error with next steps. With a USB camera, unplug it during a test session to check the interruption message and exit behavior.

## 5. Read the code in frame order

| File | What to look for |
| --- | --- |
| `airboard/__main__.py` | Starts the app, checks CLI arguments, and prints actionable startup errors. |
| `airboard/camera.py` | Chooses a camera backend, waits for a valid first frame, and releases the device on exit. |
| `airboard/app.py` | Mirrors the live feed, passes each frame through tracking and drawing, and handles keys. |
| `airboard/tracker.py` | Calls MediaPipe Hand Landmarker in VIDEO mode with increasing timestamps. |
| `airboard/gestures.py` | Compares the fingertip gap to palm size. Separate closing and opening thresholds reduce flicker around the pinch boundary. |
| `airboard/board.py` | Smooths successive points, breaks strokes after interruptions or large jumps, and exports the white canvas. |
| `airboard/view.py` | Draws the mirrored preview, cursor, palette, and controls separately from the saved image. |
| `tests/` | Contains repeatable tests that run without a physical camera. |

## 6. Publish to GitHub

1. Complete the laptop checklist. Decide whether to add a license for AirBoard's original code. If you want others to reuse it, you can choose MIT, add the full text in a root `LICENSE` file, and put your chosen copyright holder in the notice. Keep the attribution section below. [GitHub guide to repository licensing](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
2. In the project folder, create the first local commit. The included `.gitignore` excludes the Python environment, downloaded model, and personal exports. Read the staged file list before committing.

   ```powershell
   git init -b main
   git add .
   git status --short
   git commit -m "Build AirBoard AI webcam whiteboard MVP"
   ```

   If Git asks for an identity, set `git config user.name "Your Name"` and `git config user.email "your GitHub email or no-reply address"` in this folder, then retry the commit.

3. On GitHub, create an empty repository named `airboard-ai`. Choose its visibility. Leave the README, `.gitignore`, and license initialization options off because you already have a local commit. Copy the repository's HTTPS URL, replace `YOUR_USERNAME` below, and push. [GitHub guide to pushing local code](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)

   ```powershell
   git remote add origin https://github.com/YOUR_USERNAME/airboard-ai.git
   git remote -v
   git push -u origin main
   ```

4. Open your repository page and check the rendered README. After a clean checkout passes setup and your camera checklist, publish a `v0.1.0` release. A short demo showing two strokes, an erase, and a clean PNG makes the feature easy to see. Add your own demo under `docs/` if you want it shown in the README.

## 7. Roadmap

| Milestone | Build | How to verify |
| --- | --- | --- |
| v0.2 · Reliable gestures | Add a short calibration flow for pinch thresholds and reachable screen bounds. Add a tracking quality indicator. | Try both hands, two camera distances, and dim and bright lighting. Record false marks and broken strokes before and after calibration. |
| v0.3 · Editable strokes | Store strokes and eraser operations as commands, then add undo, redo, and autosave. | Undo through drawing, erasing, and clearing, then redo and compare the restored canvas. Reopen the app and recover the last board. |
| v0.4 · Diagram tools | Add optional line, box, and arrow snapping to turn freehand sketches into diagrams. | Draw a small flowchart with snapping on and off and check that deliberate freehand marks stay as drawn. |

## References and attribution

- [amiraasalah/virtual-whiteboard-air-writing](https://github.com/amiraasalah/virtual-whiteboard-air-writing) informed the camera-and-canvas workflow and gesture-driven drawing tools. Its README describes the project as open source without identifying a specific license or supplying license terms in the visible repository listing.
- [salmanfarsi01/AI-Virtual-Whiteboard](https://github.com/salmanfarsi01/AI-Virtual-Whiteboard) informed the toolbar and smooth-stroke ideas. Its public README and root listing did not show an explicit reuse license.
- AirBoard AI was implemented independently from those ideas. The repository contains its own source and tests. For future reuse of upstream code or assets, obtain explicit terms from the owner and preserve the notices those terms require. [GitHub guide to unlicensed repositories](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)
- The [Google MediaPipe Hand Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker) model is downloaded from Google during setup. MediaPipe, OpenCV, NumPy, and model files remain governed by their respective terms. This repository excludes the third-party weights and installed packages.
