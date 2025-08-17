# Personal Research Assistant for Google Colab
# Install required packages first:
# !pip install requests beautifulsoup4 arxiv scholarly python-docx

import os
import requests
import json
import time
from datetime import datetime
import pandas as pd
from typing import List, Dict, Any
import re
from pathlib import Path

# For web scraping and API access
try:
    import arxiv
    from scholarly import scholarly
    from bs4 import BeautifulSoup
except ImportError:
    print("Installing required packages...")
    os.system("pip install arxiv scholarly beautifulsoup4")
    import arxiv
    from scholarly import scholarly
    from bs4 import BeautifulSoup

class PersonalResearchAssistant:
    def __init__(self, base_folder="research_notes"):
        """Initialize the research assistant with a base folder for organizing notes."""
        self.base_folder = base_folder
        self.create_folder_structure()
        self.papers_db = []
        
    def create_folder_structure(self):
        """Create organized folder structure for research notes."""
        folders = [
            f"{self.base_folder}/papers",
            f"{self.base_folder}/summaries", 
            f"{self.base_folder}/notes",
            f"{self.base_folder}/topics"
        ]
        
        for folder in folders:
            Path(folder).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created folder structure in {self.base_folder}/")
    
    def search_arxiv(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search ArXiv for papers related to the query."""
        print(f"🔍 Searching ArXiv for: {query}")
        
        try:
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.Relevance
            )
            
            papers = []
            for result in search.results():
                paper = {
                    'title': result.title,
                    'authors': [author.name for author in result.authors],
                    'abstract': result.summary,
                    'url': result.entry_id,
                    'pdf_url': result.pdf_url,
                    'published': result.published.strftime('%Y-%m-%d'),
                    'categories': result.categories,
                    'source': 'arxiv'
                }
                papers.append(paper)
                
            print(f"✅ Found {len(papers)} papers from ArXiv")
            return papers
            
        except Exception as e:
            print(f"❌ Error searching ArXiv: {e}")
            return []
    
    def search_semantic_scholar(self, query: str, limit: int = 10) -> List[Dict]:
        """Search Semantic Scholar for papers."""
        print(f"🔍 Searching Semantic Scholar for: {query}")
        
        try:
            url = "https://api.semanticscholar.org/graph/v1/paper/search"
            params = {
                'query': query,
                'limit': limit,
                'fields': 'title,authors,abstract,url,year,citationCount,venue'
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            papers = []
            for paper_data in data.get('data', []):
                paper = {
                    'title': paper_data.get('title', 'N/A'),
                    'authors': [author.get('name', 'Unknown') for author in paper_data.get('authors', [])],
                    'abstract': paper_data.get('abstract', 'No abstract available'),
                    'url': paper_data.get('url', ''),
                    'year': paper_data.get('year', 'Unknown'),
                    'citations': paper_data.get('citationCount', 0),
                    'venue': paper_data.get('venue', 'Unknown'),
                    'source': 'semantic_scholar'
                }
                papers.append(paper)
                
            print(f"✅ Found {len(papers)} papers from Semantic Scholar")
            return papers
            
        except Exception as e:
            print(f"❌ Error searching Semantic Scholar: {e}")
            return []
    
    def summarize_paper(self, paper: Dict) -> Dict:
        """Generate a summary of the paper's key findings."""
        # Simple keyword-based summary (you can integrate with OpenAI API for better summaries)
        abstract = paper.get('abstract', '')
        
        # Extract key concepts
        key_concepts = self.extract_key_concepts(abstract)
        
        # Generate summary
        summary = {
            'paper_id': self.generate_paper_id(paper),
            'title': paper['title'],
            'authors': paper['authors'][:3],  # First 3 authors
            'key_concepts': key_concepts,
            'abstract_summary': self.create_abstract_summary(abstract),
            'relevance_score': self.calculate_relevance_score(paper),
            'source': paper['source'],
            'date_processed': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return summary
    
    def extract_key_concepts(self, text: str) -> List[str]:
        """Extract key concepts from text using simple NLP."""
        # Simple keyword extraction (can be improved with NLTK or spaCy)
        important_words = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        
        # Filter for technical terms and concepts
        concepts = []
        for word in important_words:
            if len(word) > 3 and word not in ['The', 'This', 'These', 'However', 'Therefore']:
                concepts.append(word)
        
        return list(set(concepts))[:10]  # Top 10 unique concepts
    
    def create_abstract_summary(self, abstract: str) -> str:
        """Create a concise summary of the abstract."""
        sentences = abstract.split('.')
        if len(sentences) <= 2:
            return abstract
        
        # Take first and last sentences for summary
        return f"{sentences[0].strip()}. {sentences[-1].strip()}."
    
    def calculate_relevance_score(self, paper: Dict) -> float:
        """Calculate a relevance score for the paper."""
        score = 0.5  # Base score
        
        # Boost score for recent papers
        if 'year' in paper and isinstance(paper['year'], int):
            current_year = datetime.now().year
            if paper['year'] >= current_year - 2:
                score += 0.2
        
        # Boost score for high citations (Semantic Scholar)
        if 'citations' in paper and paper['citations'] > 10:
            score += 0.2
        
        # Boost score for arXiv papers (often cutting-edge)
        if paper['source'] == 'arxiv':
            score += 0.1
            
        return min(score, 1.0)
    
    def generate_paper_id(self, paper: Dict) -> str:
        """Generate a unique ID for the paper."""
        title_words = paper['title'].lower().split()[:3]
        return "_".join(title_words) + f"_{paper['source']}"
    
    def save_paper_summary(self, summary: Dict, topic: str):
        """Save paper summary to organized files."""
        # Save to topic-specific folder
        topic_folder = f"{self.base_folder}/topics/{topic}"
        Path(topic_folder).mkdir(parents=True, exist_ok=True)
        
        # Save individual summary
        filename = f"{topic_folder}/{summary['paper_id']}.json"
        with open(filename, 'w') as f:
            json.dump(summary, f, indent=2)
        
        # Add to master database
        self.papers_db.append(summary)
        
        # Save updated database
        db_file = f"{self.base_folder}/papers_database.json"
        with open(db_file, 'w') as f:
            json.dump(self.papers_db, f, indent=2)
    
    def research_topic(self, topic: str, max_papers: int = 20):
        """Complete research workflow for a topic."""
        print(f"\n🚀 Starting research on: {topic}")
        print("=" * 50)
        
        # Search multiple sources
        arxiv_papers = self.search_arxiv(topic, max_results=max_papers//2)
        semantic_papers = self.search_semantic_scholar(topic, limit=max_papers//2)
        
        all_papers = arxiv_papers + semantic_papers
        
        if not all_papers:
            print("❌ No papers found for this topic.")
            return
        
        # Process and summarize papers
        print(f"\n📝 Processing {len(all_papers)} papers...")
        summaries = []
        
        for i, paper in enumerate(all_papers, 1):
            print(f"Processing paper {i}/{len(all_papers)}: {paper['title'][:60]}...")
            summary = self.summarize_paper(paper)
            summaries.append(summary)
            self.save_paper_summary(summary, topic)
            time.sleep(0.1)  # Small delay to be respectful to APIs
        
        # Generate topic overview
        self.generate_topic_overview(topic, summaries)
        
        print(f"\n✅ Research complete! Found {len(summaries)} papers on '{topic}'")
        print(f"📁 Files saved in: {self.base_folder}/topics/{topic}/")
    
    def generate_topic_overview(self, topic: str, summaries: List[Dict]):
        """Generate an overview document for the topic."""
        overview = {
            'topic': topic,
            'date_researched': datetime.now().strftime('%Y-%m-%d'),
            'total_papers': len(summaries),
            'sources': list(set([s['source'] for s in summaries])),
            'top_papers': sorted(summaries, key=lambda x: x['relevance_score'], reverse=True)[:5],
            'key_concepts': self.get_topic_concepts(summaries),
            'summary_stats': self.get_summary_stats(summaries)
        }
        
        # Save overview
        overview_file = f"{self.base_folder}/topics/{topic}/overview.json"
        with open(overview_file, 'w') as f:
            json.dump(overview, f, indent=2)
        
        # Create readable markdown summary
        self.create_markdown_summary(topic, overview)
    
    def get_topic_concepts(self, summaries: List[Dict]) -> List[str]:
        """Extract most common concepts across all papers."""
        all_concepts = []
        for summary in summaries:
            all_concepts.extend(summary['key_concepts'])
        
        # Count frequency
        concept_counts = {}
        for concept in all_concepts:
            concept_counts[concept] = concept_counts.get(concept, 0) + 1
        
        # Return top concepts
        return sorted(concept_counts.keys(), key=lambda x: concept_counts[x], reverse=True)[:15]
    
    def get_summary_stats(self, summaries: List[Dict]) -> Dict:
        """Calculate summary statistics."""
        return {
            'avg_relevance_score': sum([s['relevance_score'] for s in summaries]) / len(summaries),
            'source_breakdown': {source: len([s for s in summaries if s['source'] == source]) 
                               for source in set([s['source'] for s in summaries])}
        }
    
    def create_markdown_summary(self, topic: str, overview: Dict):
        """Create a readable markdown summary."""
        md_content = f"""# Research Summary: {topic}

**Date:** {overview['date_researched']}  
**Papers Found:** {overview['total_papers']}  
**Sources:** {', '.join(overview['sources'])}

## Key Concepts
{', '.join(overview['key_concepts'])}

## Top Papers by Relevance

"""
        
        for i, paper in enumerate(overview['top_papers'], 1):
            md_content += f"""### {i}. {paper['title']}
**Authors:** {', '.join(paper['authors'])}  
**Relevance Score:** {paper['relevance_score']:.2f}  
**Key Concepts:** {', '.join(paper['key_concepts'][:5])}

{paper['abstract_summary']}

---

"""
        
        # Save markdown file
        md_file = f"{self.base_folder}/topics/{topic}/summary.md"
        with open(md_file, 'w') as f:
            f.write(md_content)
    
    def list_research_topics(self):
        """List all researched topics."""
        topics_dir = f"{self.base_folder}/topics"
        if os.path.exists(topics_dir):
            topics = [d for d in os.listdir(topics_dir) if os.path.isdir(os.path.join(topics_dir, d))]
            return topics
        return []
    
    def get_topic_summary(self, topic: str):
        """Get summary for a specific topic."""
        overview_file = f"{self.base_folder}/topics/{topic}/overview.json"
        if os.path.exists(overview_file):
            with open(overview_file, 'r') as f:
                return json.load(f)
        return None

# Example usage and demo
def demo_research_assistant():
    """Demonstrate the research assistant functionality."""
    
    # Initialize the assistant
    assistant = PersonalResearchAssistant()
    
    # Example research topics
    research_topics = [
        "machine learning transformers",
        "quantum computing algorithms",
        "natural language processing BERT"
    ]
    
    print("🎯 Personal Research Assistant Demo")
    print("=" * 40)
    
    # Research a topic
    topic = "machine learning transformers"
    assistant.research_topic(topic, max_papers=10)
    
    # Show what topics we have
    topics = assistant.list_research_topics()
    print(f"\n📚 Available research topics: {topics}")
    
    # Get summary for a topic
    if topics:
        summary = assistant.get_topic_summary(topics[0])
        if summary:
            print(f"\n📊 Summary for '{topics[0]}':")
            print(f"   Papers: {summary['total_papers']}")
            print(f"   Top concepts: {summary['key_concepts'][:5]}")

# Run the demo
if __name__ == "__main__":
    demo_research_assistant()
    
    # Interactive usage example:
    # assistant = PersonalResearchAssistant()
    # assistant.research_topic("your research topic here", max_papers=15)