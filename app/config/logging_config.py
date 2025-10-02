"""
Clear & Concise Logging Configuration
Optimized for AI-Braille-Translator research project
Provides essential information without verbosity
"""
import logging
import sys
from pathlib import Path
import os


class ClearFileHandler(logging.FileHandler):
    """File handler with automatic line rotation for clarity"""
    
    def __init__(self, filename, max_lines=200, mode='a', encoding='utf-8'):
        self.max_lines = max_lines
        super().__init__(filename, mode, encoding)
        
    def emit(self, record):
        super().emit(record)
        self._rotate_if_needed()
        
    def _rotate_if_needed(self):
        """Keep only most recent entries for clarity"""
        try:
            if os.path.exists(self.baseFilename):
                with open(self.baseFilename, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                if len(lines) > self.max_lines:
                    recent_lines = lines[-self.max_lines:]
                    with open(self.baseFilename, 'w', encoding='utf-8') as f:
                        f.writelines(recent_lines)
        except Exception:
            pass


class ClearFilter(logging.Filter):
    """Filter for essential logging only"""
    
    def __init__(self):
        super().__init__()
        self.seen_messages = {}
        self.max_repeats = 2
        
    def filter(self, record):
        # Block debug/verbose messages
        if record.levelno < logging.INFO:
            return False
            
        # Allow all ERROR and CRITICAL messages
        if record.levelno >= logging.ERROR:
            return True
            
        message = record.getMessage().lower()
        
        # Allow main application messages
        if 'main_window' in record.name or 'speechhandler' in record.name or '__main__' in record.name:
            return True
            
        # Block only very repetitive patterns
        skip_patterns = [
            'polling', 'heartbeat', 'idle',
            'qt', 'qml', 'theme', 'style', 'palette', 'event',
            'timer', 'signal', 'slot', 'widget', 'paint'
        ]
        
        if any(pattern in message for pattern in skip_patterns):
            return False
            
        # Allow most other messages
        return True


def setup_clear_logging():
    """Setup clear, concise logging system"""
    
    # Create logs directory
    log_dir = Path(__file__).parent.parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)

    # Clear existing handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create filter
    clear_filter = ClearFilter()
    
    # File handler - essential messages only
    log_file = log_dir / "system.log"
    file_handler = ClearFileHandler(str(log_file), max_lines=200)
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%H:%M:%S'
    ))
    file_handler.addFilter(clear_filter)
    
    # Console handler - errors only
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.ERROR)
    console_handler.setFormatter(logging.Formatter('%(levelname)s: %(message)s'))
    
    # Configure root logger
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    return logging.getLogger(__name__)


# Module-specific loggers
def get_module_logger(module_name: str) -> logging.Logger:
    """Get a clear, concise logger for a specific module"""
    logger = logging.getLogger(module_name)
    logger.setLevel(logging.INFO)
    return logger


# Compatibility functions for existing code
def reduce_log_spam():
    """Compatibility function - logging spam is already reduced by ClearFilter"""
    pass


def limit_log_file_size():
    """Compatibility function - file size is already limited by ClearFileHandler"""
    pass


def configure_logging():
    """Compatibility function - delegates to setup_clear_logging"""
    return setup_clear_logging()
