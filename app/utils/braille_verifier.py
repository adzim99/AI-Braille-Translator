"""
Enhanced Braille Verification and Translation Enhancement Tool
============================================================

Validates and enhances system-generated Braille against Liblouis Grade 2 standards.
Removes unsupported symbols and improves translation quality for hardware compatibility.
Based on comprehensive Unified English Braille standards.
"""

import re
from typing import Dict, List, Tuple, Optional, Set
from dataclasses import dataclass


@dataclass
class BrailleReference:
    """Reference Braille translation from text-lib.txt"""
    text_number: int
    source_text: str
    liblouis_output: str
    table_type: str


class BrailleVerifier:
    """Enhanced Braille verifier with symbol validation and hardware optimization"""
    
    def __init__(self):
        self.references = self._load_references()
        self.grade2_contractions = self._init_grade2_contractions()
        self.valid_braille_unicode = self._init_valid_braille_unicode()
        self.symbol_replacements = self._init_symbol_replacements()
    
    def _init_valid_braille_unicode(self) -> Set[str]:
        """Initialize set of valid Braille Unicode characters for hardware compatibility"""
        valid_chars = set()
        
        # Add all valid 6-dot Braille patterns (64 patterns: 2^6)
        for i in range(64):
            unicode_char = chr(0x2800 + i)
            valid_chars.add(unicode_char)
        
        # Add essential spacing characters
        valid_chars.update([' ', '\n', '\t'])
        
        return valid_chars
    
    def _init_symbol_replacements(self) -> Dict[str, str]:
        """Initialize symbol replacement mappings for hardware compatibility"""
        return {
            # Remove or replace unsupported symbols that cause hardware issues
            '□': '',      # Remove placeholder boxes
            '▢': '',      # Remove placeholder symbols  
            '◯': '',      # Remove circle symbols
            '○': '',      # Remove empty circles
            '●': '',      # Remove filled circles
            '◆': '',      # Remove diamond symbols
            '◇': '',      # Remove empty diamonds
            '★': '',      # Remove star symbols
            '☆': '',      # Remove empty stars
            '※': '',      # Remove reference marks
            '⚠': '',      # Remove warning symbols
            '⚡': '',      # Remove lightning symbols
            '⛔': '',      # Remove prohibition symbols
            '✓': '',      # Remove checkmarks
            '✗': '',      # Remove cross marks
            '▲': '',      # Remove triangles
            '▼': '',      # Remove inverted triangles
            '►': '',      # Remove arrows
            '◄': '',      # Remove left arrows
            # Standard punctuation mappings to Braille
            '?': '⠦',     # Question mark
            '!': '⠖',     # Exclamation
            ',': '⠂',     # Comma
            '.': '⠲',     # Period
            ';': '⠆',     # Semicolon
            ':': '⠒',     # Colon
            '(': '⠷',     # Opening parenthesis
            ')': '⠾',     # Closing parenthesis
            '"': '⠦',     # Quotation mark
            "'": '⠄',     # Apostrophe
            '-': '⠤',     # Hyphen
            '–': '⠤',     # En dash
            '—': '⠤⠤',   # Em dash
        }
    
    def validate_and_enhance_braille(self, braille_text: str) -> Tuple[str, List[str]]:
        """
        Validate and enhance Braille text for maximum hardware compatibility
        
        Returns:
            Tuple[str, List[str]]: (enhanced_braille, issues_found)
        """
        if not braille_text:
            return "", ["Empty Braille text provided"]
        
        issues = []
        enhanced_text = braille_text
        
        # 1. Remove completely invalid symbols that cause hardware conflicts
        invalid_chars = []
        for char in braille_text:
            if char not in self.valid_braille_unicode:
                invalid_chars.append(char)
        
        if invalid_chars:
            unique_invalid = list(set(invalid_chars))
            issues.append(f"Invalid characters found: {len(unique_invalid)} types")
            
            # Replace known symbols, remove unknown ones
            for char in unique_invalid:
                if char in self.symbol_replacements:
                    replacement = self.symbol_replacements[char]
                    enhanced_text = enhanced_text.replace(char, replacement)
                    if replacement:
                        issues.append(f"Replaced '{char}' → '{replacement}'")
                    else:
                        issues.append(f"Removed '{char}'")
                else:
                    # Remove completely unknown characters
                    enhanced_text = enhanced_text.replace(char, '')
                    issues.append(f"Removed unknown: '{char}'")
        
        # 2. Validate strict Braille Unicode block compliance (U+2800-U+28FF)
        non_braille_pattern = re.compile(r'[^\u2800-\u28FF\s]')
        non_braille_matches = non_braille_pattern.findall(enhanced_text)
        
        if non_braille_matches:
            unique_non_braille = list(set(non_braille_matches))
            issues.append(f"Non-Braille Unicode found: {unique_non_braille}")
            # Remove all non-Braille characters for hardware safety
            enhanced_text = non_braille_pattern.sub('', enhanced_text)
        
        # 3. Clean up excessive whitespace that can cause display issues
        enhanced_text = re.sub(r'\s+', ' ', enhanced_text).strip()
        
        # 4. Validate length for hardware limitations
        if len(enhanced_text) > 100:
            enhanced_text = enhanced_text[:100]
            issues.append("Truncated to 100 characters for hardware compatibility")
        
        # 5. Ensure proper Grade 2 structure
        structure_issues = self._validate_grade2_structure(enhanced_text)
        issues.extend(structure_issues)
        
        return enhanced_text, issues
    
    def _validate_grade2_structure(self, braille_text: str) -> List[str]:
        """Validate Grade 2 Braille structure and patterns"""
        issues = []
        
        # Check for common structural problems
        if '⠮⠮' in braille_text:  # Double 'the' contractions
            issues.append("Double contraction detected - may indicate translation error")
        
        if '⠁⠁' in braille_text:  # Double 'a' 
            issues.append("Repeated single letters detected")
            
        # Check for proper word spacing
        if '⠀' in braille_text:  # Braille space character
            issues.append("Non-standard Braille space character found")
        
        return issues
    
    def get_hardware_safe_braille(self, braille_text: str) -> str:
        """
        Get hardware-optimized Braille text for servo display system
        
        Args:
            braille_text: Input Braille Unicode text
            
        Returns:
            str: Hardware-compatible Braille optimized for 6-servo system
        """
        # First, validate and enhance the text
        enhanced_text, issues = self.validate_and_enhance_braille(braille_text)
        
        # Additional hardware-specific optimizations
        
        # 1. Remove spaces for character-by-character display
        chars_only = enhanced_text.replace(' ', '')
        
        # 2. Validate each character for 6-dot servo compatibility
        hardware_safe_chars = []
        for char in chars_only:
            if char in self.valid_braille_unicode and char != ' ':
                # Convert to dot pattern validation
                unicode_value = ord(char)
                dot_pattern = unicode_value - 0x2800
                
                # Ensure it's a valid 6-dot pattern (0-63)
                if 0 <= dot_pattern <= 63:
                    hardware_safe_chars.append(char)
        
        # 3. Limit to reasonable length for hardware display timing
        max_chars = 50  # Reasonable limit for demonstration
        if len(hardware_safe_chars) > max_chars:
            hardware_safe_chars = hardware_safe_chars[:max_chars]
        
        return ''.join(hardware_safe_chars)
    
    def convert_to_dot_patterns(self, braille_text: str) -> List[List[int]]:
        """
        Convert Braille Unicode to 6-dot patterns for servo control
        
        Args:
            braille_text: Braille Unicode string
            
        Returns:
            List[List[int]]: List of 6-dot patterns (each pattern is [dot1, dot2, dot3, dot4, dot5, dot6])
        """
        hardware_safe = self.get_hardware_safe_braille(braille_text)
        dot_patterns = []
        
        for char in hardware_safe:
            if char != ' ':
                # Convert Unicode to dot pattern
                unicode_value = ord(char)
                dot_value = unicode_value - 0x2800
                
                # Convert to 6-dot binary pattern
                dots = []
                for i in range(6):
                    dots.append(1 if (dot_value & (1 << i)) else 0)
                
                dot_patterns.append(dots)
        
        return dot_patterns
    
    def _load_references(self) -> Dict[int, BrailleReference]:
        """Load reference Braille translations"""
        refs = {}
        
        # Load reference data for validation
        sample_refs = {
            1: BrailleReference(
                text_number=1,
                source_text="1. A significant portion of the global population experiences visual impairments, yet access to Braille versions of published materials remains severely limited. This restriction hinders their participation in education, employment, and digital content. Commercial refreshable Braille displays are prohibitively expensive, rendering them inaccessible to many institutions and individuals, particularly within regions such as Malaysia. Existing rule-based Natural Language Processing (NLP) techniques for Braille translation frequently encounter inherent linguistic complexities, especially those found in Grade 2 Braille contractions and multilingual texts. Traditional methods also face challenges with hardware, including inefficient actuation and the absence of real-time tactile output.",
                liblouis_output="⠼⠁⠲ ⠠⠁ ⠎⠊⠛⠝⠊⠋⠊⠉⠁⠝⠞ ⠏⠕⠗⠰⠝ ⠷ ⠮ ⠛⠇⠕⠃⠁⠇ ⠏⠕⠏⠥⠇⠁⠰⠝ ⠑⠭⠏⠻⠊⠰⠑⠎ ⠧⠊⠎⠥⠁⠇ ⠊⠍⠏⠁⠊⠗⠰⠞⠎⠂ ⠽⠑⠞ ⠁⠒⠑⠎⠎ ⠞⠕ ⠠⠃⠗⠇ ⠧⠻⠨⠝⠎ ⠷ ⠏⠥⠃⠇⠊⠩⠫ ⠍⠁⠞⠻⠊⠁⠇⠎ ⠗⠑⠍⠁⠔⠎ ⠎⠑⠧⠻⠑⠇⠽ ⠇⠊⠍⠊⠞⠫⠲ ⠠⠹ ⠗⠑⠌⠗⠊⠉⠰⠝ ⠓⠔⠙⠻⠎ ⠸⠮ ⠐⠏⠊⠉⠊⠏⠁⠰⠝ ⠔ ⠫⠥⠉⠁⠰⠝⠂ ⠑⠍⠏⠇⠕⠽⠰⠞⠂ ⠯ ⠙⠊⠛⠊⠞⠁⠇ ⠒⠞⠢⠞⠲ ⠠⠉⠕⠍⠍⠻⠉⠊⠁⠇ ⠗⠑⠋⠗⠑⠩⠁⠃⠇⠑ ⠠⠃⠗⠇ ⠲⠏⠇⠁⠽⠎ ⠜⠑ ⠏⠗⠕⠓⠊⠃⠊⠞⠊⠧⠑⠇⠽ ⠑⠭⠏⠢⠎⠊⠧⠑⠂ ⠗⠢⠙⠻⠬ ⠮⠍ ⠔⠁⠒⠑⠎⠎⠊⠃⠇⠑ ⠞⠕ ⠸⠍ ⠔⠌⠊⠞⠥⠰⠝⠎ ⠯ ⠔⠙⠊⠧⠊⠙⠥⠁⠇⠎⠂ ⠐⠏⠊⠉⠥⠇⠜⠇⠽ ⠾⠔ ⠗⠑⠛⠊⠕⠝⠎ ⠎⠡ ⠵ ⠠⠍⠁⠇⠁⠽⠎⠊⠁⠲ ⠠⠑⠭⠊⠌⠬ ⠗⠥⠇⠑⠤⠃⠁⠎⠫ ⠠⠝⠁⠞⠥⠗⠁⠇ ⠠⠇⠁⠝⠛⠥⠁⠛⠑ ⠠⠏⠗⠕⠉⠑⠎⠎⠬ ⠐⠣⠠⠠⠝⠇⠏⠐⠜ ⠞⠑⠡⠝⠊⠟⠥⠑⠎ ⠿ ⠠⠃⠗⠇ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠋⠗⠑⠟⠥⠢⠞⠇⠽ ⠢⠉⠨⠞⠻ ⠔⠓⠻⠢⠞ ⠇⠬⠥⠊⠌⠊⠉ ⠉⠕⠍⠏⠇⠑⠭⠊⠞⠊⠑⠎⠂ ⠑⠎⠏⠑⠉⠊⠁⠇⠇⠽ ⠘⠹ ⠋⠨⠙ ⠔ ⠠⠛⠗⠁⠙⠑ ⠼⠃ ⠠⠃⠗⠇ ⠒⠞⠗⠁⠉⠰⠝⠎ ⠯ ⠍⠥⠇⠞⠊⠇⠬⠥⠁⠇ ⠞⠑⠭⠞⠎⠲ ⠠⠞⠗⠁⠙⠊⠰⠝⠁⠇ ⠍⠑⠹⠕⠙⠎ ⠁⠇ ⠋⠁⠉⠑ ⠡⠁⠇⠇⠢⠛⠑⠎ ⠾ ⠓⠜⠙⠺⠜⠑⠂ ⠔⠉⠇⠥⠙⠬ ⠔⠑⠖⠊⠉⠊⠢⠞ ⠁⠉⠞⠥⠁⠰⠝ ⠯ ⠮ ⠁⠃⠎⠰⠑ ⠷ ⠗⠂⠇⠤⠐⠞ ⠞⠁⠉⠞⠊⠇⠑ ⠳⠞⠏⠥⠞⠲",
                table_type="English, unified, contracted"
            ),
            2: BrailleReference(
                text_number=2, 
                source_text="2. This research addresses these critical gaps by designing and developing a low-cost, Artificial Intelligence (AI)-driven system. The system integrates a state-of-the-art Large Language Model (LLM) pipeline, specifically utilising the Ollama platform with the Gemma3 model, to translate digital text into Grade 2 Braille Unicode with high contextual accuracy. This software component overcomes the limitations of traditional translation methods by leveraging advanced AI for nuanced linguistic handling. The system also incorporates cost-effective hardware, comprising text extraction from diverse digital formats, LLM-based translation, Braille character mapping, and Arduino-controlled actuation. The evaluation of this system focuses on translation accuracy with established standards, hardware reliability, and comprehensive user satisfaction assessments. The culmination of this research will democratise access to essential Braille literacy tools, promoting inclusivity for visually impaired communities in low-resource settings.",
                liblouis_output="⠼⠃⠲ ⠠⠹ ⠗⠑⠎⠑⠜⠡ ⠁⠙⠙⠗⠑⠎⠎⠑⠎ ⠘⠮ ⠉⠗⠊⠞⠊⠉⠁⠇ ⠛⠁⠏⠎ ⠃⠽ ⠙⠑⠎⠊⠛⠝⠬ ⠯ ⠙⠑⠧⠑⠇⠕⠏⠬ ⠁ ⠇⠪⠤⠉⠕⠌⠂ ⠠⠜⠞⠊⠋⠊⠉⠊⠁⠇ ⠠⠔⠞⠑⠇⠇⠊⠛⠰⠑ ⠐⠣⠠⠠⠁⠊⠐⠜⠤⠙⠗⠊⠧⠢ ⠎⠽⠌⠑⠍⠲ ⠠⠮ ⠎⠽⠌⠑⠍ ⠔⠞⠑⠛⠗⠁⠞⠑⠎ ⠁ ⠌⠁⠞⠑⠤⠷⠤⠮⠤⠜⠞ ⠠⠇⠜⠛⠑ ⠠⠇⠁⠝⠛⠥⠁⠛⠑ ⠠⠍⠕⠙⠑⠇ ⠐⠣⠠⠠⠇⠇⠍⠐⠜ ⠏⠊⠏⠑⠇⠔⠑⠂ ⠎⠏⠑⠉⠊⠋⠊⠉⠁⠇⠇⠽ ⠥⠞⠊⠇⠊⠎⠬ ⠮ ⠠⠕⠇⠇⠁⠍⠁ ⠏⠇⠁⠞⠿⠍ ⠾ ⠮ ⠠⠛⠑⠍⠍⠁⠼⠉ ⠍⠕⠙⠑⠇⠂ ⠞⠕ ⠞⠗⠁⠝⠎⠇⠁⠞⠑ ⠙⠊⠛⠊⠞⠁⠇ ⠞⠑⠭⠞ ⠔⠞⠕ ⠠⠛⠗⠁⠙⠑ ⠼⠃ ⠠⠃⠗⠇ ⠠⠥⠝⠊⠉⠕⠙⠑ ⠾ ⠓⠊⠣ ⠒⠞⠑⠭⠞⠥⠁⠇ ⠁⠒⠥⠗⠁⠉⠽⠲ ⠠⠹ ⠎⠷⠞⠺⠜⠑ ⠉⠕⠍⠏⠕⠝⠢⠞ ⠕⠧⠻⠉⠕⠍⠑⠎ ⠮ ⠇⠊⠍⠊⠞⠁⠰⠝⠎ ⠷ ⠞⠗⠁⠙⠊⠰⠝⠁⠇ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠍⠑⠹⠕⠙⠎ ⠃⠽ ⠇⠐⠑⠁⠛⠬ ⠁⠙⠧⠨⠑⠙ ⠠⠠⠁⠊ ⠿ ⠝⠥⠨⠑⠙ ⠇⠬⠥⠊⠌⠊⠉ ⠓⠯⠇⠬⠲ ⠠⠮ ⠎⠽⠌⠑⠍ ⠁⠇ ⠔⠉⠕⠗⠏⠕⠗⠁⠞⠑⠎ ⠉⠕⠌⠤⠑⠖⠑⠉⠞⠊⠧⠑ ⠓⠜⠙⠺⠜⠑⠂ ⠉⠕⠍⠏⠗⠊⠎⠬ ⠞⠑⠭⠞ ⠑⠭⠞⠗⠁⠉⠰⠝ ⠋ ⠙⠊⠧⠻⠎⠑ ⠙⠊⠛⠊⠞⠁⠇ ⠿⠍⠁⠞⠎⠂ ⠠⠠⠇⠇⠍⠤⠃⠁⠎⠫ ⠞⠗⠁⠝⠎⠇⠁⠰⠝⠂ ⠠⠃⠗⠇ ⠐⠡ ⠍⠁⠏⠏⠬⠂ ⠯ ⠠⠜⠙⠥⠔⠕⠤⠒⠞⠗⠕⠇⠇⠫ ⠁⠉⠞⠥⠁⠰⠝⠲ ⠠⠮ ⠑⠧⠁⠇⠥⠁⠰⠝ ⠷ ⠹ ⠎⠽⠌⠑⠍ ⠋⠕⠉⠥⠎⠑⠎ ⠕⠝ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠁⠒⠥⠗⠁⠉⠽ ⠾ ⠑⠌⠁⠃⠇⠊⠩⠫ ⠌⠯⠜⠙⠎⠂ ⠓⠜⠙⠺⠜⠑ ⠗⠑⠇⠊⠁⠃⠊⠇⠰⠽⠂ ⠯ ⠉⠕⠍⠏⠗⠑⠓⠢⠎⠊⠧⠑ ⠥⠎⠻ ⠎⠁⠞⠊⠎⠋⠁⠉⠰⠝ ⠁⠎⠎⠑⠎⠎⠰⠞⠎⠲ ⠠⠮ ⠉⠥⠇⠍⠔⠁⠰⠝ ⠷ ⠹ ⠗⠑⠎⠑⠜⠡ ⠺ ⠙⠑⠍⠕⠉⠗⠁⠞⠊⠎⠑ ⠁⠒⠑⠎⠎ ⠞⠕ ⠑⠎⠎⠢⠞⠊⠁⠇ ⠠⠃⠗⠇ ⠇⠊⠞⠻⠁⠉⠽ ⠞⠕⠕⠇⠎⠂ ⠏⠗⠕⠍⠕⠞⠬ ⠔⠉⠇⠥⠎⠊⠧⠰⠽ ⠿ ⠧⠊⠎⠥⠁⠇⠇⠽ ⠊⠍⠏⠁⠊⠗⠫ ⠉⠕⠍⠍⠥⠝⠊⠞⠊⠑⠎ ⠔ ⠇⠪⠤⠗⠑⠎⠳⠗⠉⠑ ⠎⠑⠞⠞⠬⠎⠲",
                table_type="English, unified, contracted"
            ),
            3: BrailleReference(
                text_number=3, 
                source_text="3. This Master of Artificial Intelligence research project, which focuses on enhancing accessibility through Braille translation and display, owes its successful culmination to several invaluable contributions. The University of Malaya provided the foundational academic environment and the opportunity to pursue this degree.",
                liblouis_output="⠼⠉⠲ ⠠⠹ ⠠⠍⠁⠌⠻ ⠷ ⠠⠜⠞⠊⠋⠊⠉⠊⠁⠇ ⠠⠔⠞⠑⠇⠇⠊⠛⠰⠑ ⠗⠑⠎⠑⠜⠡ ⠏⠗⠕⠚⠑⠉⠞⠂ ⠱ ⠋⠕⠉⠥⠎⠑⠎ ⠕⠝ ⠢⠓⠁⠝⠉⠬ ⠁⠒⠑⠎⠎⠊⠃⠊⠇⠰⠽ ⠐⠹ ⠠⠃⠗⠇ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠯ ⠲⠏⠇⠁⠽⠂ ⠪⠑⠎ ⠭⠎ ⠎⠥⠒⠑⠎⠎⠰⠇ ⠉⠥⠇⠍⠔⠁⠰⠝ ⠞⠕ ⠎⠐⠑⠁⠇ ⠔⠧⠁⠇⠥⠁⠃⠇⠑ ⠒⠞⠗⠊⠃⠥⠰⠝⠎⠲ ⠠⠮ ⠠⠥⠝⠊⠧⠻⠎⠰⠽ ⠷ ⠠⠍⠁⠇⠁⠽⠁ ⠏⠗⠕⠧⠊⠙⠫ ⠮ ⠋⠨⠙⠁⠰⠝⠁⠇ ⠁⠉⠁⠙⠑⠍⠊⠉ ⠢⠧⠊⠗⠕⠝⠰⠞ ⠯ ⠮ ⠕⠏⠏⠕⠗⠞⠥⠝⠰⠽ ⠞⠕ ⠏⠥⠗⠎⠥⠑ ⠹ ⠙⠑⠛⠗⠑⠑⠲",
                table_type="English, unified, contracted"
            ),
            4: BrailleReference(
                text_number=4, 
                source_text="4. Profound gratitude extends to Dr. Zati Hakim Binti Azizul Hasan, whose expert guidance, critical insights, and unwavering support proved indispensable throughout the entire research process. Her mentorship was pivotal in navigating the complexities of integrating large language models with tactile display technology.",
                liblouis_output="⠼⠙⠲ ⠠⠏⠗⠷⠨⠙ ⠛⠗⠁⠞⠊⠞⠥⠙⠑ ⠑⠭⠞⠢⠙⠎ ⠞⠕ ⠠⠙⠗⠲ ⠠⠵⠁⠞⠊ ⠠⠓⠁⠅⠊⠍ ⠠⠃⠔⠞⠊ ⠠⠁⠵⠊⠵⠥⠇ ⠠⠓⠁⠎⠁⠝⠂ ⠘⠱ ⠑⠭⠏⠻⠞ ⠛⠥⠊⠙⠨⠑⠂ ⠉⠗⠊⠞⠊⠉⠁⠇ ⠔⠎⠊⠣⠞⠎⠂ ⠯ ⠥⠝⠺⠁⠧⠻⠬ ⠎⠥⠏⠏⠕⠗⠞ ⠏⠗⠕⠧⠫ ⠔⠙⠊⠎⠏⠢⠎⠁⠃⠇⠑ ⠐⠹⠳⠞ ⠮ ⠢⠞⠊⠗⠑ ⠗⠑⠎⠑⠜⠡ ⠏⠗⠕⠉⠑⠎⠎⠲ ⠠⠓⠻ ⠍⠢⠞⠕⠗⠩⠊⠏ ⠴ ⠏⠊⠧⠕⠞⠁⠇ ⠔ ⠝⠁⠧⠊⠛⠁⠞⠬ ⠮ ⠉⠕⠍⠏⠇⠑⠭⠊⠞⠊⠑⠎ ⠷ ⠔⠞⠑⠛⠗⠁⠞⠬ ⠇⠜⠛⠑ ⠇⠁⠝⠛⠥⠁⠛⠑ ⠍⠕⠙⠑⠇⠎ ⠾ ⠞⠁⠉⠞⠊⠇⠑ ⠲⠏⠇⠁⠽ ⠞⠑⠡⠝⠕⠇⠕⠛⠽⠲",
                table_type="English, unified, contracted"
            ),
            5: BrailleReference(
                text_number=5, 
                source_text="5. The Faculty of Computer Science and Information Technology offered essential resources and a stimulating intellectual atmosphere, which greatly facilitated the technical development. This project also acknowledges the inspiration derived from the global visually impaired communities, whose limited access to published materials in Braille underscores the significance and societal impact of this work.",
                liblouis_output="⠼⠑⠲ ⠠⠮ ⠠⠋⠁⠉⠥⠇⠞⠽ ⠷ ⠠⠉⠕⠍⠏⠥⠞⠻ ⠠⠎⠉⠊⠰⠑ ⠯ ⠠⠔⠿⠍⠁⠰⠝ ⠠⠞⠑⠡⠝⠕⠇⠕⠛⠽ ⠷⠋⠻⠫ ⠑⠎⠎⠢⠞⠊⠁⠇ ⠗⠑⠎⠳⠗⠉⠑⠎ ⠯ ⠁ ⠌⠊⠍⠥⠇⠁⠞⠬ ⠔⠞⠑⠇⠇⠑⠉⠞⠥⠁⠇ ⠁⠞⠍⠕⠎⠏⠐⠓⠂ ⠱ ⠛⠗⠞⠇⠽ ⠋⠁⠉⠊⠇⠊⠞⠁⠞⠫ ⠮ ⠞⠑⠡⠝⠊⠉⠁⠇ ⠙⠑⠧⠑⠇⠕⠏⠰⠞⠲ ⠠⠹ ⠏⠗⠕⠚⠑⠉⠞ ⠁⠇ ⠁⠉⠐⠅⠇⠫⠛⠑⠎ ⠮ ⠔⠎⠏⠊⠗⠁⠰⠝ ⠙⠻⠊⠧⠫ ⠋ ⠮ ⠛⠇⠕⠃⠁⠇ ⠧⠊⠎⠥⠁⠇⠇⠽ ⠊⠍⠏⠁⠊⠗⠫ ⠉⠕⠍⠍⠥⠝⠊⠞⠊⠑⠎⠂ ⠘⠱ ⠇⠊⠍⠊⠞⠫ ⠁⠒⠑⠎⠎ ⠞⠕ ⠏⠥⠃⠇⠊⠩⠫ ⠍⠁⠞⠻⠊⠁⠇⠎ ⠔ ⠠⠃⠗⠇ ⠐⠥⠎⠉⠕⠗⠑⠎ ⠮ ⠎⠊⠛⠝⠊⠋⠊⠉⠨⠑ ⠯ ⠎⠕⠉⠊⠑⠞⠁⠇ ⠊⠍⠏⠁⠉⠞ ⠷ ⠹ ⠐⠺⠲",
                table_type="English, unified, contracted"
            ),
            6: BrailleReference(
                text_number=6, 
                source_text="6. Integral to the system's development were contributions from Google DeepMind, which provided the Gemma3 model, as well as the robust open-source communities behind the Ollama platform and the Arduino ecosystem. These technologies underpinned the innovative approach to accurate Grade 2 Braille Unicode translation and cost-effective tactile feedback.",
                liblouis_output="⠼⠋⠲ ⠠⠔⠞⠑⠛⠗⠁⠇ ⠞⠕ ⠮ ⠎⠽⠌⠑⠍⠄⠎ ⠙⠑⠧⠑⠇⠕⠏⠰⠞ ⠶ ⠒⠞⠗⠊⠃⠥⠰⠝⠎ ⠋ ⠠⠛⠕⠕⠛⠇⠑ ⠠⠙⠑⠑⠏⠠⠍⠔⠙⠂ ⠱ ⠏⠗⠕⠧⠊⠙⠫ ⠮ ⠠⠛⠑⠍⠍⠁⠼⠉ ⠍⠕⠙⠑⠇⠂ ⠵ ⠺⠑⠇⠇ ⠵ ⠮ ⠗⠕⠃⠥⠌ ⠕⠏⠢⠤⠎⠳⠗⠉⠑ ⠉⠕⠍⠍⠥⠝⠊⠞⠊⠑⠎ ⠆⠓ ⠮ ⠠⠕⠇⠇⠁⠍⠁ ⠏⠇⠁⠞⠿⠍ ⠯ ⠮ ⠠⠜⠙⠥⠔⠕ ⠑⠉⠕⠎⠽⠌⠑⠍⠲ ⠠⠘⠮ ⠞⠑⠡⠝⠕⠇⠕⠛⠊⠑⠎ ⠐⠥⠏⠔⠝⠫ ⠮ ⠔⠝⠕⠧⠁⠞⠊⠧⠑ ⠁⠏⠏⠗⠕⠁⠡ ⠞⠕ ⠁⠒⠥⠗⠁⠞⠑ ⠠⠛⠗⠁⠙⠑ ⠼⠃ ⠠⠃⠗⠇ ⠠⠥⠝⠊⠉⠕⠙⠑ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠯ ⠉⠕⠌⠤⠑⠖⠑⠉⠞⠊⠧⠑ ⠞⠁⠉⠞⠊⠇⠑ ⠋⠑⠫⠃⠁⠉⠅⠲",
                table_type="English, unified, contracted"
            ),
            7: BrailleReference(
                text_number=7, 
                source_text="7. Finally, the consistent encouragement and support from family and friends were crucial in sustaining this demanding academic endeavour. This research endeavours to contribute meaningfully to democratising access to essential Braille literacy tools in low-resource settings.",
                liblouis_output="⠼⠛⠲ ⠠⠋⠔⠁⠇⠇⠽⠂ ⠮ ⠒⠎⠊⠌⠢⠞ ⠢⠉⠳⠗⠁⠛⠑⠰⠞ ⠯ ⠎⠥⠏⠏⠕⠗⠞ ⠋ ⠋⠁⠍⠊⠇⠽ ⠯ ⠋⠗⠎ ⠶ ⠉⠗⠥⠉⠊⠁⠇ ⠔ ⠎⠥⠌⠁⠔⠬ ⠹ ⠙⠑⠍⠯⠬ ⠁⠉⠁⠙⠑⠍⠊⠉ ⠢⠙⠂⠧⠳⠗⠲ ⠠⠹ ⠗⠑⠎⠑⠜⠡ ⠢⠙⠂⠧⠳⠗⠎ ⠞⠕ ⠒⠞⠗⠊⠃⠥⠞⠑ ⠍⠂⠝⠬⠰⠇⠇⠽ ⠞⠕ ⠙⠑⠍⠕⠉⠗⠁⠞⠊⠎⠬ ⠁⠒⠑⠎⠎ ⠞⠕ ⠑⠎⠎⠢⠞⠊⠁⠇ ⠠⠃⠗⠇ ⠇⠊⠞⠻⠁⠉⠽ ⠞⠕⠕⠇⠎ ⠔ ⠇⠪⠤⠗⠑⠎⠳⠗⠉⠑ ⠎⠑⠞⠞⠬⠎⠲",
                table_type="English, unified, contracted"
            ),
            8: BrailleReference(
                text_number=8, 
                source_text="8. This chapter provides a comprehensive introduction to the research project, setting the global context for visual impairment and addressing the limitations of current Braille accessibility technologies. It articulates the significance of the proposed AI-driven solution and outlines the motivations underlying this study. The discussion highlights the potential impact of this research on enhancing access to essential Braille literacy tools, thereby contributing to a more equitable environment for individuals with visual impairments.",
                liblouis_output="⠼⠓⠲ ⠠⠹ ⠡⠁⠏⠞⠻ ⠏⠗⠕⠧⠊⠙⠑⠎ ⠁ ⠉⠕⠍⠏⠗⠑⠓⠢⠎⠊⠧⠑ ⠔⠞⠗⠕⠙⠥⠉⠰⠝ ⠞⠕ ⠮ ⠗⠑⠎⠑⠜⠡ ⠏⠗⠕⠚⠑⠉⠞⠂ ⠎⠑⠞⠞⠬ ⠮ ⠛⠇⠕⠃⠁⠇ ⠒⠞⠑⠭⠞ ⠿ ⠧⠊⠎⠥⠁⠇ ⠊⠍⠏⠁⠊⠗⠰⠞ ⠯ ⠁⠙⠙⠗⠑⠎⠎⠬ ⠮ ⠇⠊⠍⠊⠞⠁⠰⠝⠎ ⠷ ⠉⠥⠗⠗⠢⠞ ⠠⠃⠗⠇ ⠁⠒⠑⠎⠎⠊⠃⠊⠇⠰⠽ ⠞⠑⠡⠝⠕⠇⠕⠛⠊⠑⠎⠲ ⠠⠭ ⠜⠞⠊⠉⠥⠇⠁⠞⠑⠎ ⠮ ⠎⠊⠛⠝⠊⠋⠊⠉⠨⠑ ⠷ ⠮ ⠏⠗⠕⠏⠕⠎⠫ ⠠⠠⠁⠊⠤⠙⠗⠊⠧⠢ ⠎⠕⠇⠥⠰⠝ ⠯ ⠳⠞⠇⠔⠑⠎ ⠮ ⠍⠕⠞⠊⠧⠁⠰⠝⠎ ⠐⠥⠇⠽⠬ ⠹ ⠌⠥⠙⠽⠲ ⠠⠮ ⠲⠉⠥⠎⠨⠝ ⠓⠊⠣⠇⠊⠣⠞⠎ ⠮ ⠏⠕⠞⠢⠞⠊⠁⠇ ⠊⠍⠏⠁⠉⠞ ⠷ ⠹ ⠗⠑⠎⠑⠜⠡ ⠕⠝ ⠢⠓⠁⠝⠉⠬ ⠁⠒⠑⠎⠎ ⠞⠕ ⠑⠎⠎⠢⠞⠊⠁⠇ ⠠⠃⠗⠇ ⠇⠊⠞⠻⠁⠉⠽ ⠞⠕⠕⠇⠎⠂ ⠐⠮⠃⠽ ⠒⠞⠗⠊⠃⠥⠞⠬ ⠞⠕ ⠁ ⠍ ⠑⠟⠥⠊⠞⠁⠃⠇⠑ ⠢⠧⠊⠗⠕⠝⠰⠞ ⠿ ⠔⠙⠊⠧⠊⠙⠥⠁⠇⠎ ⠾ ⠧⠊⠎⠥⠁⠇ ⠊⠍⠏⠁⠊⠗⠰⠞⠎⠲",
                table_type="English, unified, contracted"
            ),
            9: BrailleReference(
                text_number=9, 
                source_text="9. This chapter carefully defines the research problem through an exploration of the complex difficulties that individuals with visual impairments encounter when trying to access Braille materials. It methodically examines the insufficient supply and expensive nature of Braille resources, the linguistic challenges intrinsic to Braille translation, the shortcomings of conventional rule-based systems, and the common issues of hardware affordability and performance in tactile displays. The chapter concludes by pinpointing key gaps in the combination of AI with affordable hardware solutions, which provides the motivation for the suggested research.",
                liblouis_output="⠼⠊⠲ ⠠⠹ ⠡⠁⠏⠞⠻ ⠉⠜⠑⠰⠇⠇⠽ ⠙⠑⠋⠔⠑⠎ ⠮ ⠗⠑⠎⠑⠜⠡ ⠏⠗⠕⠃⠇⠑⠍ ⠐⠹ ⠁⠝ ⠑⠭⠏⠇⠕⠗⠁⠰⠝ ⠷ ⠮ ⠉⠕⠍⠏⠇⠑⠭ ⠙⠊⠖⠊⠉⠥⠇⠞⠊⠑⠎ ⠞ ⠔⠙⠊⠧⠊⠙⠥⠁⠇⠎ ⠾ ⠧⠊⠎⠥⠁⠇ ⠊⠍⠏⠁⠊⠗⠰⠞⠎ ⠢⠉⠨⠞⠻ ⠱⠢ ⠞⠗⠽⠬ ⠞⠕ ⠁⠒⠑⠎⠎ ⠠⠃⠗⠇ ⠍⠁⠞⠻⠊⠁⠇⠎⠲ ⠠⠭ ⠍⠑⠹⠕⠙⠊⠉⠁⠇⠇⠽ ⠑⠭⠁⠍⠔⠑⠎ ⠮ ⠔⠎⠥⠖⠊⠉⠊⠢⠞ ⠎⠥⠏⠏⠇⠽ ⠯ ⠑⠭⠏⠢⠎⠊⠧⠑ ⠝⠁⠞⠥⠗⠑ ⠷ ⠠⠃⠗⠇ ⠗⠑⠎⠳⠗⠉⠑⠎⠂ ⠮ ⠇⠬⠥⠊⠌⠊⠉ ⠡⠁⠇⠇⠢⠛⠑⠎ ⠔⠞⠗⠔⠎⠊⠉ ⠞⠕ ⠠⠃⠗⠇ ⠞⠗⠁⠝⠎⠇⠁⠰⠝⠂ ⠮ ⠩⠕⠗⠞⠉⠕⠍⠬⠎ ⠷ ⠒⠧⠢⠰⠝⠁⠇ ⠗⠥⠇⠑⠤⠃⠁⠎⠫ ⠎⠽⠌⠑⠍⠎⠂ ⠯ ⠮ ⠉⠕⠍⠍⠕⠝ ⠊⠎⠎⠥⠑⠎ ⠷ ⠓⠜⠙⠺⠜⠑ ⠁⠋⠿⠙⠁⠃⠊⠇⠰⠽ ⠯ ⠏⠻⠿⠍⠨⠑ ⠔ ⠞⠁⠉⠞⠊⠇⠑ ⠲⠏⠇⠁⠽⠎⠲ ⠠⠮ ⠡⠁⠏⠞⠻ ⠒⠉⠇⠥⠙⠑⠎ ⠃⠽ ⠏⠔⠏⠕⠔⠞⠬ ⠅⠑⠽ ⠛⠁⠏⠎ ⠔ ⠮ ⠉⠕⠍⠃⠔⠁⠰⠝ ⠷ ⠠⠠⠁⠊ ⠾ ⠁⠋⠿⠙⠁⠃⠇⠑ ⠓⠜⠙⠺⠜⠑ ⠎⠕⠇⠥⠰⠝⠎⠂ ⠱ ⠏⠗⠕⠧⠊⠙⠑⠎ ⠮ ⠍⠕⠞⠊⠧⠁⠰⠝ ⠿ ⠮ ⠎⠥⠶⠑⠌⠫ ⠗⠑⠎⠑⠜⠡⠲",
                table_type="English, unified, contracted"
            ),
            10: BrailleReference(
                text_number=10, 
                source_text="10. This research seeks to close the current gaps in Braille accessibility by creating an integrated, low-cost, AI-powered system for translating text to Braille and displaying it tactilely. To realise this main goal, specific objectives have been set, with each one tackling a key aspect of the identified research issues. Corresponding research questions direct the inquiry, guaranteeing a focused and methodical way of addressing these objectives. The objectives and questions follow the SMART criteria (Specific, Measurable, Achievable, Relevant, Time-bound) and a set format to maintain clarity and focus for the research.",
                liblouis_output="⠼⠁⠚⠲ ⠠⠹ ⠗⠑⠎⠑⠜⠡ ⠎⠑⠑⠅⠎ ⠞⠕ ⠉⠇⠕⠎⠑ ⠮ ⠉⠥⠗⠗⠢⠞ ⠛⠁⠏⠎ ⠔ ⠠⠃⠗⠇ ⠁⠒⠑⠎⠎⠊⠃⠊⠇⠰⠽ ⠃⠽ ⠉⠗⠂⠞⠬ ⠁⠝ ⠔⠞⠑⠛⠗⠁⠞⠫⠂ ⠇⠪⠤⠉⠕⠌⠂ ⠠⠠⠁⠊⠤⠏⠪⠻⠫ ⠎⠽⠌⠑⠍ ⠿ ⠞⠗⠁⠝⠎⠇⠁⠞⠬ ⠞⠑⠭⠞ ⠞⠕ ⠠⠃⠗⠇ ⠯ ⠲⠏⠇⠁⠽⠬ ⠭ ⠞⠁⠉⠞⠊⠇⠑⠇⠽⠲ ⠠⠞⠕ ⠗⠂⠇⠊⠎⠑ ⠹ ⠍⠁⠔ ⠛⠕⠁⠇⠂ ⠎⠏⠑⠉⠊⠋⠊⠉ ⠕⠃⠚⠑⠉⠞⠊⠧⠑⠎ ⠓ ⠃⠑⠢ ⠎⠑⠞⠂ ⠾ ⠑⠁⠡ ⠐⠕ ⠞⠁⠉⠅⠇⠬ ⠁ ⠅⠑⠽ ⠁⠎⠏⠑⠉⠞ ⠷ ⠮ ⠊⠙⠢⠞⠊⠋⠊⠫ ⠗⠑⠎⠑⠜⠡ ⠊⠎⠎⠥⠑⠎⠲ ⠠⠉⠕⠗⠗⠑⠎⠏⠕⠝⠙⠬ ⠗⠑⠎⠑⠜⠡ ⠐⠟⠎ ⠙⠊⠗⠑⠉⠞ ⠮ ⠔⠟⠥⠊⠗⠽⠂ ⠛⠥⠜⠁⠝⠞⠑⠑⠬ ⠁ ⠋⠕⠉⠥⠎⠫ ⠯ ⠍⠑⠹⠕⠙⠊⠉⠁⠇ ⠺⠁⠽ ⠷ ⠁⠙⠙⠗⠑⠎⠎⠬ ⠘⠮ ⠕⠃⠚⠑⠉⠞⠊⠧⠑⠎⠲ ⠠⠮ ⠕⠃⠚⠑⠉⠞⠊⠧⠑⠎ ⠯ ⠐⠟⠎ ⠋⠕⠇⠇⠪ ⠮ ⠠⠠⠎⠍⠜⠞ ⠉⠗⠊⠞⠻⠊⠁ ⠐⠣⠠⠎⠏⠑⠉⠊⠋⠊⠉⠂ ⠠⠍⠂⠎⠥⠗⠁⠃⠇⠑⠂ ⠠⠁⠡⠊⠑⠧⠁⠃⠇⠑⠂ ⠠⠗⠑⠇⠑⠧⠁⠝⠞⠂ ⠠⠐⠞⠤⠃⠨⠙⠐⠜ ⠯ ⠁ ⠎⠑⠞ ⠿⠍⠁⠞ ⠞⠕ ⠍⠁⠔⠞⠁⠔ ⠉⠇⠜⠰⠽ ⠯ ⠋⠕⠉⠥⠎ ⠿ ⠮ ⠗⠑⠎⠑⠜⠡⠲",
                table_type="English, unified, contracted"
            ),
            11: BrailleReference(
                text_number=11, 
                source_text="11. This chapter offers a detailed and critical examination of the literature, combining current knowledge on Braille systems, AI-powered translation methods, and tactile display technologies. The review aims to define the current state of the art, pinpoint key developments, and clearly outline the unaddressed gaps that provide the basis for this research project. The discussion moves from a basic understanding of Braille to advanced applications of Artificial Intelligence and hardware innovations, concluding with a thorough summary and the specific identification of research gaps.",
                liblouis_output="⠼⠁⠁⠲ ⠠⠹ ⠡⠁⠏⠞⠻ ⠷⠋⠻⠎ ⠁ ⠙⠑⠞⠁⠊⠇⠫ ⠯ ⠉⠗⠊⠞⠊⠉⠁⠇ ⠑⠭⠁⠍⠔⠁⠰⠝ ⠷ ⠮ ⠇⠊⠞⠻⠁⠞⠥⠗⠑⠂ ⠉⠕⠍⠃⠔⠬ ⠉⠥⠗⠗⠢⠞ ⠅ ⠕⠝ ⠠⠃⠗⠇ ⠎⠽⠌⠑⠍⠎⠂ ⠠⠠⠁⠊⠤⠏⠪⠻⠫ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠍⠑⠹⠕⠙⠎⠂ ⠯ ⠞⠁⠉⠞⠊⠇⠑ ⠲⠏⠇⠁⠽ ⠞⠑⠡⠝⠕⠇⠕⠛⠊⠑⠎⠲ ⠠⠮ ⠗⠑⠧⠊⠑⠺ ⠁⠊⠍⠎ ⠞⠕ ⠙⠑⠋⠔⠑ ⠮ ⠉⠥⠗⠗⠢⠞ ⠌⠁⠞⠑ ⠷ ⠮ ⠜⠞⠂ ⠏⠔⠏⠕⠔⠞ ⠅⠑⠽ ⠙⠑⠧⠑⠇⠕⠏⠰⠞⠎⠂ ⠯ ⠉⠇⠑⠜⠇⠽ ⠳⠞⠇⠔⠑ ⠮ ⠥⠝⠁⠙⠙⠗⠑⠎⠎⠫ ⠛⠁⠏⠎ ⠞ ⠏⠗⠕⠧⠊⠙⠑ ⠮ ⠃⠁⠎⠊⠎ ⠿ ⠹ ⠗⠑⠎⠑⠜⠡ ⠏⠗⠕⠚⠑⠉⠞⠲ ⠠⠮ ⠲⠉⠥⠎⠨⠝ ⠍⠕⠧⠑⠎ ⠋ ⠁ ⠃⠁⠎⠊⠉ ⠐⠥⠌⠯⠬ ⠷ ⠠⠃⠗⠇ ⠞⠕ ⠁⠙⠧⠨⠑⠙ ⠁⠏⠏⠇⠊⠉⠁⠰⠝⠎ ⠷ ⠠⠜⠞⠊⠋⠊⠉⠊⠁⠇ ⠠⠔⠞⠑⠇⠇⠊⠛⠰⠑ ⠯ ⠓⠜⠙⠺⠜⠑ ⠔⠝⠕⠧⠁⠰⠝⠎⠂ ⠒⠉⠇⠥⠙⠬ ⠾ ⠁ ⠹⠕⠗⠳⠣ ⠎⠥⠍⠍⠜⠽ ⠯ ⠮ ⠎⠏⠑⠉⠊⠋⠊⠉ ⠊⠙⠢⠞⠊⠋⠊⠉⠁⠰⠝ ⠷ ⠗⠑⠎⠑⠜⠡ ⠛⠁⠏⠎⠲",
                table_type="English, unified, contracted"
            ),                                                                                                                        
            12: BrailleReference(
                text_number=12,
                source_text="12. This chapter presents the detailed research design and methodology for creating and assessing the low-cost, AI-powered Braille translation and display system. It explains the integrated strategy, which methodically merges software and hardware development within a planned schedule. The chapter outlines the system's operational flow, defines the design and implementation plans for both the software and hardware elements, and lists the strict evaluation criteria to be used.",
                liblouis_output="⠼⠁⠃⠲ ⠠⠹ ⠡⠁⠏⠞⠻ ⠏⠗⠑⠎⠢⠞⠎ ⠮ ⠙⠑⠞⠁⠊⠇⠫ ⠗⠑⠎⠑⠜⠡ ⠙⠑⠎⠊⠛⠝ ⠯ ⠍⠑⠹⠕⠙⠕⠇⠕⠛⠽ ⠿ ⠉⠗⠂⠞⠬ ⠯ ⠁⠎⠎⠑⠎⠎⠬ ⠮ ⠇⠪⠤⠉⠕⠌⠂ ⠠⠠⠁⠊⠤⠏⠪⠻⠫ ⠠⠃⠗⠇ ⠞⠗⠁⠝⠎⠇⠁⠰⠝ ⠯ ⠲⠏⠇⠁⠽ ⠎⠽⠌⠑⠍⠲ ⠠⠭ ⠑⠭⠏⠇⠁⠔⠎ ⠮ ⠔⠞⠑⠛⠗⠁⠞⠫ ⠌⠗⠁⠞⠑⠛⠽⠂ ⠱ ⠍⠑⠹⠕⠙⠊⠉⠁⠇⠇⠽ ⠍⠻⠛⠑⠎ ⠎⠷⠞⠺⠜⠑ ⠯ ⠓⠜⠙⠺⠜⠑ ⠙⠑⠧⠑⠇⠕⠏⠰⠞ ⠾⠔ ⠁ ⠏⠇⠁⠝⠝⠫ ⠎⠡⠫⠥⠇⠑⠲ ⠠⠮ ⠡⠁⠏⠞⠻ ⠳⠞⠇⠔⠑⠎ ⠮ ⠎⠽⠌⠑⠍⠄⠎ ⠕⠏⠻⠁⠰⠝⠁⠇ ⠋⠇⠪⠂ ⠙⠑⠋⠔⠑⠎ ⠮ ⠙⠑⠎⠊⠛⠝ ⠯ ⠊⠍⠏⠇⠑⠰⠞⠁⠰⠝ ⠏⠇⠁⠝⠎ ⠿ ⠃⠕⠹ ⠮ ⠎⠷⠞⠺⠜⠑ ⠯ ⠓⠜⠙⠺⠜⠑ ⠑⠇⠑⠰⠞⠎⠂ ⠯ ⠇⠊⠌⠎ ⠮ ⠌⠗⠊⠉⠞ ⠑⠧⠁⠇⠥⠁⠰⠝ ⠉⠗⠊⠞⠻⠊⠁ ⠞⠕ ⠆ ⠥⠎⠫⠲",
                table_type="English, unified, contracted"
            )
        }
        
        for ref_num, ref_data in sample_refs.items():
            refs[ref_num] = ref_data
            
        return refs
    
    def _init_grade2_contractions(self) -> Dict[str, str]:
        """Initialize Grade 2 Braille contractions for validation"""
        return {
            "the": "⠮",
            "and": "⠯", 
            "for": "⠿",
            "of": "⠷",
            "with": "⠾",
            "to": "⠞⠕",
            "in": "⠔",
            "that": "⠞",
            "ing": "⠬",
            "tion": "⠰⠝",
            "er": "⠻",
            "en": "⠢",
            "st": "⠌",
            "ar": "⠜",
            "ou": "⠳"
        }
    
    def verify_braille(self, generated_braille: str, expected_text: str = None) -> Dict:
        """
        Verify generated Braille against standards
        
        Args:
            generated_braille: System-generated Braille Unicode
            expected_text: Original text (for reference lookup)
            
        Returns:
            Verification report with accuracy metrics
        """
        result = {
            "is_valid_braille": self._is_valid_braille_unicode(generated_braille),
            "contractions_found": self._check_contractions(generated_braille),
            "character_count": len(generated_braille),
            "pattern_analysis": self._analyze_patterns(generated_braille),
            "accuracy_score": 0.0,
            "warnings": [],
            "suggestions": []
        }
        
        # Check for common issues
        if not result["is_valid_braille"]:
            result["warnings"].append("Contains non-Braille Unicode characters")
            
        if result["character_count"] == 0:
            result["warnings"].append("Empty Braille output")
            
        # Calculate accuracy score
        result["accuracy_score"] = self._calculate_accuracy_score(result)
        
        # Add suggestions
        if result["accuracy_score"] < 0.8:
            result["suggestions"].append("Check for proper Grade 2 contractions")
            result["suggestions"].append("Verify punctuation handling")
            
        return result
    
    def _is_valid_braille_unicode(self, text: str) -> bool:
        """Check if text contains only valid Braille Unicode characters"""
        braille_range = range(0x2800, 0x2840)  # Braille Unicode block
        space = ord(' ')
        
        for char in text:
            char_code = ord(char)
            if char_code not in braille_range and char_code != space:
                return False
        return True
    
    def _is_char_valid_braille(self, char: str) -> bool:
        """Check if a single character is valid Braille Unicode"""
        if len(char) != 1:
            return False
        char_code = ord(char)
        braille_range = range(0x2800, 0x2840)  # Braille Unicode block
        space = ord(' ')
        return char_code in braille_range or char_code == space
    
    def _check_contractions(self, braille_text: str) -> List[str]:
        """Identify Grade 2 contractions in Braille text"""
        found_contractions = []
        
        for word, braille in self.grade2_contractions.items():
            if braille in braille_text:
                found_contractions.append(f"{word} → {braille}")
                
        return found_contractions
    
    def _analyze_patterns(self, braille_text: str) -> Dict:
        """Analyze Braille patterns for consistency"""
        return {
            "total_characters": len(braille_text.replace(' ', '')),
            "spaces": braille_text.count(' '),
            "unique_patterns": len(set(braille_text.replace(' ', ''))),
            "has_numbers": '⠼' in braille_text,
            "has_capitals": '⠠' in braille_text
        }
    
    def _calculate_accuracy_score(self, analysis: Dict) -> float:
        """Calculate accuracy score based on analysis"""
        score = 0.0
        
        # Valid Braille Unicode (40%)
        if analysis["is_valid_braille"]:
            score += 0.4
            
        # Has contractions (30%)
        if analysis["contractions_found"]:
            score += 0.3
            
        # Reasonable length (15%)
        if 5 <= analysis["character_count"] <= 1000:
            score += 0.15
            
        # Pattern diversity (15%)
        patterns = analysis["pattern_analysis"]
        if patterns["unique_patterns"] > 3:
            score += 0.15
            
        return min(score, 1.0)
    
    def compare_with_reference(self, generated_braille: str, reference_number: int) -> Dict:
        """Compare generated Braille with reference translation"""
        if reference_number not in self.references:
            return {"error": f"Reference {reference_number} not found"}
            
        ref = self.references[reference_number]
        
        # Simple character-by-character comparison
        generated_clean = generated_braille.replace(' ', '')
        reference_clean = ref.liblouis_output.replace(' ', '')
        
        matches = sum(1 for g, r in zip(generated_clean, reference_clean) if g == r)
        total = max(len(generated_clean), len(reference_clean))
        
        similarity = matches / total if total > 0 else 0.0
        
        return {
            "reference_text": ref.source_text,
            "reference_braille": ref.liblouis_output,
            "generated_braille": generated_braille,
            "similarity_score": similarity,
            "exact_match": generated_braille.strip() == ref.liblouis_output.strip(),
            "table_type": ref.table_type
        }
    
    def quick_verify(self, braille_text: str) -> str:
        """Quick verification with simple pass/fail result"""
        if not braille_text or not braille_text.strip():
            return "⚠️ WARNING: Empty Braille output - no content to verify"
            
        # Try to clean and validate the text first
        try:
            enhanced_text, issues = self.validate_and_enhance_braille(braille_text)
            
            # If enhancement fixed issues, use the enhanced version
            if enhanced_text and enhanced_text.strip():
                braille_text = enhanced_text
            
            if not self._is_valid_braille_unicode(braille_text):
                # Provide more specific feedback about invalid characters
                invalid_chars = [char for char in braille_text if not self._is_char_valid_braille(char)]
                if invalid_chars:
                    unique_invalid = list(set(invalid_chars))[:3]  # Show max 3 examples
                    return f"⚠️ WARNING: Contains invalid chars: {unique_invalid} (auto-cleaned)"
                return "⚠️ WARNING: Invalid Braille format (auto-cleaned)"
            
            contractions = self._check_contractions(braille_text)
            if not contractions:
                return "⚠️ WARNING: No Grade 2 contractions detected"
                
            return "✅ PASS: Valid Grade 2 Braille detected"
            
        except Exception as e:
            # Fallback for any verification errors
            return f"⚠️ WARNING: Verification error - {str(e)[:50]}"
    
    def get_reference_sample(self, number: int = 1) -> Optional[str]:
        """Get a reference Braille sample for testing"""
        if number in self.references:
            return self.references[number].liblouis_output
        return None


