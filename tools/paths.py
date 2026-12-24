"""Where the outside programs and the disc live (installs shared with Space Griffon, not copied)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAUDE = r"D:\Claude"
EXT = os.environ.get("YM_EXT", os.path.join(CLAUDE, "Space Griffon", "tools", "ext"))
REDUX = os.path.join(EXT, "pcsx-redux", "pcsx-redux.exe")
DUCKSTATION = os.path.join(EXT, "duckstation", "duckstation-qt-x64-ReleaseLTCG.exe")
BIOS_JP = os.path.join(EXT, "duckstation", "bios", "SCPH1000.BIN")   # Japanese BIOS v1.0
BIOS_US = os.path.join(EXT, "duckstation", "bios", "SCPH1001.BIN")
FFMPEG = os.path.join(EXT, "ffmpeg", "ffmpeg.exe")
FFPROBE = os.path.join(EXT, "ffmpeg", "ffprobe.exe")
GHIDRA = os.path.join(EXT, "ghidra_12.1.4_PUBLIC")
WHISPER = os.path.join(CLAUDE, "SubtitleEdit-Windows-x64")

NAME = "PlayStation Comic - Space Adventure Cobra - The Psychogun Vol. 2 (Japan)"
DISC = os.path.join(ROOT, NAME + ".cue")
BIN = os.path.join(ROOT, NAME + " (Track 1).bin")                  # data track; Track 2 = CD audio
DISCDIR = os.path.join(ROOT, "work", "disc")                      # every file extracted (tools/disc.py)
