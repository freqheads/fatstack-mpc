#!/usr/bin/env python3
"""Compatibility entry point; implementation lives in FreqHeads DSP Lab."""
from dsp_lab.hygiene import EXTENSIONS, audio_header, violations, main
from pathlib import Path

if __name__ == "__main__":
    main(Path(__file__).resolve().parents[1])
