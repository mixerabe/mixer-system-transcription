"""
Whisper Transcription Processor

Handles transcription of audio segments using OpenAI's Whisper model.
"""

import os
import json
import logging
from pathlib import Path
from typing import Optional, Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import openai
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class WhisperTranscriber:
    """Whisper-based transcription processor"""
    
    def __init__(self, max_workers: int = 4):
        self.model = "whisper-1"  # OpenAI's Whisper model
        self.max_workers = max_workers  # Number of parallel transcription threads

        # Initialize OpenAI client
        from config import OPENAI_API_KEY
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not found in environment")

        try:
            self.client = openai.OpenAI(api_key=OPENAI_API_KEY)
            logger.info("OpenAI client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            raise
    
    def transcribe_segments(self, segments_manifest: Dict[str, Any],
                          work_dir: Path) -> Optional[Dict[str, Any]]:
        """
        Transcribe all segments from the manifest using parallel processing.

        Args:
            segments_manifest: Manifest with segment information
            work_dir: Working directory containing segments

        Returns:
            Transcription results with language and per-segment transcripts
        """
        try:
            segments = segments_manifest.get('segments', [])
            if not segments:
                logger.error("No segments found in manifest")
                return None

            logger.info(f"Transcribing {len(segments)} segments in parallel (max {self.max_workers} workers)")

            # Transcribe segments in parallel
            segment_transcripts = []
            detected_language = None

            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all transcription tasks
                future_to_segment = {}
                for i, segment in enumerate(segments):
                    segment_path = Path(segment['path'])
                    future = executor.submit(self._transcribe_segment, segment_path, segment)
                    future_to_segment[future] = (i, segment)

                # Collect results as they complete
                completed = 0
                results_dict = {}

                for future in as_completed(future_to_segment):
                    i, segment = future_to_segment[future]
                    try:
                        transcript = future.result()

                        if not transcript:
                            logger.error(f"Failed to transcribe segment {i}")
                            return None

                        # Use language from first segment for consistency
                        if detected_language is None:
                            detected_language = transcript.get('language', 'unknown')

                        results_dict[i] = transcript
                        completed += 1
                        logger.info(f"Completed segment {completed}/{len(segments)}")

                    except Exception as e:
                        logger.error(f"Segment {i} failed: {e}")
                        return None

                # Sort results by segment index
                segment_transcripts = [results_dict[i] for i in sorted(results_dict.keys())]

            # Compile results
            results = {
                'segments': segment_transcripts,
                'language': detected_language,
                'model': self.model,
                'device': 'api',
                'total_segments': len(segment_transcripts),
                'transcription_method': 'openai_api_parallel',
                'created_at': datetime.now(timezone.utc).isoformat()
            }

            # Save transcription results
            results_path = work_dir / "transcription_results.json"
            with open(results_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)

            logger.info(f"Transcription completed: {len(segment_transcripts)} segments, language: {detected_language}")
            return results

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return None
    
    def _transcribe_segment(self, segment_path: Path, segment_info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Transcribe a single segment using OpenAI Whisper API"""
        try:
            logger.debug(f"Transcribing {segment_path.name} with OpenAI Whisper")

            # Read audio file
            with open(segment_path, 'rb') as audio_file:
                transcript = self.client.audio.transcriptions.create(
                    model=self.model,
                    file=audio_file,
                    response_format="verbose_json",
                    timestamp_granularities=["word"]
                )

            # Extract information from response
            start_time = segment_info.get('start_time', 0)

            # Adjust word timestamps to global timeline
            words = []
            if hasattr(transcript, 'words') and transcript.words:
                for word in transcript.words:
                    words.append({
                        'word': word.word,
                        'start': start_time + word.start,
                        'end': start_time + word.end
                    })

            return {
                'segment_index': segment_info.get('index', 0),
                'start_time': start_time,
                'end_time': segment_info.get('end_time', start_time + transcript.duration),
                'duration': transcript.duration,
                'text': transcript.text,
                'language': transcript.language,
                'words': words,
                'method': 'openai_whisper'
            }

        except Exception as e:
            logger.error(f"OpenAI transcription failed for {segment_path.name}: {e}")
            return None
    
    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