def verify_braille_output(braille_text: str, show_details: bool = False):
    """
    Verify Braille output quality and hardware compatibility
    
    Args:
        braille_text: Braille Unicode string to verify
        show_details: Show detailed analysis
    """
    verifier = BrailleVerifier()
    
    # Enhanced verification
    enhanced_text, issues = verifier.validate_and_enhance_braille(braille_text)
    
    print(f"Original: {repr(braille_text)}")
    print(f"Enhanced: {repr(enhanced_text)}")
    
    if issues:
        print(f"\n⚠️  Issues Found ({len(issues)}):")
        for i, issue in enumerate(issues[:5], 1):  # Show first 5 issues
            print(f"  {i}. {issue}")
        if len(issues) > 5:
            print(f"  ... and {len(issues) - 5} more")
    else:
        print("✅ Braille text is valid and hardware-compatible")
    
    if show_details:
        hardware_safe = verifier.get_hardware_safe_braille(braille_text)
        dot_patterns = verifier.convert_to_dot_patterns(braille_text)
        
        print(f"\n📊 Analysis:")
        print(f"  Original Length: {len(braille_text)} chars")
        print(f"  Enhanced Length: {len(enhanced_text)} chars")
        print(f"  Hardware-Safe Length: {len(hardware_safe)} chars")
        print(f"  Dot Patterns Generated: {len(dot_patterns)}")
        
        print(f"\n🔧 Hardware-Safe Output:")
        print(f"  Text: {repr(hardware_safe)}")
        
        if dot_patterns:
            print(f"  First 3 Dot Patterns:")
            for i, pattern in enumerate(dot_patterns[:3], 1):
                print(f"    Pattern {i}: {pattern}")


