"""
Agentic RAG Web Interface
Enhanced Flask app with agentic capabilities, memory management, and planning
"""

from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from agentic_query_handler import AgenticRAGQueryHandler
from enterprise_populate_database import EnterpriseDatabasePopulator
from tool_agent import ToolAgent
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
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['UPLOAD_FOLDER'] = Config.DATA_PATH

# Initialize agentic handlers
query_handler = AgenticRAGQueryHandler(enable_memory=True)
db_populator = EnterpriseDatabasePopulator()
tool_agent = ToolAgent()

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


# Global JSON error handler to avoid HTML error pages being returned
@app.errorhandler(Exception)
def handle_exception_json(error):
    """Return JSON for any uncaught exceptions to prevent HTML responses."""
    try:
        logger.exception("Unhandled exception: %s", error)
    except Exception:
        pass
    response = {
        'status': 'error',
        'error': str(error),
        'type': type(error).__name__
    }
    return jsonify(response), 500

@app.route('/')
def index():
    """Serve main page"""
    return render_template('index.html')

@app.route('/api/query', methods=['POST'])
def query():
    """Handle agentic document query with memory and planning"""
    try:
        data = request.json
        question = data.get('question', '')
        user_id = data.get('user_id', 'web_user')
        use_memory = data.get('use_memory', True)
        verbose = data.get('verbose', False)
        
        if not question:
            return jsonify({'error': 'Question is required'}), 400
        
        logger.info(f"Agentic query received: {question[:100]}... (use_memory={use_memory})")
        
        # Execute agentic query with planning and memory
        result = query_handler.query_with_planning(
            query_text=question,
            user_id=user_id,
            use_memory=use_memory,
            verbose=verbose
        )
        
        # Add agentic metadata
        result['mode'] = 'agentic'
        result['features'] = {
            'planning_enabled': True,
            'memory_enabled': use_memory,
            'tool_orchestration': len(result.get('plan_used', {}).get('tools', [])) > 0
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Query error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e), 'status': 'error'}), 500

@app.route('/api/query-insights', methods=['GET'])
def query_insights():
    """Get insights from conversation memory and reasoning"""
    try:
        insights = query_handler.get_conversation_insights()
        
        return jsonify({
            'status': 'success',
            'insights': insights,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Insights error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/memory-stats', methods=['GET'])
def memory_stats():
    """Get memory and context statistics"""
    try:
        if not query_handler.enable_memory:
            return jsonify({
                'status': 'disabled',
                'message': 'Memory system is not enabled'
            })
        
        memory_summary = query_handler.memory.get_conversation_summary()
        context_summary = query_handler.context_manager.get_active_context_summary()
        
        return jsonify({
            'status': 'success',
            'memory': memory_summary,
            'context': context_summary,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Memory stats error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/tool-stats', methods=['GET'])
def tool_stats():
    """Get tool agent statistics"""
    try:
        stats = tool_agent.get_tool_stats()
        
        return jsonify({
            'status': 'success',
            'tool_stats': stats,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Tool stats error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/clear-memory', methods=['POST'])
def clear_memory():
    """Clear conversation memory"""
    try:
        if not query_handler.enable_memory:
            return jsonify({'status': 'disabled', 'message': 'Memory not enabled'}), 400
        
        query_handler.memory.clear()
        query_handler.context_manager.clear_context()
        
        return jsonify({
            'status': 'success',
            'message': 'Memory and context cleared',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Clear memory error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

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
    """Get system status with agentic features"""
    try:
        chroma_path = Path(Config.CHROMA_PATH)
        data_path = Path(Config.DATA_PATH)
        
        db_exists = chroma_path.exists()
        pdf_count = len(list(data_path.glob('*.pdf'))) if data_path.exists() else 0
        
        status = {
            'status': 'operational',
            'environment': Config.ENVIRONMENT,
            'timestamp': datetime.now().isoformat(),
            'agentic_features': {
                'memory_enabled': query_handler.enable_memory,
                'planning_enabled': True,
                'tool_orchestration': True,
                'context_management': True
            },
            'config': Config.get_config_summary(),
            'database': {
                'initialized': db_exists,
                'path': str(chroma_path.absolute()),
                'pdf_files_available': pdf_count
            }
        }
        
        if query_handler.enable_memory:
            status['memory_stats'] = query_handler.memory.get_conversation_summary()
        
        return jsonify(status)
        
    except Exception as e:
        logger.error(f"Status error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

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

@app.route('/api/clear-logs', methods=['POST'])
def clear_logs():
    """Clear audit logs"""
    try:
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
        
        df = pd.DataFrame(logs)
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
        
        export_data = []
        for i, result in enumerate(results):
            export_data.append({
                'Result #': i + 1,
                'Query Type': result.get('plan_used', {}).get('query_type', 'N/A'),
                'Tools Used': ', '.join(result.get('plan_used', {}).get('tools', [])),
                'Confidence': result.get('confidence', 0),
                'Documents Retrieved': result.get('documents_retrieved', 0),
                'Content': result.get('response', '')[:500]
            })
        
        df = pd.DataFrame(export_data)
        output = io.BytesIO()
        df.to_excel(output, index=False, sheet_name='Results')
        output.seek(0)
        
        filename = f"agentic_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return send_file(output, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                       as_attachment=True, download_name=filename)
        
    except Exception as e:
        logger.error(f"Export error: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    logger.info("Starting Agentic RAG Web Server")
    logger.info("Features enabled: Memory, Planning, Tool Orchestration, Context Management")
    # Run without debugger for production-like behavior
    app.run(debug=False, host='0.0.0.0', port=5000)
