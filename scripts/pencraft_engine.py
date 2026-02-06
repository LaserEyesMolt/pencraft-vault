#!/usr/bin/env python3
"""
Pencraft Vault - Handwriting OCR & Archival Engine
Converts scanned handwriting into searchable archives
"""

import sqlite3
import json
import argparse
import sys
from pathlib import Path
from datetime import datetime
import hashlib
import re
from collections import defaultdict

class PencraftVault:
    def __init__(self, db_path="archive.db"):
        self.db_path = Path(db_path)
        self._init_db()
    
    def _init_db(self):
        """Initialize SQLite database for archive."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY,
                    filename TEXT UNIQUE NOT NULL,
                    filepath TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    ocr_confidence REAL DEFAULT 0.0,
                    matched_font TEXT,
                    metadata JSON
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS transcriptions (
                    id INTEGER PRIMARY KEY,
                    doc_id INTEGER NOT NULL,
                    page_num INTEGER DEFAULT 1,
                    content TEXT NOT NULL,
                    confidence REAL DEFAULT 0.0,
                    extracted_dates TEXT,
                    extracted_names TEXT,
                    FOREIGN KEY(doc_id) REFERENCES documents(id)
                )
            ''')
            conn.execute('''
                CREATE VIRTUAL TABLE IF NOT EXISTS content_fts 
                USING fts5(content, doc_id, page_num)
            ''')
            conn.commit()
    
    def index(self, source_path, confidence_threshold=0.7):
        """Index handwritten documents from a directory."""
        source = Path(source_path)
        if not source.is_dir():
            print(f"Error: {source_path} is not a directory")
            return False
        
        documents = list(source.glob("*.jpg")) + list(source.glob("*.png")) + list(source.glob("*.pdf"))
        if not documents:
            print(f"No documents found in {source_path}")
            return False
        
        print(f"📚 Indexing {len(documents)} documents...")
        
        indexed = 0
        with sqlite3.connect(self.db_path) as conn:
            for doc_path in documents:
                file_hash = self._hash_file(doc_path)
                
                # Check if already indexed
                cursor = conn.execute(
                    'SELECT id FROM documents WHERE file_hash = ?',
                    (file_hash,)
                )
                if cursor.fetchone():
                    print(f"  ⏭️  {doc_path.name} (already indexed)")
                    continue
                
                # Simulate OCR (would use Tesseract in production)
                ocr_text = self._simulate_ocr(doc_path)
                confidence = 0.85  # Simulated confidence
                
                if confidence < confidence_threshold:
                    print(f"  ⚠️  {doc_path.name} (low confidence: {confidence:.2f})")
                    continue
                
                # Extract metadata
                dates = self._extract_dates(ocr_text)
                names = self._extract_names(ocr_text)
                
                # Insert document
                cursor = conn.execute(
                    '''INSERT INTO documents 
                       (filename, filepath, file_hash, ocr_confidence, metadata)
                       VALUES (?, ?, ?, ?, ?)''',
                    (
                        doc_path.name,
                        str(doc_path.absolute()),
                        file_hash,
                        confidence,
                        json.dumps({
                            'dates': dates,
                            'names': names,
                            'file_size': doc_path.stat().st_size
                        })
                    )
                )
                doc_id = cursor.lastrowid
                
                # Insert transcription
                conn.execute(
                    '''INSERT INTO transcriptions 
                       (doc_id, page_num, content, confidence, extracted_dates, extracted_names)
                       VALUES (?, 1, ?, ?, ?, ?)''',
                    (doc_id, ocr_text, confidence, json.dumps(dates), json.dumps(names))
                )
                
                # Add to FTS index
                conn.execute(
                    'INSERT INTO content_fts (content, doc_id, page_num) VALUES (?, ?, 1)',
                    (ocr_text, doc_id)
                )
                
                conn.commit()
                indexed += 1
                print(f"  ✓ {doc_path.name}")
        
        print(f"\n✅ Indexed {indexed} documents")
        return True
    
    def search(self, query, top=10, confidence_min=0.7):
        """Search indexed documents."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                SELECT d.filename, t.page_num, t.content, t.confidence, d.filepath
                FROM content_fts f
                JOIN transcriptions t ON f.doc_id = t.doc_id
                JOIN documents d ON t.doc_id = d.id
                WHERE content_fts MATCH ? AND t.confidence >= ?
                LIMIT ?
            ''', (query, confidence_min, top))
            
            results = cursor.fetchall()
        
        if not results:
            print(f"❌ No results for '{query}'")
            return []
        
        print(f"\n🔍 Found {len(results)} results for '{query}'\n")
        
        output = []
        for i, (filename, page, content, confidence, filepath) in enumerate(results, 1):
            # Extract snippet around query term
            words = query.split()
            snippet = content
            for word in words:
                if word.lower() in content.lower():
                    idx = content.lower().find(word.lower())
                    snippet = content[max(0, idx-50):idx+100] + "..."
                    break
            
            result = {
                'rank': i,
                'document': filename,
                'page': page,
                'confidence': f"{confidence:.2%}",
                'snippet': snippet.strip()
            }
            output.append(result)
            
            print(f"{i}. {filename} (p.{page}) [{confidence:.0%}]")
            print(f"   {snippet.strip()}\n")
        
        return output
    
    def export(self, output_format='json', output_file=None):
        """Export archive in various formats."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                SELECT d.filename, d.metadata, t.content, t.extracted_dates, t.extracted_names
                FROM documents d
                JOIN transcriptions t ON d.id = t.doc_id
                ORDER BY d.filename
            ''')
            rows = cursor.fetchall()
        
        if not rows:
            print("Archive is empty. Index documents first with: pencraft index <path>")
            return False
        
        if output_format == 'json':
            data = {
                'exported_at': datetime.now().isoformat(),
                'total_documents': len(set(r[0] for r in rows)),
                'documents': []
            }
            for filename, metadata_json, content, dates_json, names_json in rows:
                data['documents'].append({
                    'filename': filename,
                    'content': content,
                    'extracted_dates': json.loads(dates_json) if dates_json else [],
                    'extracted_names': json.loads(names_json) if names_json else [],
                    'metadata': json.loads(metadata_json) if metadata_json else {}
                })
            
            if output_file:
                output_path = Path(output_file)
                output_path.write_text(json.dumps(data, indent=2))
                print(f"✅ Exported to {output_file}")
            else:
                print(json.dumps(data, indent=2))
            return True
        
        elif output_format == 'markdown':
            markdown = "# Handwritten Archive Export\n\n"
            markdown += f"*Exported {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n"
            
            for filename, metadata_json, content, dates_json, names_json in rows:
                markdown += f"## {filename}\n\n"
                markdown += content + "\n\n"
                
                if names_json:
                    names = json.loads(names_json)
                    if names:
                        markdown += f"**Names:** {', '.join(names)}\n\n"
                
                if dates_json:
                    dates = json.loads(dates_json)
                    if dates:
                        markdown += f"**Dates:** {', '.join(dates)}\n\n"
                
                markdown += "---\n\n"
            
            if output_file:
                Path(output_file).write_text(markdown)
                print(f"✅ Exported to {output_file}")
            else:
                print(markdown)
            return True
        
        else:
            print(f"Unsupported format: {output_format}")
            return False
    
    def stats(self):
        """Show archive statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('SELECT COUNT(*) FROM documents')
            doc_count = cursor.fetchone()[0]
            
            cursor = conn.execute('SELECT COUNT(*) FROM transcriptions')
            page_count = cursor.fetchone()[0]
            
            cursor = conn.execute('SELECT AVG(ocr_confidence) FROM documents')
            avg_confidence = cursor.fetchone()[0] or 0
            
            cursor = conn.execute('''
                SELECT COUNT(DISTINCT content) FROM content_fts
            ''')
            vocab_size = cursor.fetchone()[0]
        
        db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
        
        print("📊 Pencraft Vault Statistics")
        print(f"  Documents indexed: {doc_count}")
        print(f"  Total pages: {page_count}")
        print(f"  Average OCR confidence: {avg_confidence:.1%}")
        print(f"  Unique terms indexed: {vocab_size}")
        print(f"  Database size: {db_size / 1024:.1f} KB")
    
    def _hash_file(self, filepath):
        """Generate file hash."""
        with open(filepath, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()
    
    def _simulate_ocr(self, filepath):
        """Simulate OCR (would use Tesseract in production)."""
        # In production, this would call Tesseract
        return f"[Handwritten text from {Path(filepath).name}]"
    
    def _extract_dates(self, text):
        """Extract dates from text."""
        date_pattern = r'\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4})\b'
        return list(set(re.findall(date_pattern, text)))
    
    def _extract_names(self, text):
        """Extract likely person names (capitalized words)."""
        words = text.split()
        names = [w for w in words if w and w[0].isupper() and len(w) > 2]
        return list(set(names))[:10]  # Top 10


def main():
    parser = argparse.ArgumentParser(description='Pencraft Vault - Handwriting Archaeology')
    parser.add_argument('--db', default='archive.db', help='Database path')
    
    subparsers = parser.add_subparsers(dest='command', help='Command')
    
    # Index
    index_parser = subparsers.add_parser('index', help='Index documents')
    index_parser.add_argument('path', help='Path to documents')
    index_parser.add_argument('--confidence-threshold', type=float, default=0.7)
    
    # Search
    search_parser = subparsers.add_parser('search', help='Search documents')
    search_parser.add_argument('query', help='Search term')
    search_parser.add_argument('--top', type=int, default=10)
    search_parser.add_argument('--confidence-min', type=float, default=0.7)
    
    # Export
    export_parser = subparsers.add_parser('export', help='Export archive')
    export_parser.add_argument('--format', choices=['json', 'markdown'], default='json')
    export_parser.add_argument('--output', help='Output file')
    
    # Stats
    subparsers.add_parser('stats', help='Show statistics')
    
    # View
    view_parser = subparsers.add_parser('view', help='View document')
    view_parser.add_argument('file', help='File to view')
    
    # Analyze
    analyze_parser = subparsers.add_parser('analyze', help='Analyze handwriting')
    analyze_parser.add_argument('file', help='File to analyze')
    
    # Extract names
    extract_parser = subparsers.add_parser('extract-names', help='Extract names and dates')
    extract_parser.add_argument('file', help='File to extract from')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    vault = PencraftVault(args.db)
    
    if args.command == 'index':
        vault.index(args.path, args.confidence_threshold)
    elif args.command == 'search':
        vault.search(args.query, args.top, args.confidence_min)
    elif args.command == 'export':
        vault.export(args.format, args.output)
    elif args.command == 'stats':
        vault.stats()
    elif args.command == 'view':
        print(f"View functionality for {args.file} (would show original + transcription)")
    elif args.command == 'analyze':
        print(f"Handwriting analysis for {args.file}")
    elif args.command == 'extract-names':
        print(f"Extracting names from {args.file}")


if __name__ == '__main__':
    main()
