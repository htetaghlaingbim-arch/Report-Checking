#!/usr/bin/env python3
"""
EIET Report Checking System
Intelligent PDF Report Analysis for Construction Projects

This system analyzes EIET construction reports against 8 required sections:
1. Information
2. Organization Chart
3. Construction Program
4. Inspection and Testing Plan
5. Occupational Health, Safety & Environmental (OHSE)
6. Daily/Weekly Inspection Record
7. Site Progress Photo
8. Project Review
"""

import os
import sys
import re
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple, Optional

try:
    import PyPDF2
    import fitz  # PyMuPDF
    from PIL import Image
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize, sent_tokenize
    from nltk.stem import PorterStemmer
except ImportError as e:
    print(f"Missing required packages. Please install: {e}")
    print("Run: pip install PyPDF2 PyMuPDF Pillow numpy scikit-learn nltk")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

import hashlib
import pickle

class EIETReportChecker:
    """
    Main class for EIET Report Analysis
    """
    
    def __init__(self):
        self.required_sections = {
            "Information": {
                "keywords": ["project name", "project location", "type of project", "rn no", "building", "storey", "designer", "architectural", "structural", "electrical", "acmv", "watsan", "counterpart", "contractor", "client", "address", "commercial", "residential"],
                "weight": 12.5,
                "required_elements": [
                    "Project Name",
                    "Project Location with full address", 
                    "Type of Project (Commercial/Residential/Mixed Use)",
                    "RN Number (Registration Number)",
                    "On Progress Building details",
                    "Number of Storeys",
                    "Project Plan View",
                    "Designer details (Architectural, Structural, Geotechnical, Electrical, ACMV, WATSAN)",
                    "National Counterpart information (for foreign designs)"
                ],
                "description": "Complete project identification including name, location, type, registration number, building details, designer information, and national counterpart details as per HPBC requirements"
            },
            "Organization Chart": {
                "keywords": ["organization chart", "project organization", "hierarchy", "project director", "project manager", "site engineer", "supervisor", "foreman", "safety officer", "quality control", "construction", "geotechnical", "architectural", "electrical", "mechanical", "watsan", "plumbing"],
                "weight": 12.5,
                "required_elements": [
                    "Project Director",
                    "Project Manager", 
                    "Site Engineers by discipline",
                    "Construction team structure",
                    "Geotechnical team",
                    "Architectural team",
                    "Electrical team",
                    "Water Supply & Sanitation team",
                    "Plumbing team",
                    "Mechanical team",
                    "Clear reporting relationships",
                    "Contact information for key personnel"
                ],
                "description": "Detailed project organizational structure showing all disciplines (Construction, Geotechnical, Architectural, Electrical, WATSAN, Plumbing, Mechanical) with clear hierarchy and personnel assignments"
            },
            "Construction Program": {
                "keywords": ["construction program", "s-curve", "progress", "remaining work", "concrete casting plan", "timeline", "schedule", "percentage", "completion", "activities", "implementation date", "preparation phase", "material procurement", "pouring", "vibration", "temperature monitoring", "mixing", "delivery", "curing"],
                "weight": 12.5,
                "required_elements": [
                    "Program S-curve with percentage of progress",
                    "Comparison of planned vs actual work",
                    "Project timescales and scope",
                    "Development phases and duration",
                    "Remaining work activities with implementation dates",
                    "Percentage of completing and remaining work",
                    "Concrete Casting Plan including preparation phase",
                    "Site preparation and material procurement",
                    "Concrete pouring timeline and sequence",
                    "Vibration and temperature monitoring procedures",
                    "Mixing and delivery methods",
                    "Curing and hardening processes",
                    "Safety and quality control measures"
                ],
                "description": "Comprehensive construction program with S-curve analysis, remaining work schedule, and detailed concrete casting plan including all phases from preparation to final inspection"
            },
            "Inspection and Testing Plan": {
                "keywords": ["inspection", "testing plan", "form a", "form b", "hpbc inspection guideline", "checklist", "construction materials", "certificates", "rebar delivery", "mill certificates", "concrete test", "cube test", "cylinder test", "slump test", "monitoring table", "tensile test", "bending test", "coupler test", "welding test", "batch"],
                "weight": 12.5,
                "required_elements": [
                    "Form A & B as per HPBC Inspection Guidelines",
                    "Inspection checklists for all activities",
                    "Construction materials certificates",
                    "Rebar delivery records with time, date, and photos",
                    "Mill certificates for materials",
                    "Concrete test records (Cube/Cylinder tests)",
                    "Slump test results",
                    "Concrete monitoring table",
                    "Rebar test records (batch by batch monitoring)",
                    "Tensile and bending test results",
                    "Coupler test with photo records",
                    "Electro Slag Pressure Welding test with photos",
                    "Quality control procedures",
                    "Testing schedules and frequencies"
                ],
                "description": "Detailed inspection and testing plan following HPBC guidelines with Forms A & B, material certificates, concrete and rebar testing records, and comprehensive quality control procedures"
            },
            "Occupational Health, Safety & Environmental (OHSE)": {
                "keywords": ["occupational health", "safety", "environmental", "ohse", "hazard", "risk assessment", "safety procedures", "ppe", "personal protective equipment", "safety training", "emergency procedures", "incident reporting", "safety inspection", "environmental protection", "waste management", "noise control"],
                "weight": 12.5,
                "required_elements": [
                    "Occupational health and safety policy",
                    "Risk assessment and hazard identification",
                    "Safety procedures and protocols",
                    "Personal Protective Equipment (PPE) requirements",
                    "Safety training records and schedules",
                    "Emergency response procedures",
                    "Incident reporting and investigation procedures",
                    "Regular safety inspections and audits",
                    "Environmental protection measures",
                    "Waste management procedures",
                    "Noise and dust control measures",
                    "Safety committee structure and meetings",
                    "Compliance with local safety regulations"
                ],
                "description": "Comprehensive OHSE program covering occupational health, safety procedures, environmental protection, risk assessments, PPE requirements, and regulatory compliance"
            },
            "Daily/Weekly Inspection Record": {
                "keywords": ["daily inspection", "weekly inspection", "inspection record", "daily log", "weekly log", "findings", "observations", "corrective action", "non-conformance", "quality issues", "safety violations", "progress monitoring", "weather conditions", "manpower", "equipment status", "material delivery"],
                "weight": 12.5,
                "required_elements": [
                    "Daily inspection logs with date and inspector name",
                    "Weekly inspection summaries",
                    "Detailed findings and observations",
                    "Non-conformance reports",
                    "Corrective actions taken and planned",
                    "Quality control checkpoints",
                    "Safety observations and violations",
                    "Progress monitoring against schedule",
                    "Weather conditions affecting work",
                    "Manpower and equipment status",
                    "Material delivery and storage conditions",
                    "Follow-up actions and closure verification",
                    "Inspector signatures and qualifications"
                ],
                "description": "Systematic daily and weekly inspection records documenting findings, corrective actions, quality control, safety observations, and progress monitoring with proper documentation and follow-up"
            },
            "Site Progress Photo": {
                "keywords": ["site progress photo", "progress photos", "construction photos", "work documentation", "visual record", "before and after", "milestone photos", "quality documentation", "safety documentation", "equipment photos", "material photos", "site conditions"],
                "weight": 12.5,
                "required_elements": [
                    "Regular progress photographs showing construction advancement",
                    "Before and after photos of major activities",
                    "Milestone achievement documentation",
                    "Quality control photographic evidence",
                    "Safety compliance visual documentation",
                    "Equipment and machinery photos",
                    "Material storage and handling photos",
                    "Site conditions and environmental aspects",
                    "Date and time stamps on all photos",
                    "Clear photo descriptions and locations",
                    "Organized photo cataloging system",
                    "High-quality images suitable for reporting"
                ],
                "description": "Comprehensive visual documentation of construction progress, quality control, safety compliance, and site conditions through systematic photography with proper cataloging and descriptions"
            },
            "Project Review": {
                "keywords": ["project review", "performance evaluation", "lessons learned", "recommendations", "project assessment", "achievements", "challenges", "improvements", "compliance review", "quality performance", "schedule performance", "cost performance", "safety performance", "future actions"],
                "weight": 12.5,
                "required_elements": [
                    "Overall project performance evaluation",
                    "Schedule performance analysis",
                    "Quality performance assessment",
                    "Safety performance review",
                    "Cost performance evaluation",
                    "Key achievements and milestones",
                    "Challenges faced and solutions implemented",
                    "Lessons learned and best practices",
                    "Compliance with regulations and standards",
                    "Recommendations for improvement",
                    "Future actions and planning",
                    "Stakeholder feedback and satisfaction",
                    "Risk management effectiveness"
                ],
                "description": "Comprehensive project review covering performance evaluation across all aspects (schedule, quality, safety, cost), lessons learned, achievements, challenges, and recommendations for future improvements"
            }
        }
        
        # Initialize NLTK components
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            self.stop_words = set(stopwords.words('english'))
            self.stemmer = PorterStemmer()
        except:
            logger.warning("NLTK data not available, using basic text processing")
            self.stop_words = set()
            self.stemmer = None
            
        self.reference_docs = {}
        self.load_reference_documents()
    
    def load_reference_documents(self):
        """
        Load and process reference documents for content validation
        """
        reference_files = [
            "2.EIET Manual 2024 (for E-Book).pdf",
            "3.Inspection Guideline (For E-Book).pdf", 
            "13.Work Place Safety and Health Guidelines (for E-Book) (1).pdf"
        ]
        
        base_path = Path("c:/Users/Htet Aung Hlaing/Downloads/EIET Report Checking System")
        
        for ref_file in reference_files:
            ref_path = base_path / ref_file
            if ref_path.exists():
                try:
                    text = self.extract_text_from_pdf(str(ref_path))
                    self.reference_docs[ref_file] = text
                    logger.info(f"Loaded reference document: {ref_file}")
                except Exception as e:
                    logger.error(f"Failed to load reference document {ref_file}: {e}")
            else:
                logger.warning(f"Reference document not found: {ref_file}")
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text from PDF using multiple methods for better accuracy
        """
        text = ""
        
        try:
            # Method 1: PyMuPDF (better for complex layouts)
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text += page.get_text()
            doc.close()
            
            if text.strip():
                return text
        except Exception as e:
            logger.warning(f"PyMuPDF extraction failed: {e}")
        
        try:
            # Method 2: PyPDF2 (fallback)
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text()
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {e}")
        
        return text
    
    def extract_images_from_pdf(self, pdf_path: str) -> List[Dict]:
        """
        Extract images from PDF for photo analysis
        """
        images = []
        
        try:
            doc = fitz.open(pdf_path)
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                image_list = page.get_images()
                
                for img_index, img in enumerate(image_list):
                    try:
                        xref = img[0]
                        pix = fitz.Pixmap(doc, xref)
                        
                        if pix.n - pix.alpha < 4:  # GRAY or RGB
                            img_data = pix.tobytes("png")
                            images.append({
                                "page": page_num + 1,
                                "index": img_index,
                                "size": len(img_data),
                                "width": pix.width,
                                "height": pix.height
                            })
                        pix = None
                    except Exception as e:
                        logger.warning(f"Failed to extract image {img_index} from page {page_num + 1}: {e}")
            
            doc.close()
        except Exception as e:
            logger.error(f"Failed to extract images: {e}")
        
        return images
    
    def preprocess_text(self, text: str) -> str:
        """
        Clean and preprocess text for analysis
        """
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def calculate_section_score(self, section_text: str, section_name: str) -> Dict:
        """
        Calculate intelligent score for a section based on content quality and required elements
        """
        keywords = self.required_sections[section_name]["keywords"]
        required_elements = self.required_sections[section_name].get("required_elements", [])
        description = self.required_sections[section_name]["description"]
        
        # Preprocess text
        clean_text = self.preprocess_text(section_text)
        
        # Keyword matching score
        keyword_score = 0
        found_keywords = []
        
        for keyword in keywords:
            if keyword in clean_text:
                keyword_score += 1
                found_keywords.append(keyword)
        
        keyword_percentage = (keyword_score / len(keywords)) * 100
        
        # Required elements checking score
        elements_score = 0
        found_elements = []
        missing_elements = []
        
        if required_elements:
            for element in required_elements:
                element_keywords = self.preprocess_text(element).split()
                element_found = any(keyword in clean_text for keyword in element_keywords)
                if element_found:
                    elements_score += 1
                    found_elements.append(element)
                else:
                    missing_elements.append(element)
            
            elements_percentage = (elements_score / len(required_elements)) * 100
        else:
            elements_percentage = 100  # No specific elements required
        
        # Content length score (reasonable content length)
        length_score = min(len(clean_text.split()) / 50, 1) * 100
        
        # Semantic similarity with reference documents
        semantic_score = self.calculate_semantic_similarity(clean_text, section_name)
        
        # Combined score with required elements having higher weight
        if required_elements:
            final_score = (keyword_percentage * 0.25 + elements_percentage * 0.4 + length_score * 0.2 + semantic_score * 0.15)
        else:
            final_score = (keyword_percentage * 0.4 + length_score * 0.3 + semantic_score * 0.3)
        
        return {
            "score": min(final_score, 100),
            "keyword_score": keyword_percentage,
            "elements_score": elements_percentage,
            "length_score": length_score,
            "semantic_score": semantic_score,
            "found_keywords": found_keywords,
            "missing_keywords": [k for k in keywords if k not in found_keywords],
            "found_elements": found_elements,
            "missing_elements": missing_elements,
            "word_count": len(clean_text.split()),
            "total_required_elements": len(required_elements)
        }
    
    def calculate_semantic_similarity(self, text: str, section_name: str) -> float:
        """Optimized semantic similarity with cached vectorizer"""
        if not self.reference_docs:
            return 50.0
        
        try:
            with self._vectorizer_lock:
                if self._vectorizer is None:
                    # Initialize vectorizer once with reference docs
                    ref_text = " ".join(self.reference_docs.values())
                    self._vectorizer = TfidfVectorizer(max_features=500, stop_words='english')
                    self._vectorizer.fit([ref_text])
            
            # Transform only the input text
            text_vector = self._vectorizer.transform([text])
            ref_vector = self._vectorizer.transform([" ".join(self.reference_docs.values())])
            
            similarity = cosine_similarity(text_vector, ref_vector)[0][0]
            return similarity * 100
        except Exception as e:
            logger.warning(f"Semantic similarity calculation failed: {e}")
            return 50.0
    
    def find_section_in_text(self, text: str, section_name: str) -> Tuple[bool, str, int, int]:
        """
        Intelligently find section in text using multiple strategies
        """
        clean_text = self.preprocess_text(text)
        keywords = self.required_sections[section_name]["keywords"]
        
        # Strategy 1: Direct section name match
        section_patterns = [
            section_name.lower(),
            section_name.lower().replace(" ", ""),
            section_name.lower().replace(" ", "_"),
            section_name.lower().replace(" ", "-")
        ]
        
        for pattern in section_patterns:
            match = re.search(rf'\b{re.escape(pattern)}\b', clean_text)
            if match:
                start_pos = match.start()
                # Extract content after the section header (next 1000 characters)
                end_pos = min(start_pos + 1000, len(clean_text))
                section_content = clean_text[start_pos:end_pos]
                return True, section_content, start_pos, end_pos
        
        # Strategy 2: Keyword density analysis
        sentences = sent_tokenize(text)
        best_section = ""
        best_score = 0
        best_start = 0
        best_end = 0
        
        for i, sentence in enumerate(sentences):
            # Analyze a window of sentences
            window_size = min(5, len(sentences) - i)
            window_text = " ".join(sentences[i:i + window_size])
            clean_window = self.preprocess_text(window_text)
            
            # Count keyword matches
            keyword_count = sum(1 for keyword in keywords if keyword in clean_window)
            
            if keyword_count > best_score:
                best_score = keyword_count
                best_section = window_text
                best_start = i
                best_end = i + window_size
        
        # If we found keywords, consider it a match
        if best_score >= 2:  # At least 2 keywords found
            return True, best_section, best_start, best_end
        
        return False, "", 0, 0
    
    def analyze_report(self, pdf_path: str) -> Dict:
        """
        Main analysis function for EIET reports
        """
        logger.info(f"Starting analysis of: {pdf_path}")
        
        # Extract text and images
        full_text = self.extract_text_from_pdf(pdf_path)
        images = self.extract_images_from_pdf(pdf_path)
        
        if not full_text.strip():
            logger.error("No text could be extracted from the PDF - this appears to be an image-based or drawing PDF")
            return self.create_error_report(pdf_path, "No text extracted - PDF appears to contain only images/drawings. Please upload a text-based EIET report PDF.")
        
        # Analyze each required section
        section_results = {}
        total_score = 0
        
        for section_name in self.required_sections.keys():
            found, content, start_pos, end_pos = self.find_section_in_text(full_text, section_name)
            
            if found and content.strip():
                score_data = self.calculate_section_score(content, section_name)
                section_results[section_name] = {
                    "found": True,
                    "content_preview": content[:200] + "..." if len(content) > 200 else content,
                    "score": score_data["score"],
                    "details": score_data,
                    "position": {"start": start_pos, "end": end_pos}
                }
                total_score += score_data["score"] * (self.required_sections[section_name]["weight"] / 100)
            else:
                section_results[section_name] = {
                    "found": False,
                    "content_preview": "",
                    "score": 0,
                    "details": {"missing_keywords": self.required_sections[section_name]["keywords"]},
                    "position": {"start": -1, "end": -1}
                }
        
        # Create comprehensive report
        analysis_result = {
            "file_path": pdf_path,
            "analysis_date": datetime.now().isoformat(),
            "overall_score": round(total_score, 1),
            "total_images": len(images),
            "total_text_length": len(full_text),
            "sections_found": sum(1 for result in section_results.values() if result["found"]),
            "sections_missing": sum(1 for result in section_results.values() if not result["found"]),
            "section_analysis": section_results,
            "image_analysis": {
                "total_count": len(images),
                "pages_with_images": len(set(img["page"] for img in images)),
                "average_image_size": sum(img["size"] for img in images) / len(images) if images else 0
            },
            "recommendations": self.generate_recommendations(section_results)
        }
        
        return analysis_result
    
    def generate_recommendations(self, section_results: Dict) -> List[str]:
        """
        Generate intelligent recommendations based on analysis
        """
        recommendations = []
        
        missing_sections = [name for name, result in section_results.items() if not result["found"]]
        low_score_sections = [name for name, result in section_results.items() 
                            if result["found"] and result["score"] < 60]
        
        if missing_sections:
            recommendations.append(f"Add missing sections: {', '.join(missing_sections)}")
        
        if low_score_sections:
            recommendations.append(f"Improve content quality for: {', '.join(low_score_sections)}")
        
        for section_name, result in section_results.items():
            if result["found"] and "details" in result:
                missing_keywords = result["details"].get("missing_keywords", [])
                if missing_keywords:
                    recommendations.append(f"Add keywords to {section_name}: {', '.join(missing_keywords[:3])}")
        
        if not recommendations:
            recommendations.append("Report meets basic requirements. Consider adding more detailed content.")
        
        return recommendations
    
    def create_error_report(self, pdf_path: str, error_message: str) -> Dict:
        """
        Create error report when analysis fails
        """
        return {
            "file_path": pdf_path,
            "analysis_date": datetime.now().isoformat(),
            "error": error_message,
            "overall_score": 0,
            "sections_found": 0,
            "sections_missing": 8,
            "recommendations": ["Fix PDF file issues and retry analysis"]
        }
    
    def save_analysis_report(self, analysis_result: Dict, output_path: str = None) -> str:
        """
        Save detailed analysis report to file
        """
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"analysis_report_{timestamp}.txt"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("\n")
            f.write("╔═════════════════════════════════════════════════════════════════════════════╝\n")
            f.write("║                          EIET REPORT ANALYSIS                            ║\n")
            f.write("╚══════════════════════════════════════════════════════════════════════════════╝\n")
            f.write("\n")
            
            f.write(f"Report File: {analysis_result['file_path']}\n")
            f.write(f"Analysis Date: {analysis_result['analysis_date']}\n")
            f.write(f"Overall Score: {analysis_result['overall_score']}/100\n")
            f.write(f"Images Found: {analysis_result['total_images']}\n")
            f.write(f"Sections Found: {analysis_result['sections_found']}/8\n")
            f.write("\n")
            
            f.write("="*80 + "\n")
            f.write("EXECUTIVE SUMMARY\n")
            f.write("="*80 + "\n")
            
            missing_sections = [name for name, result in analysis_result['section_analysis'].items() 
                              if not result['found']]
            
            f.write(f"Analysis complete. Found {analysis_result['sections_found']}/8 required sections. ")
            f.write(f"Overall score: {analysis_result['overall_score']}/100. ")
            f.write(f"Images analyzed: {analysis_result['total_images']}. ")
            
            if missing_sections:
                f.write(f"Missing sections: {', '.join(missing_sections)}. ")
            
            f.write("\n\n")
            
            f.write("="*80 + "\n")
            f.write("DETAILED SECTION ANALYSIS\n")
            f.write("="*80 + "\n")
            f.write("\n")
            
            for section_name, result in analysis_result['section_analysis'].items():
                status_icon = "✓" if result['found'] else "✗"
                f.write(f"┌─ {section_name} {status_icon}\n")
                f.write(f"├─ Status: {'Found' if result['found'] else 'Missing'}\n")
                f.write(f"├─ Score: {result['score']}/100\n")
                
                if result['found']:
                    f.write(f"├─ Content Preview: {result['content_preview']}\n")
                    if 'details' in result:
                        details = result['details']
                        f.write(f"├─ Keywords Found: {len(details.get('found_keywords', []))}\n")
                        f.write(f"├─ Word Count: {details.get('word_count', 0)}\n")
                        
                        if details.get('missing_keywords'):
                            f.write(f"├─ Missing Keywords: {', '.join(details['missing_keywords'][:5])}\n")
                else:
                    f.write(f"├─ Issues: Section not found in report\n")
                    f.write(f"├─ Required Keywords: {', '.join(self.required_sections[section_name]['keywords'][:5])}\n")
                
                f.write(f"└─ Description: {self.required_sections[section_name]['description']}\n")
                f.write("\n")
            
            f.write("="*80 + "\n")
            f.write("RECOMMENDATIONS\n")
            f.write("="*80 + "\n")
            
            for i, recommendation in enumerate(analysis_result['recommendations'], 1):
                f.write(f"{i}. {recommendation}\n")
            
            f.write("\n")
            f.write("="*80 + "\n")
            f.write("ANALYSIS COMPLETE\n")
            f.write("="*80 + "\n")
            f.write("For questions or support, please refer to the EIET Manual 2024.\n")
            f.write("\n")
        
        logger.info(f"Analysis report saved to: {output_path}")
        return output_path

def main():
    """
    Main function for command line usage
    """
    if len(sys.argv) != 2:
        print("Usage: python eiet_report_checker.py <pdf_file_path>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    
    if not os.path.exists(pdf_path):
        print(f"Error: File not found - {pdf_path}")
        sys.exit(1)
    
    # Initialize checker
    checker = EIETReportChecker()
    
    # Analyze report
    print(f"Analyzing EIET report: {pdf_path}")
    result = checker.analyze_report(pdf_path)
    
    # Save report
    report_path = checker.save_analysis_report(result)
    
    # Print summary
    print(f"\nAnalysis Complete!")
    print(f"Overall Score: {result['overall_score']}/100")
    print(f"Sections Found: {result['sections_found']}/8")
    print(f"Images Found: {result['total_images']}")
    print(f"Detailed report saved to: {report_path}")

if __name__ == "__main__":
    main()