def main():
    """Test enhanced Braille verification functionality"""
    print("🔍 Enhanced Braille Verifier - Hardware Compatibility Test")
    print("=" * 60)
    
    # Test cases with various issues
    test_cases = [
        {
            'name': 'Valid Grade 2 Braille',
            'text': '⠠⠁ ⠎⠊⠍⠏⠇⠑ ⠞⠑⠭⠞ ⠑⠭⠁⠍⠏⠇⠑ ⠾ ⠮ ⠎⠽⠎⠞⠑⠍'
        },
        {
            'name': 'Braille with Invalid Symbols', 
            'text': '⠠⠁ □ ⠞⠑⠭⠞ ⠾ ⠊⠝⠧⠁⠇⠊⠙ ▢ ⠉⠓⠁⠗⠎ ★ ⚠ ○'
        },
        {
            'name': 'Mixed Content with Punctuation',
            'text': '⠠⠮ ⠎⠽⠎⠞⠑⠍, ⠥⠎⠑⠎ "⠠⠥⠝⠊⠋⠊⠑⠙ ⠠⠑⠝⠛⠇⠊⠩" - ⠃⠗⠁⠊⠇⠇⠑!'
        },
        {
            'name': 'Empty Text',
            'text': ''
        },
        {
            'name': 'Long Text for Truncation Test',
            'text': '⠠⠁' * 60  # 60 characters to test truncation
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 Test Case {i}: {test_case['name']}")
        print("-" * 40)
        verify_braille_output(test_case['text'], show_details=True)
        
        if i < len(test_cases):
            print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
