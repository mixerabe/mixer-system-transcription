"""
Audio Segmentation Processor

Splits audio files into chunks with overlaps for better transcription.
"""

import subprocess
import logging
import json
from pathlib import Path
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

class AudioSegmenter:
    """Audio segmentation with ffmpeg"""

    def __init__(self):
        self.segment_duration = 600  # 10 minutes
        self.overlap_duration = 5    # 5 seconds

    def segment_with_overlap(self, audio_path: Path, work_dir: Path) -> Optional[Dict[str, Any]]:
        """
        Segment audio file into chunks with overlap.

        Args:
            audio_path: Path to audio file
            work_dir: Directory to save segments

        Returns:
            Manifest with segment information
        """
        try:
            # Get audio duration
            duration = self._get_duration(audio_path)
            if duration is None:
                logger.error("Could not get audio duration")
                return None

            logger.info(f"Audio duration: {duration:.1f}s ({duration/60:.1f}m)")

            # If file is shorter than segment duration, use it as-is
            if duration <= self.segment_duration:
                logger.info("File shorter than segment duration, using as single segment")
                return {
                    'segments': [{
                        'path': str(audio_path),
                        'start_time': 0,
                        'end_time': duration,
                        'index': 0
                    }],
                    'total_duration': duration,
                    'source_file': str(audio_path)
                }

            # Calculate segments
            segments = self._create_segments(audio_path, duration, work_dir)
            if not segments:
                logger.error("Failed to create segments")
                return None

            manifest = {
                'segments': segments,
                'total_duration': duration,
                'source_file': str(audio_path),
                'segment_duration': self.segment_duration,
                'overlap_duration': self.overlap_duration
            }

            logger.info(f"Created {len(segments)} segments")
            return manifest

        except Exception as e:
            logger.error(f"Segmentation failed: {e}")
            return None

    def _get_duration(self, audio_path: Path) -> Optional[float]:
        """Get audio duration in seconds using ffprobe"""
        try:
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'json',
                str(audio_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)
            duration = float(data['format']['duration'])
            return duration

        except Exception as e:
            logger.error(f"Failed to get duration: {e}")
            return None

    def _create_segments(self, audio_path: Path, duration: float, work_dir: Path) -> List[Dict[str, Any]]:
        """Create audio segments with overlap"""
        segments = []
        segment_index = 0
        start_time = 0.0

        while start_time < duration:
            # Calculate segment times
            end_time = min(start_time + self.segment_duration, duration)
            segment_duration = end_time - start_time

            # Create segment file
            segment_file = work_dir / f"segment_{segment_index:03d}.mp3"

            # Extract segment using ffmpeg
            if not self._extract_segment(audio_path, segment_file, start_time, segment_duration):
                logger.error(f"Failed to extract segment {segment_index}")
                return []

            # Add to manifest
            segments.append({
                'path': str(segment_file),
                'start_time': start_time,
                'end_time': end_time,
                'index': segment_index
            })

            # Move to next segment (with overlap)
            start_time += self.segment_duration - self.overlap_duration
            segment_index += 1

        return segments

    def _extract_segment(self, input_path: Path, output_path: Path,
                        start_time: float, duration: float) -> bool:
        """Extract audio segment using ffmpeg"""
        try:
            cmd = [
                'ffmpeg',
                '-i', str(input_path),
                '-ss', str(start_time),
                '-t', str(duration),
                '-acodec', 'libmp3lame',
                '-ar', '16000',
                '-ac', '1',
                '-b:a', '192k',
                '-y',
                str(output_path)
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )

            logger.debug(f"Created segment: {output_path.name}")
            return True

        except subprocess.CalledProcessError as e:
            logger.error(f"ffmpeg failed: {e.stderr}")
            return False
        except Exception as e:
            logger.error(f"Segment extraction failed: {e}")
            return False
