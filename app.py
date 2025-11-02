#!/usr/bin/env python3
"""
EIET Report Checking System - Web Interface
Flask web application for EIET report analysis
"""

import os
import json
from datetime import datetime
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, jsonify, send_file, flash, redirect, url_for

from eiet_report_checker import EIETReportChecker

app = Flask(__name__)
app.secret_key = 'eiet_report_checker_2024_secret_key'
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024 * 1024  # 1GB max file size

# Configuration
UPLOAD_FOLDER = 'uploads'
REPORTS_FOLDER = 'reports'
ALLOWED_EXTENSIONS = {'pdf'}

# Create directories if they don't exist
for folder in [UPLOAD_FOLDER, REPORTS_FOLDER]:
    os.makedirs(folder, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Main page with upload form"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and analysis"""
    if 'file' not in request.files:
        flash('No file selected')
        return redirect(request.url)
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected')
        return redirect(request.url)
    
    # Validate filename contains "Monthly report" (more flexible)
    if 'monthly report' not in file.filename.lower():
        flash('PDF filename must contain "Monthly report" to proceed with analysis.')
        return redirect(url_for('index'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        try:
            # Initialize standard checker
            checker = EIETReportChecker()
            
            # Analyze
            result = checker.analyze_report(filepath)
            
            # Save analysis report
            report_filename = f"analysis_standard_{timestamp}.txt"
            report_path = os.path.join(REPORTS_FOLDER, report_filename)
            checker.save_analysis_report(result, report_path)
            
            # Add analysis mode to result
            result['analysis_mode'] = 'standard'
            
            # Clean up uploaded file
            os.remove(filepath)
            
            return render_template('results.html', 
                                 result=result, 
                                 report_file=report_filename)
        
        except Exception as e:
            flash(f'Error analyzing file: {str(e)}')
            if os.path.exists(filepath):
                os.remove(filepath)
            return redirect(url_for('index'))
    
    else:
        flash('Invalid file type. Please upload a PDF file.')
        return redirect(url_for('index'))

@app.route('/api/analyze', methods=['POST'])
def api_analyze():
    """API endpoint for programmatic analysis"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Validate filename contains "Monthly report"
    if 'monthly report' not in file.filename.lower():
        return jsonify({'error': 'PDF filename must contain "Monthly report" to proceed with analysis.'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Only PDF files are allowed.'}), 400
    
    try:
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        # Initialize standard checker
        checker = EIETReportChecker()
        
        # Analyze
        result = checker.analyze_report(filepath)
        
        # Save detailed report
        report_filename = f"analysis_report_standard_{timestamp}.txt"
        report_path = os.path.join(REPORTS_FOLDER, report_filename)
        checker.save_analysis_report(result, report_path)
        
        # Add report filename and analysis mode to result
        result['report_filename'] = report_filename
        result['analysis_mode'] = 'standard'
        
        # Clean up
        os.remove(filepath)
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download_report/<filename>')
def download_report(filename):
    """Download analysis report"""
    try:
        report_path = os.path.join(REPORTS_FOLDER, filename)
        if os.path.exists(report_path):
            return send_file(report_path, as_attachment=True)
        else:
            flash('Report file not found')
            return redirect(url_for('index'))
    except Exception as e:
        flash(f'Error downloading report: {str(e)}')
        return redirect(url_for('index'))



@app.route('/about')
def about():
    """About page with system information"""
    return render_template('about.html')

@app.errorhandler(413)
def too_large(e):
    # Check if it's an API request
    if request.path.startswith('/api/'):
        return jsonify({
            'success': False,
            'error': 'File too large. Maximum size is 1GB.'
        }), 413
    else:
        flash('File too large. Maximum size is 1GB.')
        return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)