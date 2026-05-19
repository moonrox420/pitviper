from flask import Blueprint, request, jsonify
from pathlib import Path
import sys
import os

# Add the PitViper path so we can import it
pitviper_path = "C:\Users\droxa\pitviper"  # CHANGE THIS
if pitviper_path not in sys.path:
    sys.path.append(pitviper_path)

from pitviper.data.search import ProjectSearch
from pitviper.data.indexer import SymbolIndexer
from pitviper.data.ai import LocalAIProvider
from pitviper.data.filesystem import FileRepository

pitviper_bp = Blueprint('pitviper', __name__)

# Initialize components (we'll make this configurable)
PROJECT_ROOT = Path("/path/to/your/project")  # CHANGE THIS
search_engine = ProjectSearch(PROJECT_ROOT)
symbol_indexer = SymbolIndexer(PROJECT_ROOT)
ai_provider = LocalAIProvider()

@pitviper_bp.route('/search', methods= )
def search_code():
    """Search across your codebase"""
    data = request.get_json()
    query = data.get('query')
    use_regex = data.get('regex', False)
    
    if not query:
        return jsonify({'error': 'Query is required'}), 400
        
    results = []
    for result in search_engine.search_text(query, use_regex=use_regex):
        results.append({
            'file': str(result.file),
            'line': result.line,
            'text': result.text,
            'context': result.context
        })
    
    return jsonify({'results': results[:50]})

@pitviper_bp.route('/symbols', methods= )
def search_symbols():
    """Search for classes, functions, etc."""
    query = request.args.get('q')
    if not query:
        return jsonify({'error': 'Query parameter "q" is required'}), 400
    
    results = symbol_indexer.search_symbols(query, symbol_indexer)
    return jsonify({'results': results})

@pitviper_bp.route('/explain', methods= )
def explain_code():
    """Use local AI to explain code"""
    data = request.get_json()
    code = data.get('code')
    
    if not code:
        return jsonify({'error': 'Code is required'}), 400
    
    explanation = ai_provider.explain_code(code)
    return jsonify({'explanation': explanation})

@pitviper_bp.route('/status', methods= )
def status():
    """Check if PitViper tools are ready"""
    return jsonify({
        'status': 'ready',
        'project_root': str(PROJECT_ROOT),
        'ai_available': ai_provider.is_available(),
        'indexed_files': len(symbol_indexer.indexed_files)
    })