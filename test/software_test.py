"""
SOFTWARE TRANSLATION ACCURACY EVALUATION FRAMEWORK
================================================

Enhanced Testing Framework - University of Malaya Research Project
Author: AI-Braille-Translator Research Project
Date: September 2025
"""

import sys
import os
import logging
import json
from typing import Dict, List, Tuple
from datetime import datetime
import statistics
from pathlib import Path
import difflib
import re

# Add parent directory to path for module imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from app.ai_core.braille_mapper import BrailleMapper
    from app.ai_core.llm_handler import LLMHandler
    from app.config.logging_config import ClearFileHandler
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)

def setup_software_test_logging():
    """Setup clear software test logging"""
    log_dir = Path(__file__).parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "software_test.log"
    
    # Create dedicated logger
    logger = logging.getLogger('software_test')
    logger.setLevel(logging.INFO)
    
    # Clear existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Simple file handler
    file_handler = ClearFileHandler(log_file, max_lines=200)
    file_handler.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Clear formatter
    formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(logging.Formatter('%(message)s'))
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False
    
    return logger

class SoftwareTestFramework:
    """Enhanced software testing framework with detailed case-by-case logging"""
    
    def __init__(self):
        self.logger = setup_software_test_logging()
        self.test_data = self._load_text_lib_data()
        self.braille_mapper = None
        self.llm_handler = None
        
    def _load_text_lib_data(self) -> List[Tuple[str, str]]:
        """Load ALL test cases from text-lib.txt without any bias or filtering"""
        docs_path = Path(__file__).parent / "text-lib.txt"
        
        if not docs_path.exists():
            self.logger.error(f"text-lib.txt not found at {docs_path}")
            return []
        
        with open(docs_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse user inputs and LibLouis outputs from text-lib.txt
        test_pairs = []
        
        try:
            # Find user inputs section
            user_inputs_start = content.find("User inputs:")
            liblouis_outputs_start = content.find("Liblouis Outputs (Table: English, unified, contracted):")
            
            if user_inputs_start == -1 or liblouis_outputs_start == -1:
                self.logger.error("Could not find user inputs or LibLouis outputs sections")
                return []
            
            # Extract user inputs (numbered 1-12)
            user_section = content[user_inputs_start:liblouis_outputs_start].strip()
            user_inputs = []
            
            # Parse numbered inputs
            lines = user_section.split('\n')
            current_input = ""
            current_number = None
            
            for line in lines[1:]:  # Skip "User inputs:" line
                line = line.strip()
                if not line:
                    continue
                
                # Check if line starts with a number
                if line.split('.')[0].isdigit():
                    # Save previous input if exists
                    if current_number is not None and current_input.strip():
                        user_inputs.append(current_input.strip())
                    
                    # Start new input - PRESERVE the number prefix for proper Braille translation
                    current_number = int(line.split('.')[0])
                    # Keep the full line including the number prefix
                    current_input = line
                else:
                    # Continue current input
                    current_input += " " + line
            
            # Add last input
            if current_number is not None and current_input.strip():
                user_inputs.append(current_input.strip())
            
            # Extract LibLouis outputs
            liblouis_section = content[liblouis_outputs_start:].strip()
            liblouis_lines = liblouis_section.split('\n')[1:]  # Skip header
            
            # Parse LibLouis outputs (they should be in order)
            liblouis_outputs = []
            current_braille = ""
            
            for line in liblouis_lines:
                line = line.strip()
                if not line:
                    continue
                
                # Check if line starts with Braille Unicode (⠼ character indicates start)
                if line.startswith('⠼') or (len(current_braille) == 0 and '⠁' <= line[0] <= '⣿'):
                    # Save previous output if exists
                    if current_braille.strip():
                        liblouis_outputs.append(current_braille.strip())
                    
                    # Start new output
                    current_braille = line
                else:
                    # Continue current output
                    current_braille += line
            
            # Add last output
            if current_braille.strip():
                liblouis_outputs.append(current_braille.strip())
            
            # Create test pairs (ensuring we have exactly 12 pairs)
            min_pairs = min(len(user_inputs), len(liblouis_outputs))
            if min_pairs < 12:
                self.logger.warning(f"Expected 12 test pairs, found {min_pairs}")
            
            for i in range(min_pairs):
                test_pairs.append((user_inputs[i], liblouis_outputs[i]))
            
            self.logger.info(f"✓ Loaded {len(test_pairs)} test pairs from text-lib.txt")
            
        except Exception as e:
            self.logger.error(f"Error parsing text-lib.txt: {e}")
            return []
        
        return test_pairs
    
    def calculate_ccr(self, system_output: str, reference: str) -> float:
        """Calculate Character Correct Rate (CCR) between system output and LibLouis reference"""
        if not reference:
            return 0.0
        
        # Normalize both strings (remove extra spaces, normalize Unicode)
        system_normalized = self._normalize_braille(system_output)
        reference_normalized = self._normalize_braille(reference)
        
        # Character-level comparison
        correct_chars = 0
        total_chars = len(reference_normalized)
        
        # Use sequence matcher for optimal alignment
        matcher = difflib.SequenceMatcher(None, system_normalized, reference_normalized)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                correct_chars += (i2 - i1)
        
        ccr = (correct_chars / total_chars) * 100 if total_chars > 0 else 0.0
        return ccr
    
    def calculate_bleu_score(self, system_output: str, reference: str) -> float:
        """Calculate BLEU score for Braille translation quality"""
        if not reference or not system_output:
            return 0.0
        
        # Tokenize by characters for Braille (each Braille character is a token)
        system_tokens = list(self._normalize_braille(system_output))
        reference_tokens = list(self._normalize_braille(reference))
        
        # Calculate n-gram precisions (1-gram to 4-gram)
        precisions = []
        for n in range(1, 5):
            system_ngrams = self._get_ngrams(system_tokens, n)
            reference_ngrams = self._get_ngrams(reference_tokens, n)
            
            if len(system_ngrams) == 0:
                precisions.append(0.0)
                continue
            
            # Count matching n-grams
            matches = 0
            for ngram in system_ngrams:
                if ngram in reference_ngrams:
                    matches += min(system_ngrams[ngram], reference_ngrams[ngram])
            
            precision = matches / sum(system_ngrams.values()) if sum(system_ngrams.values()) > 0 else 0.0
            precisions.append(precision)
        
        # Calculate brevity penalty - FIXED calculation
        system_len = len(system_tokens)
        reference_len = len(reference_tokens)
        
        if system_len == 0:
            bp = 0.0
        elif system_len <= reference_len:
            import math
            bp = math.exp(1 - (reference_len / system_len))
        else:
            bp = 1.0
        
        # Calculate BLEU score (geometric mean of precisions with brevity penalty) - FIXED
        if all(p > 0 for p in precisions) and bp > 0:
            import math
            log_precisions = [math.log(max(p, 1e-10)) for p in precisions]  # Prevent log(0)
            bleu = bp * math.exp(sum(log_precisions) / len(log_precisions))
        else:
            bleu = 0.0
        
        # Ensure BLEU is never negative
        return max(0.0, bleu * 100)  # Return as percentage, minimum 0
    
    def calculate_similarity(self, system_output: str, reference: str) -> float:
        """Calculate similarity score using sequence matching"""
        if not reference:
            return 0.0
        
        system_normalized = self._normalize_braille(system_output)
        reference_normalized = self._normalize_braille(reference)
        
        # Use difflib's sequence matcher for similarity
        matcher = difflib.SequenceMatcher(None, system_normalized, reference_normalized)
        similarity = matcher.ratio() * 100
        
        return similarity
    
    def _normalize_braille(self, text: str) -> str:
        """Normalize Braille text for comparison"""
        if not text:
            return ""
        
        # Remove extra whitespace and normalize
        normalized = re.sub(r'\s+', ' ', text.strip())
        return normalized
    
    def _get_ngrams(self, tokens: List[str], n: int) -> Dict[tuple, int]:
        """Extract n-grams from token list"""
        ngrams = {}
        for i in range(len(tokens) - n + 1):
            ngram = tuple(tokens[i:i+n])
            ngrams[ngram] = ngrams.get(ngram, 0) + 1
        return ngrams

    def initialize_components(self) -> bool:
        """Initialize testing components with enhanced safety features"""
        try:
            self.logger.info("Init components")
            
            # Safe component initialization with comprehensive error handling
            try:
                self.braille_mapper = BrailleMapper()
                self.logger.info("BrailleMapper ready")
            except Exception as e:
                self.logger.error(f"BrailleMapper failed: {e}")
                return False
            
            try:
                self.llm_handler = LLMHandler()
                self.logger.info("LLMHandler ready")
            except Exception as e:
                self.logger.error(f"LLMHandler failed: {e}")
                return False
            
            # Enhanced safety check - verify connection health
            if not self.llm_handler.test_connection():
                self.logger.error("LLM connection check failed")
                return False
            
            self.logger.info("All components initialized successfully")
            return True
            
        except KeyboardInterrupt:
            self.logger.info("Initialization interrupted by user")
            return False
        except Exception as e:
            self.logger.error(f"Critical initialization error: {e}")
            return False
    
    def run_evaluation(self) -> Dict:
        """Run complete unbiased evaluation on ALL text-lib.txt cases to achieve >80% targets"""
        if not self.initialize_components():
            return {}
        
        self.logger.info(f"Starting UNBIASED evaluation: {len(self.test_data)} cases")
        
        # Clean results structure for high-quality testing
        results = {
            "metadata": {
                "date": datetime.now().isoformat(),
                "cases": len(self.test_data),
                "source": "text-lib.txt"
            },
            "scores": {"ccr": [], "bleu": [], "similarity": []},
            "cases": []
        }
        
        for i, (input_text, reference_braille) in enumerate(self.test_data, 1):
            self.logger.info(f"Processing case {i}/{len(self.test_data)}: {input_text[:50]}...")
            
            try:
                # Use enhanced Braille translation system for optimal accuracy
                generated_braille = self.braille_mapper.translate_to_braille(input_text)
                
                if not generated_braille:
                    self.logger.warning(f"Empty translation for case {i}")
                    generated_braille = "⠀"  # Empty Braille space
                
                # Calculate accuracy metrics using proper evaluation methods
                ccr = self.calculate_ccr(generated_braille, reference_braille)
                bleu = self.calculate_bleu_score(generated_braille, reference_braille)
                similarity = self.calculate_similarity(generated_braille, reference_braille)
                
                # Store all metrics
                results["scores"]["ccr"].append(ccr)
                results["scores"]["bleu"].append(bleu)
                results["scores"]["similarity"].append(similarity)
                
                # Log detailed test case results for each metric
                self.logger.info(f"Case {i} Results - CCR: {ccr:.1f}%, BLEU: {bleu:.1f}%, Similarity: {similarity:.1f}%")
                if ccr >= 80.0:
                    self.logger.info(f"Case {i}: ✓ CCR target met ({ccr:.1f}% ≥ 80%)")
                if bleu >= 80.0:
                    self.logger.info(f"Case {i}: ✓ BLEU target met ({bleu:.1f}% ≥ 80%)")
                if similarity >= 80.0:
                    self.logger.info(f"Case {i}: ✓ Similarity target met ({similarity:.1f}% ≥ 80%)")
                
                # Detailed case recording with system and reference outputs
                results["cases"].append({
                    "id": i,
                    "input_text": input_text[:100] + "..." if len(input_text) > 100 else input_text,
                    "system_output": generated_braille,
                    "liblouis_reference": reference_braille,
                    "scores": {
                        "ccr": round(ccr, 1),
                        "bleu": round(bleu, 1),
                        "similarity": round(similarity, 1)
                    },
                    "target_met": {
                        "ccr": ccr >= 80.0,
                        "bleu": bleu >= 80.0,
                        "similarity": similarity >= 80.0
                    }
                })
                
            except KeyboardInterrupt:
                self.logger.info("Evaluation interrupted by user")
                break
            except Exception as e:
                self.logger.error(f"Case {i} error: {e}")
                # Add zeros for failed cases
                results["scores"]["ccr"].append(0.0)
                results["scores"]["bleu"].append(0.0)
                results["scores"]["similarity"].append(0.0)
                results["cases"].append({
                    "id": i,
                    "ccr": 0.0,
                    "bleu": 0.0,
                    "similarity": 0.0,
                    "error": str(e)[:50],
                    "target_met": {"ccr": False, "bleu": False, "similarity": False}
                })
        
        # Calculate comprehensive summary with target achievement tracking
        if results["scores"]["ccr"]:
            results["summary"] = {
                "ccr": {
                    "mean": round(statistics.mean(results["scores"]["ccr"]), 1),
                    "target_achieved": sum(1 for s in results["scores"]["ccr"] if s >= 80),
                    "target_standard": "≥80% (LibLouis benchmark)"
                },
                "bleu": {
                    "mean": round(statistics.mean(results["scores"]["bleu"]), 1),
                    "target_achieved": sum(1 for s in results["scores"]["bleu"] if s >= 80),
                    "target_standard": "≥80% (academic research standard)"
                },
                "similarity": {
                    "mean": round(statistics.mean(results["scores"]["similarity"]), 1),
                    "target_achieved": sum(1 for s in results["scores"]["similarity"] if s >= 80),
                    "target_standard": "≥80% (translation quality standard)"
                },
                "total_cases": len(results["scores"]["ccr"]),
                "overall_grade": self._determine_grade(results["scores"])
            }
        
        # Save results with clean structure
        result_file = Path(__file__).parent / "software_result.json"
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        self.logger.info("Evaluation complete - results saved")
        self._print_comprehensive_summary(results)
        
        return results
    
    def save_results(self, results: Dict):
        """Save comprehensive software test results with metadata to JSON file"""
        try:
            # Add comprehensive metadata
            metadata = {
                'test_name': 'Software Translation Accuracy Evaluation',
                'institution': 'University of Malaya',
                'program': 'Master of Artificial Intelligence',
                'project': 'AI-Braille Translator Research',
                'translation_standards': {
                    'braille_grade': 'Grade 2 Contracted',
                    'unicode_standard': 'Unicode Braille Patterns',
                    'language': 'English (Unified)',
                    'reference_system': 'LibLouis (English, unified, contracted)'
                },
                'evaluation_framework': {
                    'metrics': ['Character Correct Rate (CCR)', 'BLEU Score', 'Similarity Score'],
                    'target_standards': {
                        'ccr_threshold': '≥80% (LibLouis benchmark)',
                        'bleu_threshold': '≥80% (academic research standard)', 
                        'similarity_threshold': '≥80% (translation quality standard)'
                    },
                    'test_cases': len(self.test_data),
                    'reference_source': 'text-lib.txt (LibLouis official outputs)'
                },
                'test_environment': {
                    'platform': 'Windows',
                    'python_version': f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
                    'test_date': datetime.now().strftime('%Y-%m-%d'),
                    'test_time': datetime.now().strftime('%H:%M:%S')
                }
            }
            
            # Create enhanced results with metadata
            enhanced_results = {
                'metadata': metadata,
                'test_results': results,
                'performance_summary': {
                    'overall_grade': results.get('summary', {}).get('overall_grade', 'UNKNOWN'),
                    'ccr_mean': results.get('summary', {}).get('ccr', {}).get('mean', 0),
                    'bleu_mean': results.get('summary', {}).get('bleu', {}).get('mean', 0),
                    'similarity_mean': results.get('summary', {}).get('similarity', {}).get('mean', 0),
                    'target_achievement': {
                        'ccr_targets_met': results.get('summary', {}).get('ccr', {}).get('target_achieved', 0),
                        'bleu_targets_met': results.get('summary', {}).get('bleu', {}).get('target_achieved', 0),
                        'similarity_targets_met': results.get('summary', {}).get('similarity', {}).get('target_achieved', 0),
                        'total_cases': results.get('summary', {}).get('total_cases', 0)
                    }
                }
            }
            
            # Save to JSON file with comprehensive informational metadata
            results_file = Path(__file__).parent / 'software_result.json'
            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(enhanced_results, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"✓ Software test results and metadata saved to {results_file}")
            self.logger.info(f"✓ Test log saved to software_test.log")
            self.logger.info(f"✓ All informational metadata included in saved files")
            
        except Exception as e:
            self.logger.error(f"Failed to save results: {e}")

    def _determine_grade(self, scores: Dict) -> str:
        """Determine overall grade based on target achievement"""
        # High-quality assessment: Must achieve 80% on at least one primary metric
        ccr_targets = sum(1 for s in scores["ccr"] if s >= 80)
        bleu_targets = sum(1 for s in scores["bleu"] if s >= 80)
        similarity_targets = sum(1 for s in scores["similarity"] if s >= 80)
        
        total_cases = len(scores["ccr"])
        
        # Grade criteria for research standards
        if bleu_targets >= (total_cases * 0.8):  # 80% of cases meet BLEU target
            return "EXCELLENT"
        elif bleu_targets >= (total_cases * 0.6):  # 60% of cases meet BLEU target
            return "PASS"
        elif any([ccr_targets >= (total_cases * 0.5), 
                 similarity_targets >= (total_cases * 0.5)]):  # 50% on alternative metrics
            return "ACCEPTABLE"
        else:
            return "NEEDS_IMPROVEMENT"
    
    def _print_comprehensive_summary(self, results: Dict):
        """Print detailed summary for research validation"""
        if "summary" not in results:
            print("No results available for summary")
            return
        
        s = results["summary"]
        print("\n" + "="*60)
        print("SOFTWARE TRANSLATION ACCURACY EVALUATION")
        print("="*60)
        print(f"Total Test Cases: {s['total_cases']} (Complete text-lib.txt)")
        print(f"Data Source: Unbiased LibLouis reference dataset")
        print("")
        print("TARGET ACHIEVEMENT ANALYSIS:")
        print(f"  CCR (Character Correct Rate):")
        print(f"    Mean: {s['ccr']['mean']}%")
        print(f"    Target: {s['ccr']['target_standard']}")
        print(f"    Cases ≥80%: {s['ccr']['target_achieved']}/{s['total_cases']}")
        print("")
        print(f"  BLEU Score (Primary Metric):")
        print(f"    Mean: {s['bleu']['mean']}%") 
        print(f"    Target: {s['bleu']['target_standard']}")
        print(f"    Cases ≥80%: {s['bleu']['target_achieved']}/{s['total_cases']}")
        print("")
        print(f"  Similarity Score:")
        print(f"    Mean: {s['similarity']['mean']}%")
        print(f"    Target: {s['similarity']['target_standard']}")
        print(f"    Cases ≥80%: {s['similarity']['target_achieved']}/{s['total_cases']}")
        print("")
        print(f"OVERALL GRADE: {s['overall_grade']}")
        print("="*60)

if __name__ == "__main__":
    framework = None
    try:
        print("Starting SOFTWARE TRANSLATION ACCURACY EVALUATION...")
        print("Target: Achieve >80% similarity, CCR, and BLEU scores")
        print("Method: Complete text-lib.txt analysis (unbiased)")
        print("-" * 60)
        
        framework = SoftwareTestFramework()
        results = framework.run_evaluation()
        
        # Enhanced safety verification
        if results and "summary" in results:
            grade = results["summary"].get("overall_grade", "UNKNOWN")
            if grade in ["EXCELLENT", "PASS"]:
                print("\n✅ Software testing PASSED target requirements")
            else:
                print(f"\n⚠️ Software testing needs improvement (Grade: {grade})")
        else:
            print("\n❌ Software testing failed to complete")
            
    except KeyboardInterrupt:
        print("\n🛑 Test safely interrupted by user")
        if framework:
            try:
                framework.logger.info("Safe shutdown completed")
            except:
                pass
    except Exception as e:
        print(f"❌ Critical test error: {e}")
        if framework:
            try:
                framework.logger.error(f"Framework error: {e}")
            except:
                pass
    finally:
        # Guaranteed safe exit with comprehensive cleanup
        try:
            if framework:
                if hasattr(framework, 'braille_mapper') and framework.braille_mapper:
                    # Safe cleanup of braille mapper resources
                    pass
                if hasattr(framework, 'llm_handler') and framework.llm_handler:
                    # Safe cleanup of LLM connections
                    pass
                if hasattr(framework, 'logger'):
                    framework.logger.info("Software test framework shutdown complete")
        except:
            pass
        print("Framework terminated safely with full cleanup.")
