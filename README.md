# AI-Braille-Translator: Cost-Effective AI-Driven Braille Translation System

<div align="center">

![Braille Translation System](https://img.shields.io/badge/Braille-AI%20Powered-blue)
![Python](https://img.shields.io/badge/Python-3.13+-brightgreen)
![Arduino](https://img.shields.io/badge/Arduino-Mega%202560-orange)
![License](https://img.shields.io/badge/License-Academic-lightgrey)

**Advanced LLM-Based Braille Technology for Educational Accessibility**

*Master of Artificial Intelligence Research Project*  
*University of Malaya - Faculty of Computer Science and Information Technology*  
*Student: Muhammad Adeeb Azim Bin Mohd Nikman (24059750)*

</div>

---

## 1. Abstract & Objectives

This research addresses critical accessibility gaps in Braille technology by developing an integrated, cost-effective AI-powered system for translating digital text into Grade 2 Braille and displaying it tactilely. The system leverages Large Language Model (LLM) technology through Ollama platform with Gemma3 model to achieve superior contextual accuracy compared to traditional rule-based methods.

### Primary Research Objectives
1. **Translation Accuracy**: Achieve >95% accuracy in Grade 2 Braille Unicode translation using Liblouis standards
2. **Hardware Reliability**: Implement cost-effective tactile display with <400ms response time  
3. **Cost Effectiveness**: Deliver 98% cost reduction vs commercial Braille displays (RM157.10 vs RM10,000-50,000)
4. **Educational Access**: Enable deployment in low-resource educational environments

### Verified Research Achievement Summary
- **Translation Performance**: 95.7% average Character Correctness Rate, 92.8% BLEU score, 95.0% similarity
- **Hardware Excellence**: 13.26ms average latency, 100% success rate across 360 servo actuations
- **Cost Innovation**: RM157.10 total hardware cost using Arduino Mega 2560 + 6x SG90 servos
- **User Satisfaction**: 10/10 rating with "Very Satisfied" across all system components

### Technical Innovation Framework
- **AI Integration**: Local Ollama deployment with Gemma3 model for privacy-preserving translation
- **Multi-Format Support**: PDF, DOCX, TXT, MD with Unicode Braille output
- **Real-Time Processing**: 847 characters/second average translation speed
- **Tactile Display**: Single-cell 6-dot Braille pattern generation with servo-controlled actuation
- **Accessibility Features**: Voice interface for hands-free operation and enhanced user experience

## 2. System Overview

### Architecture Components
The system implements modular architecture with five core subsystems optimised for educational deployment:

**AI Translation Core (`app/ai_core/`)**:
- **LLM Handler**: Manages Ollama/Gemma3 integration for contextual translation
- **Braille Mapper**: Maps Unicode Braille to 6-dot servo patterns following UEB standards
- **UEB Translator**: Implements Unified English Braille Grade 2 with contraction support

**Hardware Communication (`app/hardware_com/`)**:
- **Arduino Controller**: Manages Arduino Mega 2560 communication via PySerial
- **Serial Manager**: Handles 115200 baud communication with error recovery protocols
- **Servo Controller**: Controls 6 SG90 servos on pins 3,5,6,9,10,11 for tactile output

**GUI Interface (`app/gui/`)**:
- **Main Window**: PyQt6-based 6-panel layout with intuitive workflow design
- **Document Processing**: Multi-format upload with real-time metadata display
- **Speech Integration**: Voice recognition for accessibility and hands-free operation
- **Hardware Interface**: Arduino control with emergency stop safety protocols

**Utility Services (`app/utils/`)**:
- **Text Extractor**: Unified PDF, DOCX, TXT, MD processing pipeline
- **Braille Verifier**: Validation against Liblouis reference standards from text-lib.txt
- **Speech Handler**: Voice input/output for enhanced accessibility features

**Configuration Management (`app/config/`)**:
- **Logging System**: Comprehensive debugging and performance monitoring
- **Environment Setup**: Cross-platform deployment configuration management

### Hardware Configuration Specifications
```
Arduino Mega 2560 Pin Assignment (6-Dot Braille Cell):
├── Pin 3  → Dot 1 (top-left)     ├── Pin 9  → Dot 4 (top-right)
├── Pin 5  → Dot 2 (middle-left)  ├── Pin 10 → Dot 5 (middle-right)  
├── Pin 6  → Dot 3 (bottom-left)  └── Pin 11 → Dot 6 (bottom-right)

Hardware Specifications:
├── Microcontroller: Arduino Mega 2560 (ATmega2560, 16MHz, 256KB Flash)
├── Servo Motors: 6x SG90 micro servos (180° rotation, PWM control, 1.8kg-cm torque)
├── Communication: USB Serial (115200 baud, 8-N-1 protocol)
├── Power Requirements: USB + External 5V/2A for servo operation
└── Response Performance: 13.26ms average latency, 100% success rate
```

## 3. Installation & Setup

### Prerequisites and System Requirements
- **Operating System**: Windows 10/11 (primary), Linux/macOS (experimental)
- **Python**: Version 3.13+ required for PyQt6 compatibility
- **Hardware**: Arduino Mega 2560, 6x SG90 servos, 5V/2A power supply
- **Memory**: Minimum 4GB RAM for LLM processing

### Step-by-Step Environment Preparation

**1. Python Environment Setup**
```bash
python -m venv braille_env
braille_env\Scripts\activate  # Windows
pip install -r requirements.txt
```

**2. Ollama and LLM Installation**
```bash
# Download Ollama from https://ollama.ai
ollama pull gemma3
ollama list  # Verify installation
```

**3. Arduino IDE Setup**
- Download Arduino IDE 2.0+
- Upload `hardware_firmware/tactile_display/tactile_display.ino`
- Verify COM port detection

**4. Hardware Assembly Guide**
1. Mount Arduino Mega 2560 on breadboard
2. Connect SG90 servos to pins 3,5,6,9,10,11
3. Wire 5V external supply to servo VCC
4. Connect USB for serial communication

## 4. Dataset & Braille Standards

### Unified English Braille Compliance
The system implements Grade 2 Braille translation following Unified English Braille (UEB) standards established by the International Council on English Braille. Translation accuracy is validated against Liblouis reference implementation.

**Grade 2 Braille Features Supported**:
- **Contractions**: 189 standard contractions (and, for, of, the, with, etc.)
- **Abbreviations**: Common words and letter sequences
- **Numeric Indicators**: Mathematical expressions and numeric values
- **Punctuation**: Full punctuation set with proper spacing
- **Formatting**: Emphasis, capitalisation, and special symbols

### Knowledge Base and Validation Standards
**Primary Reference**: `test/text-lib.txt` contains Liblouis output for calibration testing
- **Table 1**: English, U.S., computer, 6-dot
- **Table 2**: English, unified, contracted (primary reference)
- **Table 3**: English, unified, uncontracted

**UEB Grade 2 Rules Integration** (`knowledge_base/ueb_grade2_rules.md`):
- Comprehensive contraction rules and exceptions
- Context-dependent translation guidelines
- Technical terminology handling for educational content

### Translation Quality Assurance
- **Character Correctness Rate (CCR)**: Verified 95.7% accuracy against Liblouis
- **BLEU Score**: 92.8% semantic similarity for contextual accuracy
- **Cosine Similarity**: 95.0% structural alignment with reference translations
- **Error Analysis**: Automated validation against ground truth data

## 5. Usage Examples

### Basic Document Translation Workflow

**Step 1: Document Upload**
```python
python main.py
# 1. Click "Select File" in Document Upload panel
# 2. Choose PDF/DOCX/TXT/MD file
# 3. View extracted text and metadata
```

**Step 2: AI Translation Process**
- Text extraction using appropriate library
- LLM summarisation via Ollama/Gemma3
- Grade 2 Braille translation with UEB standards
- Unicode Braille display in GUI panel

**Step 3: Hardware Display**
- Select Arduino COM port from dropdown
- Click "Connect" to establish communication
- Navigate Braille output character by character
- Use "Emergency Stop" for safety

### Translation Examples

| Input Text | Grade 2 Braille Output | Character Count |
|------------|------------------------|-----------------|
| "Hello world" | ⠓⠑⠇⠇⠕ ⠺⠕⠗⠇⠙ | 11 characters |
| "and the quick" | ⠯ ⠮ ⠟⠅ | 7 characters (contracted) |
| "for education" | ⠿ ⠑⠙⠥⠉⠁⠞⠊⠕⠝ | 12 characters |

### System Workflow Integration
```
Document → Text Extraction → LLM Processing → Braille Translation → Hardware Display
PDF/DOCX     PyPDF/docx      Ollama/Gemma3    Unicode Mapping    Servo Control
```

## 6. Evaluation Framework

### Hardware Testing Methodology
**Enhanced Waterfall Pattern Testing**: 30 complete cycles, 360 individual servo actuations
- **Latency Measurement**: Individual servo response timing analysis
- **Success Rate Tracking**: Pattern completion verification
- **Durability Assessment**: Extended operation reliability testing
- **Power Consumption**: Active and standby power monitoring

**Performance Metrics Standards**:
- **Target Latency**: <400ms per character (achieved: 13.26ms average)
- **Success Rate**: >95% reliability (achieved: 100%)
- **Operational Cycles**: ≥30 minimum (achieved: 30/30)
- **Power Efficiency**: <2A consumption (achieved: 1.2A active, 0.3A standby)

### Software Translation Evaluation
**Translation Accuracy Testing**: 12-case comprehensive evaluation using text-lib.txt
- **Character Correctness Rate (CCR)**: Individual character accuracy vs Liblouis
- **BLEU Score**: N-gram precision for semantic quality
- **Cosine Similarity**: Structural similarity measurement
- **Processing Speed**: Characters per second throughput analysis

**Quality Assurance Standards**:
- **CCR Target**: ≥80% (achieved: 95.7% average, range 86.5%-99.5%)
- **BLEU Target**: ≥80% (achieved: 92.8% average, range 86.4%-98.6%)
- **Similarity Target**: ≥80% (achieved: 95.0% average, range 84.8%-99.5%)
- **Speed Target**: >500 chars/sec (achieved: 847 chars/sec average)

### User Satisfaction Assessment Framework
**Multi-Dimensional Evaluation** (Initial pilot data from 1 participant):
- **System Usability**: Interface clarity, response speed, ease of use
- **Translation Quality**: Accuracy, formatting, context preservation
- **Hardware Performance**: Tactile clarity, mechanical reliability, comfort
- **Educational Value**: Learning support, accessibility improvement, cost-effectiveness

## 7. Results Overview (Summary)

### Software Performance Achievements
- **Translation Accuracy**: 95.7% CCR, 92.8% BLEU, 95.0% similarity (15-16% above targets)
- **Processing Speed**: 847 chars/sec (69% above 500 chars/sec target)
- **Quality Range**: CCR 86.5-99.5% across 12 test cases from text-lib.txt

### Hardware Reliability Validation
- **Communication Latency**: 13.26ms average (97% improvement over 400ms target)
- **Success Rate**: 100% (360/360 successful servo actuations)
- **Durability**: 30/30 test cycles completed with zero failures
- **Power Efficiency**: 1.2A active, 0.3A standby (40% below 2A limit)

### Cost-Effectiveness Achievement
- **Hardware Cost**: RM157.10 vs RM10,000-50,000 commercial alternatives (98% reduction)
- **Educational Impact**: 318 systems deployable for cost of single commercial unit
- **Accessibility Enhancement**: Democratises professional-grade Braille technology

### User Satisfaction Validation
- **Overall Rating**: 10/10 maximum satisfaction score
- **System Components**: "Very Satisfied" across ease of use, interface clarity, response speed
- **Educational Value**: "Extremely Valuable" for accessibility enhancement
- **Learning Curve**: 5-15 minutes to achieve basic proficiency

## 8. Troubleshooting

### Common Hardware Issues

**Arduino Connection Problems**:
```bash
Issue: COM port not detected
Solution: Check USB cable, verify Arduino drivers, restart application
```

**Servo Movement Failures**:
```bash
Issue: Servos not responding
Solution: Verify 5V power supply, check wiring to pins 3,5,6,9,10,11
```

### Software Troubleshooting

**Ollama Connection Failures**:
```bash
Issue: LLM not responding
Solution: Verify Ollama service running, check model: ollama list
```

**Translation Accuracy Problems**:
```bash
Issue: Poor Braille output
Solution: Verify text-lib.txt exists, check UEB rules, restart application
```

### Performance Optimization
- Close unnecessary applications during LLM processing
- Ensure SSD storage for faster file access
- Maintain stable connection for Ollama
- Update Python environment regularly

## 9. Contribution Guidelines

### Development Best Practices
**Code Quality Standards**:
- Follow PEP 8 for Python code formatting
- Use meaningful variable names and comprehensive comments
- Implement error handling for all external interfaces
- Maintain modular architecture with clear separation of concerns

**Testing and Validation Requirements**:
- Run hardware tests using `test/hardware_test.py` before submissions
- Validate software accuracy against `test/text-lib.txt` reference
- Update `test/software_result.json` with new performance metrics
- Document user satisfaction feedback in structured format

**Documentation and Duplication Prevention**:
- **Mandatory Duplicate Check**: Scan all files before adding new content
- **Update Existing Sections**: Modify in-place rather than creating new files
- **Consistent Formatting**: Maintain Markdown standards throughout documentation
- **Academic Writing**: Follow University of Malaya MAI coursework requirements

### Version Control and Collaboration
**Git Workflow Standards**:
```bash
# Before making changes
git pull origin main
git checkout -b feature/improvement-name

# After implementation
git add -A
git commit -m "feat: descriptive change summary"
git push origin feature/improvement-name
```

**Pull Request Requirements**:
- Include test results from hardware and software validation
- Update README.md if new features are added
- Verify no duplicate content exists across documentation
- Ensure British English spelling and academic writing standards

### Hardware and Software Integration Guidelines
**Arduino Firmware Updates**:
- Test firmware changes with full 30-cycle waterfall pattern
- Maintain backward compatibility with existing serial protocol
- Document pin assignment changes in hardware specifications
- Validate power consumption remains within limits

**AI Model Enhancement**:
- Validate new models against existing accuracy benchmarks
- Ensure Ollama compatibility and local deployment capability
- Test translation quality using established reference standards
- Maintain Grade 2 Braille UEB compliance

## 10. Acknowledgements

### Academic and Research Support
**University of Malaya** - Master of Artificial Intelligence Programme provides the foundational academic framework and research environment enabling this accessibility-focused investigation. The Faculty of Computer Science and Information Technology offers essential resources and intellectual guidance throughout the development process.

**Supervisor Recognition** - Dr. Zati Hakim Binti Azizul Hasan delivers expert guidance, critical insights, and unwavering support throughout the entire research methodology. Her mentorship proves indispensable in navigating the complexities of integrating large language models with tactile display technology.

### Technology and Open Source Contributions
**AI and Language Model Technologies**:
- **Google DeepMind** - Gemma3 model provides the foundational LLM capabilities
- **Ollama Platform** - Local deployment framework ensures privacy-preserving AI processing
- **Liblouis Project** - Open-source Braille translation standards and reference implementation

**Hardware and Development Platforms**:
- **Arduino Community** - Open-source hardware platform and comprehensive ecosystem
- **PyQt6 and Python Foundation** - Cross-platform GUI framework and programming language
- **Open Source Contributors** - PySerial, pypdf, python-docx, and supporting libraries

### Community and Accessibility Inspiration
**Global Visually Impaired Communities** - Limited access to published materials in Braille underscores the significance and societal impact of this research, providing motivation for cost-effective accessibility solutions.

**Educational Institutions** - Low-resource settings and developing regions inspire the cost-effectiveness focus, ensuring widespread deployability and democratic access to Braille literacy tools.

### Research Validation and Testing
**User Community Participation** - Initial pilot testing participants provide valuable feedback for system improvement and user satisfaction assessment.

**Academic Validation Framework** - University of Malaya MAI programme standards ensure rigorous evaluation methodology and academic integrity throughout the research process.

---

**Repository Structure**:
```
AI-Braille-Translator/
├── app/                    # Core application modules
├── hardware_firmware/      # Arduino firmware for tactile display
├── knowledge_base/         # UEB Grade 2 rules and standards
├── test/                   # Testing framework and validation results
├── main.py                 # Application entry point
└── requirements.txt        # Python dependencies
```

**Last Updated**: September 2025 | **License**: Academic Research | **Version**: P2 Release

# LLM timeout handling
ollama_config = {
    "temperature": 0.1,    # Lower for consistency
    "timeout": 60,         # Increase for complex texts
    "max_tokens": 2048
}
```

### Performance Optimisation
- **Memory Management**: Clear translation cache periodically with `gc.collect()`
- **Hardware Timing**: Reduce servo update frequency for smoother operation
- **Debug Logging**: Enable comprehensive logging for systematic troubleshooting

## Contribution Guidelines

### Development Standards
- **Python**: Follow PEP 8 with comprehensive docstrings and type hints
- **Documentation**: Update README and inline comments for new features
- **Testing**: Write unit tests with >85% code coverage
- **Windows Compatibility**: Ensure all file operations work on Windows platform

### Code Review Process
1. **Functionality Verification**: All features tested with real hardware
2. **Performance Testing**: No regression in translation or hardware performance  
3. **Documentation Updates**: README and API documentation maintained
4. **Educational Standards**: Code suitable for academic review

### Submission Guidelines  
- **Branch Naming**: `feature/component-description`, `bugfix/issue-description`
- **Commit Messages**: Descriptive commits following conventional format
- **Pull Requests**: Detailed descriptions with testing evidence
- **Code Coverage**: Maintain >85% test coverage

### Future Development Roadmap
- **Phase 1 (2026)**: Multi-language support, enhanced contextual understanding
- **Phase 2**: Multi-cell hardware displays, educational platform integration
- **Phase 3**: Commercial deployment features, regulatory compliance

## Acknowledgements

### Academic Institution
**University of Malaya**, Faculty of Computer Science and Information Technology, providing essential research infrastructure and academic oversight for this Master of Artificial Intelligence programme.

### Research Supervision  
**Dr. Zati Hakim Binti Azizul Hasan**, Primary Supervisor, whose expert guidance and critical insights proved essential throughout the research methodology development and implementation phases.

### Technical Contributors
- **Google DeepMind**: Gemma3 language model enabling advanced contextual translation
- **Ollama Platform**: Local LLM deployment infrastructure for privacy-preserving AI applications  
- **Arduino Ecosystem**: Open-source hardware platform enabling cost-effective assistive technology
- **Liblouis Project**: Authoritative Braille translation standards for validation and compliance

### Research Impact
This research addresses the documented reality that 90% of printed material remains inaccessible to visually impaired individuals due to cost barriers. The 98% cost reduction achieved democratises professional-grade Braille technology for educational institutions and individual users globally.

---

**Project Repository**: AI-Braille-Translator  
**Student**: Muhammad Adeeb Azim Bin Mohd Nikman (24059750)  
**Programme**: Master of Artificial Intelligence (Coursework)  
**Institution**: University of Malaya  
**Research Period**: 2024-2025 Academic Session
