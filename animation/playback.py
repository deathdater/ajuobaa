"""Framework-agnostic playback state machine."""

from __future__ import annotations

from dataclasses import dataclass

from core.constants import DEFAULT_FPS, MAX_FPS, MIN_FPS


@dataclass
class PlaybackState:
    fps: int = DEFAULT_FPS
    is_playing: bool = False
    loop: bool = True
    current_frame: int = 0

    @property
    def frame_interval_ms(self) -> int:
        clamped = max(MIN_FPS, min(MAX_FPS, self.fps))
        return max(1, int(round(1000.0 / clamped)))

    def set_fps(self, fps: int) -> None:
        self.fps = max(MIN_FPS, min(MAX_FPS, int(fps)))

    def step_next(self, total_frames: int) -> int:
        if total_frames <= 0:
            self.current_frame = 0
            return 0
        next_idx = self.current_frame + 1
        if next_idx >= total_frames:
            if self.loop:
                next_idx = 0
            else:
                next_idx = total_frames - 1
                self.is_playing = False
        self.current_frame = next_idx
        return self.current_frame

    def step_prev(self, total_frames: int) -> int:
        if total_frames <= 0:
            self.current_frame = 0
            return 0
        prev_idx = self.current_frame - 1
        if prev_idx < 0:
            prev_idx = total_frames - 1 if self.loop else 0
        self.current_frame = prev_idx
        return self.current_frame
