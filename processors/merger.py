"""
Transcript Merger Processor

Handles merging of segmented transcripts with overlap trimming and segment markers.
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class TranscriptMerger:
    """Transcript merging processor"""
    
    def __init__(self):
        self.overlap_threshold = 2.0  # seconds
        self.segment_marker_template = "--- segment_break [{index}] @ {timestamp} ---"
    
    def merge_transcripts(self, transcription_results: Dict[str, Any], 
                         segments_manifest: Dict[str, Any]) -> Optional[str]:
        """
        Merge segment transcripts with overlap trimming and segment markers.
        
        Args:
            transcription_results: Results from transcription with per-segment data
            segments_manifest: Original segmentation manifest
            
        Returns:
            Final merged transcript as string, or None on failure
        """
        try:
            segments = transcription_results.get('segments', [])
            if not segments:
                logger.error("No segment transcripts to merge")
                return None
            
            logger.info(f"Merging {len(segments)} transcript segments")
            
            # Sort segments by index to ensure correct order
            segments.sort(key=lambda x: x.get('segment_index', 0))
            
            # Build merged transcript
            merged_parts = []
            previous_end_time = 0.0
            
            for i, segment in enumerate(segments):
                segment_text = segment.get('text', '').strip()
                if not segment_text:
                    logger.warning(f"Empty text in segment {i}")
                    continue
                
                start_time = segment.get('start_time', 0.0)
                end_time = segment.get('end_time', start_time + 60.0)
                
                # Add segment marker (except for first segment)
                if i > 0:
                    timestamp = self._format_timestamp(start_time)
                    marker = self.segment_marker_template.format(
                        index=i + 1,
                        timestamp=timestamp
                    )
                    merged_parts.append(f"\n{marker}\n")
                
                # Process overlap trimming
                processed_text = self._process_overlap(
                    segment_text, segment, i, segments
                )
                
                merged_parts.append(processed_text)
                previous_end_time = end_time
            
            # Join all parts
            final_transcript = ''.join(merged_parts)
            
            # Clean up formatting
            final_transcript = self._clean_transcript(final_transcript)

            logger.info(f"Merged transcript created: {len(final_transcript)} characters")
            return final_transcript
            
        except Exception as e:
            logger.error(f"Transcript merging failed: {e}")
            return None
    
    def _process_overlap(self, segment_text: str, current_segment: Dict[str, Any], 
                        segment_index: int, all_segments: List[Dict[str, Any]]) -> str:
        """
        Process overlap between segments to avoid duplicate text.
        
        For now, implements simple trimming. In a real implementation,
        this would use word-level timestamps to identify and remove duplicates.
        """
        if segment_index == 0:
            # First segment - no trimming needed
            return segment_text
        
        # For subsequent segments, we could implement sophisticated overlap detection
        # For Phase 4, we'll do basic trimming based on timing
        
        start_time = current_segment.get('start_time', 0.0)
        words = current_segment.get('words', [])
        
        if not words:
            # No word-level timestamps, return as-is
            return segment_text
        
        # Find words that start after the overlap period
        overlap_end_time = start_time + self.overlap_threshold
        trimmed_words = []
        
        for word_info in words:
            word_start = word_info.get('start', start_time)
            if word_start >= overlap_end_time:
                trimmed_words.append(word_info.get('word', ''))
        
        if trimmed_words:
            # Reconstruct text from non-overlapping words
            return ' '.join(trimmed_words)
        else:
            # Fallback: return original text
            logger.warning(f"Could not trim overlap for segment {segment_index}")
            return segment_text
    
    def _create_transcript_header(self, transcription_results: Dict[str, Any], 
                                 segments_manifest: Dict[str, Any]) -> str:
        """Create header with metadata for the transcript"""
        language = transcription_results.get('language', 'unknown')
        model = transcription_results.get('model', 'unknown')
        segment_count = transcription_results.get('total_segments', 0)
        total_duration = segments_manifest.get('total_duration', 0.0)
        source_file = segments_manifest.get('source_file', 'unknown')
        
        duration_formatted = self._format_timestamp(total_duration)
        
        header = f"""# Transcription Report

**Source File:** {source_file}
**Language:** {language}
**Model:** {model}
**Total Duration:** {duration_formatted}
**Segments:** {segment_count}
**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}

---"""
        
        return header
    
    def _clean_transcript(self, transcript: str) -> str:
        """Clean up transcript formatting"""
        # Remove excessive whitespace
        lines = transcript.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line:
                cleaned_lines.append(line)
            elif cleaned_lines and not cleaned_lines[-1] == '':
                # Add single blank line
                cleaned_lines.append('')
        
        # Join and ensure proper paragraph spacing
        cleaned = '\n'.join(cleaned_lines)
        
        # Remove multiple consecutive newlines
        while '\n\n\n' in cleaned:
            cleaned = cleaned.replace('\n\n\n', '\n\n')
        
        return cleaned.strip()
    
    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as HH:MM:SS"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _detect_language_consistency(self, segments: List[Dict[str, Any]]) -> str:
        """Detect most common language across segments"""
        languages = {}
        
        for segment in segments:
            lang = segment.get('language', 'unknown')
            languages[lang] = languages.get(lang, 0) + 1
        
        if not languages:
            return 'unknown'
        
        # Return most common language
        return max(languages.items(), key=lambda x: x[1])[0]
    
    def merge_with_timestamps(self, transcription_results: Dict[str, Any], 
                             include_word_timestamps: bool = False) -> Optional[str]:
        """
        Alternative merge method that preserves detailed timestamps.
        Useful for creating SRT or VTT files.
        """
        try:
            segments = transcription_results.get('segments', [])
            if not segments:
                return None
            
            timestamped_parts = []
            
            for segment in segments:
                text = segment.get('text', '').strip()
                start_time = segment.get('start_time', 0.0)
                end_time = segment.get('end_time', start_time + 60.0)
                
                if include_word_timestamps:
                    # Include word-level timestamps
                    words = segment.get('words', [])
                    if words:
                        word_parts = []
                        for word_info in words:
                            word = word_info.get('word', '')
                            word_start = word_info.get('start', start_time)
                            word_parts.append(f"{word}[{self._format_timestamp(word_start)}]")
                        text = ' '.join(word_parts)
                
                timestamp_line = f"[{self._format_timestamp(start_time)} -> {self._format_timestamp(end_time)}]"
                timestamped_parts.append(f"{timestamp_line}\n{text}\n")
            
            return '\n'.join(timestamped_parts)
            
        except Exception as e:
            logger.error(f"Timestamped merge failed: {e}")
            return None

