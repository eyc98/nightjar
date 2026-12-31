# Nightjar

Experimental local baby monitor. The current prototype provides webcam video, motion detection and optional experimental cry classification on one computer. It cannot tell who moved, detect distress, or provide dependable alerts. Do not rely on it for supervision.

## Try it on Windows

Use Python 3.11 in PowerShell from this folder.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest
.\.venv\Scripts\python.exe monitor.py
```

Open http://127.0.0.1:8765/ in a recent browser. The simulation moves a circle after five seconds. Press Ctrl+C to stop. To use a webcam instead, run the following and refresh the page.

```powershell
.\.venv\Scripts\python.exe monitor.py --camera 0
```

The server starts capture immediately and keeps running until stopped. Any local user or process that can access the port can view frames. Use a trusted computer. Do not expose this server through port forwarding or a public proxy. There is no authentication. The application keeps the latest frame in memory and writes no video files. The last movement time belongs to the browser tab and only updates while polling.

OpenCV MOG2 learns a background model continuously. After 30 warm-up frames, three consecutive frames with over 1.5% changed pixels trigger movement. Lighting changes can trigger it and small motions can be missed. The thresholds are experimental.

## Optional cry detection

In the same environment, install the extra dependencies and download the checksum-verified [YAMNet ONNX model](https://huggingface.co/mydubber-org/yamnet-onnx) (Apache 2.0) once.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-audio.txt
.\.venv\Scripts\python.exe cry.py
.\.venv\Scripts\python.exe monitor.py --camera 0 --mic
```

The microphone is off by default. **Even with simulated video, --mic uses your real default microphone.** It must support mono 16 kHz input. Stop the process with Ctrl+C to stop listening. Pausing the video or closing the tab does not stop capture. Samples stay in memory for local inference. Only status text goes to the dashboard. There is no audio playback or push notification.

Two consecutive overlapping windows with a baby cry score of at least 0.30 trigger Possible cry. This threshold is unvalidated. The page timestamps detections it observes while polling and may miss events. Audio unavailable indicates startup, missing input or stale results.

## Product commitments and roadmap

| Component | Pricing | Scope |
| --- | --- | --- |
| Server and browser client | Always free and open source | All local inference, live viewing, local events, documented API and pairing protocol. No account, license check or cloud dependency. |
| Official iOS and Android apps | Proposed one-time purchase | Automatic discovery, QR pairing, native playback and notification controls. Local use continues without a subscription. |
| Managed relay | Optional subscription | Away-from-home connectivity when direct connections fail. Allow self-hosted alternatives. |

Only the single-computer prototype exists today. MIT is the initial license for this repository. Review before publishing.

1. Add local audio playback and evaluate the experimental classifier. Measure missed cries, false alerts per hour and latency across rooms, speech, fans and music.
2. Build authenticated LAN access before changing the bind address. Discover via mDNS, confirm a single-use QR invitation, pin device identities and support revocation. Ship a free reference client and test with internet disconnected.
3. Build the paid apps against the same public protocol. Test background playback, lost connections, permission denial and reconnects on physical phones. Make stale feeds obvious.
4. Add remote WebRTC transport with direct connections first and optional TURN fallback. Require end-to-end encrypted media with verified peer identities. Document relay metadata and retention. Test that cancelling the relay preserves all local features.
