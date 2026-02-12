"""
RAG Enterprise System - Web Interface
Modern web UI for document analysis and querying
"""

from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from enterprise_query_handler import EnterpriseRAGQueryHandler
from enterprise_populate_database import EnterpriseDatabasePopulator
from config import Config
import json
from pathlib import Path
from datetime import datetime
import logging
import csv
import io
import shutil
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size for batch uploads
app.config['UPLOAD_FOLDER'] = Config.DATA_PATH

# Initialize handlers
query_handler = EnterpriseRAGQueryHandler()
db_populator = EnterpriseDatabasePopulator()

# Handle 413 Request Entity Too Large errors
@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file size limit exceeded"""
    logger.error(f"413 Request Entity Too Large: {error}")
    max_size_mb = app.config['MAX_CONTENT_LENGTH'] / (1024 * 1024)
    return jsonify({
        'error': f'File(s) too large. Maximum size is {max_size_mb:.0f}MB total. Please upload smaller files or fewer files at once.',
        'max_size_mb': max_size_mb
    }), 413

@app.route('/')
def index():
    """Serve main page"""
    return render_template('index.html')

@app.route('/api/query', methods=['POST'])
def query():
    """Handle document query"""
    try:
        data = request.json
        question = data.get('question', '')
        user_id = data.get('user_id', 'web_user')
        department = data.get('department', 'General')
        
        if not question:
            return jsonify({'error': 'Question is required'}), 400
        
        logger.info(f"Query received: {question[:100]}...")
        
        result = query_handler.query_with_audit(
            query_text=question,
            user_id=user_id,
            department=department
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Query error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e), 'status': 'error'}), 500

@app.route('/api/populate', methods=['POST'])
def populate():
    """Populate database from documents"""
    try:
        reset = request.json.get('reset', False)
        logger.info(f"Populate request: reset={reset}")
        
        stats = db_populator.populate(reset=reset)
        
        return jsonify({
            'status': 'success',
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Populate error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e), 'status': 'error'}), 500

@app.route('/api/audit-logs', methods=['GET'])
def get_audit_logs():
    """Get audit logs"""
    try:
        logs = []
        audit_dir = Path(Config.AUDIT_LOG_PATH)
        
        if audit_dir.exists():
            for log_file in sorted(audit_dir.glob('*.jsonl'), reverse=True):
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            logs.append(json.loads(line))
                        except:
                            pass
        
        # Return last 50 entries
        return jsonify({
            'logs': logs[-50:],
            'total': len(logs)
        })
        
    except Exception as e:
        logger.error(f"Audit log error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/documents', methods=['GET'])
def get_documents():
    """Get list of documents"""
    try:
        data_dir = Path(Config.DATA_PATH)
        documents = []
        
        if data_dir.exists():
            for pdf_file in data_dir.glob('*.pdf'):
                documents.append({
                    'name': pdf_file.name,
                    'size': f"{pdf_file.stat().st_size / 1024 / 1024:.2f} MB",
                    'modified': datetime.fromtimestamp(pdf_file.stat().st_mtime).isoformat()
                })
        
        return jsonify({
            'documents': sorted(documents, key=lambda x: x['name']),
            'count': len(documents)
        })
        
    except Exception as e:
        logger.error(f"Documents error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/system-status', methods=['GET'])
def get_system_status():
    """Get system status"""
    try:
        # Check database status
        chroma_path = Path(Config.CHROMA_PATH)
        data_path = Path(Config.DATA_PATH)
        
        db_exists = chroma_path.exists()
        pdf_count = len(list(data_path.glob('*.pdf'))) if data_path.exists() else 0
        
        return jsonify({
            'status': 'operational',
            'environment': Config.ENVIRONMENT,
            'timestamp': datetime.now().isoformat(),
            'config': Config.get_config_summary(),
            'database': {
                'initialized': db_exists,
                'path': str(chroma_path.absolute()),
                'pdf_files_available': pdf_count
            }
        })
        
    except Exception as e:
        logger.error(f"Status error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/clear-logs', methods=['POST'])
def clear_logs():
    """Clear audit logs"""
    try:
        import shutil
        audit_dir = Path(Config.AUDIT_LOG_PATH)
        
        if audit_dir.exists():
            shutil.rmtree(audit_dir)
            audit_dir.mkdir()
        
        return jsonify({'status': 'success', 'message': 'Logs cleared'})
        
    except Exception as e:
        logger.error(f"Clear logs error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-audit-logs', methods=['POST'])
def export_audit_logs():
    """Export audit logs to Excel"""
    try:
        logs = []
        audit_dir = Path(Config.AUDIT_LOG_PATH)
        
        if audit_dir.exists():
            for log_file in sorted(audit_dir.glob('*.jsonl')):
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            logs.append(json.loads(line))
                        except:
                            pass
        
        if not logs:
            return jsonify({'error': 'No logs to export'}), 400
        
        # Prepare DataFrame
        df = pd.DataFrame(logs)
        df = df[['timestamp', 'query_id', 'user_id', 'department', 'query_text', 'status']].copy()
        
        output = io.BytesIO()
        df.to_excel(output, index=False, sheet_name='Audit Logs')
        output.seek(0)
        
        filename = f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                       as_attachment=True, download_name=filename)
        
    except Exception as e:
        logger.error(f"Export error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-results', methods=['POST'])
def export_results():
    """Export query results to Excel"""
    try:
        results = request.json.get('results', [])
        
        if not results:
            return jsonify({'error': 'No results to export'}), 400
        
        # Prepare data for export
        export_data = []
        for i, result in enumerate(results):
            export_data.append({
                'Result #': i + 1,
                'Document': result.get('source', 'Unknown'),
                'Confidence': result.get('confidence', 0),
                'Content': result.get('content', '')[:500]  # First 500 chars
            })
        
        df = pd.DataFrame(export_data)
        output = io.BytesIO()
        df.to_excel(output, index=False, sheet_name='Results')
        output.seek(0)
        
        filename = f"query_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                       as_attachment=True, download_name=filename)
        
    except Exception as e:
        logger.error(f"Export results error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """Get analytics data for charts"""
    try:
        logs = []
        audit_dir = Path(Config.AUDIT_LOG_PATH)
        
        if audit_dir.exists():
            for log_file in sorted(audit_dir.glob('*.jsonl')):
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            logs.append(json.loads(line))
                        except:
                            pass
        
        # Aggregate data by department
        dept_stats = {}
        status_counts = {'success': 0, 'error': 0}
        
        for log in logs:
            dept = log.get('department', 'Unknown')
            status = log.get('status', 'unknown')
            
            if dept not in dept_stats:
                dept_stats[dept] = 0
            dept_stats[dept] += 1
            
            if status in status_counts:
                status_counts[status] += 1
        
        # Query count by department chart
        departments = list(dept_stats.keys())
        query_counts = list(dept_stats.values())
        
        return jsonify({
            'department_queries': {
                'labels': departments,
                'data': query_counts
            },
            'status_distribution': {
                'labels': list(status_counts.keys()),
                'data': list(status_counts.values())
            },
            'total_queries': len(logs),
            'departments': len(dept_stats)
        })
        
    except Exception as e:
        logger.error(f"Analytics error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload-files', methods=['POST'])
def upload_files():
    """Upload PDF files to data folder"""
    try:
        if 'files' not in request.files or len(request.files.getlist('files')) == 0:
            return jsonify({'error': 'No files provided'}), 400

        data_path = Path(Config.DATA_PATH)
        data_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Data path: {data_path.absolute()}")

        uploaded_count = 0
        uploaded_files = []
        errors = []
        total_size = 0
        max_file_size_mb = 100  # Per-file limit

        files_list = request.files.getlist('files')
        logger.info(f"Processing {len(files_list)} files")
        
        for file in request.files.getlist('files'):
            if not file or not file.filename:
                continue
                
            filename = secure_filename(file.filename)
            
            # Validate file type
            if not filename.endswith('.pdf'):
                errors.append(f"{file.filename} is not a PDF file")
                continue
            
            # Check file size before saving
            file.seek(0, 2)  # Seek to end
            file_size = file.tell()
            file.seek(0)  # Reset to beginning
            
            if file_size == 0:
                errors.append(f"{filename} is empty")
                continue
            
            if file_size > max_file_size_mb * 1024 * 1024:
                size_mb = file_size / (1024 * 1024)
                errors.append(f"{filename} is {size_mb:.1f}MB (max {max_file_size_mb}MB per file)")
                continue
            
            total_size += file_size
            file_path = data_path / filename
            
            # Save the file
            try:
                
                # Save the file
                file.save(str(file_path))
                
                # Verify file was saved
                if file_path.exists():
                    file_size_mb = file_path.stat().st_size / (1024 * 1024)
                    uploaded_files.append({
                        'name': filename,
                        'size': f"{file_size_mb:.2f} MB"
                    })
                    uploaded_count += 1
                    logger.info(f"✓ Uploaded and verified: {filename} ({file_size_mb:.2f} MB)")
                else:
                    errors.append(f"File {filename} saved but not found during verification")
                    logger.error(f"File verification failed: {file_path}")
            except Exception as save_error:
                errors.append(f"Failed to save {filename}: {str(save_error)}")
                logger.error(f"Error saving file {filename}: {str(save_error)}")
        
        if uploaded_count == 0:
            error_msg = errors[0] if errors else 'No PDF files uploaded'
            logger.warning(f"No files uploaded. Errors: {errors}")
            return jsonify({'error': error_msg, 'details': errors}), 400
        
        total_size_mb = total_size / (1024 * 1024)
        logger.info(f"Total uploaded: {uploaded_count} files ({total_size_mb:.2f} MB)")
        return jsonify({
            'status': 'success',
            'uploaded_count': uploaded_count,
                        'total_size_mb': round(total_size_mb, 2),
            'uploaded_files': uploaded_files,
            'errors': errors if errors else None
        })
        
    except Exception as e:
        logger.error(f"Upload error: {str(e)}", exc_info=True)
        return jsonify({'error': f"Upload failed: {str(e)}"}), 500

@app.route('/api/refresh-documents', methods=['POST'])
def refresh_documents():
    """Refresh and verify documents in data folder"""
    try:
        data_path = Path(Config.DATA_PATH)
        documents = []
        
        if data_path.exists():
            for pdf_file in sorted(data_path.glob('*.pdf')):
                documents.append({
                    'name': pdf_file.name,
                    'size': f"{pdf_file.stat().st_size / 1024 / 1024:.2f} MB",
                    'modified': datetime.fromtimestamp(pdf_file.stat().st_mtime).isoformat()
                })
        
        logger.info(f"Refreshed documents: Found {len(documents)} PDFs")
        return jsonify({
            'documents': documents,
            'count': len(documents),
            'data_path': str(data_path.absolute())
        })
        
    except Exception as e:
        logger.error(f"Refresh documents error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/reset-all', methods=['POST'])
def reset_all():
    """Reset database and clear data folder"""
    try:
        logger.info("Starting full system reset")
        
        # Clear ChromaDB
        chroma_path = Path(Config.CHROMA_PATH)
        if chroma_path.exists():
            shutil.rmtree(chroma_path)
            logger.info("Cleared ChromaDB")
        
        # Clear data folder
        data_path = Path(Config.DATA_PATH)
        if data_path.exists():
            for file in data_path.glob('*.pdf'):
                file.unlink()
            logger.info("Cleared data folder")
        
        # Clear audit logs
        audit_path = Path(Config.AUDIT_LOG_PATH)
        if audit_path.exists():
            shutil.rmtree(audit_path)
            audit_path.mkdir(exist_ok=True)
            logger.info("Cleared audit logs")
        
        logger.info("Full system reset complete")
        return jsonify({
            'status': 'success',
            'message': 'System reset complete'
        })
        
    except Exception as e:
        logger.error(f"Reset error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    logger.info("Starting RAG Enterprise Web Interface...")
    app.run(debug=True, host='0.0.0.0', port=5000)
