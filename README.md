# Agentic Web Scraping with LangGraph

A web scraping workflow that uses **LangGraph** for orchestration, **FireCrawl** for intelligent web scraping, and **LangChain** with OpenAI for quality control and content validation.

## Overview

This project implements an agentic scraping pipeline that:
1. **Scrapes URLs** using FireCrawl's intelligent crawling capabilities
2. **Validates content quality** using LLM-based scoring (0-10 scale)
3. **Filters content** based on minimum word count and quality scores
4. **Saves results** to JSONL format with metadata

The workflow is orchestrated using **LangGraph**, which provides a stateful, graph-based approach to managing the scraping pipeline.

## Features

- 🔍 **Intelligent Scraping**: Uses FireCrawl to crawl websites and extract content
- 🤖 **LLM Quality Control**: Validates and scores content quality using OpenAI
- 📊 **Structured Output**: Saves scraped content to JSONL with metadata
- 🔄 **Stateful Workflow**: LangGraph manages the entire pipeline state
- 📝 **Comprehensive Logging**: Detailed logs for workflow execution and LLM interactions

## Installation

### Prerequisites

- Python 3.11 or higher
- FireCrawl API key
- OpenAI API key

### Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd agentic_project
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Create a `.env` file** in the project root:
   ```env
   FIRECRAWL_API_KEY=your_firecrawl_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```

   > **Note**: Get your FireCrawl API key from [firecrawl.dev](https://firecrawl.dev)  
   > Get your OpenAI API key from [platform.openai.com](https://platform.openai.com)

## Project Structure

```
agentic_project/
├── run.py                 # Main entry point and LangGraph workflow
├── scrape_firecrawl.py    # FireCrawl scraping node
├── src/
│   ├── objects.py         # ScrapeState TypedDict definition
│   └── utils.py          # Utility functions (URL cleaning, etc.)
├── data/                  # Output directory for scraped JSONL files
├── logs/                  # Log files
│   ├── langgraph.log     # LangGraph workflow logs
│   └── scrape.log        # General scraping logs
├── requirements.txt       # Python dependencies
└── .env                  # Environment variables (not in git)
```

## Usage

### Basic Usage

1. **Edit the base URL** in `run.py` (line ~125):
   ```python
   base = "https://www.growth-memo.com"  # change if needed
   ```

2. **Configure scraping parameters** in the state initialization:
   ```python
   state: ScrapeState = {
       "base_url": base,
       "queue": [base],
       "max_posts": 3,        # Number of pages to scrape
       "min_words": 400,      # Minimum word count to save
       # ... other settings
   }
   ```

3. **Run the scraper**:
   ```bash
   python run.py
   ```

### Output

Scraped content is saved to `data/scraped_<timestamp>_<domain>.jsonl` with the following structure:

```json
{
  "url": "https://example.com/page",
  "base_url": "https://example.com",
  "base_url_hash": "abc12345",
  "url_hash": "def67890",
  "word_count": 1234,
  "text": "Full article text...",
  "content_score": 8,
  "metadata": {
    "title": "Page Title",
    "description": "Page description",
    "source": "https://example.com/page",
    ...
  }
}
```

## Workflow

The LangGraph workflow consists of two main nodes:

1. **`scrape_urls`** (FireCrawl):
   - Takes URLs from the queue
   - Uses FireCrawl to crawl and extract content
   - Stores Documents in state

2. **`validate_and_save`** (Quality Control):
   - Processes each Document
   - Filters by minimum word count
   - Validates content quality using LLM (0-10 score)
   - Saves valid content to JSONL

```
scrape_urls → validate_and_save → END
```

## Configuration

### Environment Variables (`.env`)

| Variable | Description | Required |
|----------|-------------|----------|
| `FIRECRAWL_API_KEY` | Your FireCrawl API key | Yes |
| `OPENAI_API_KEY` | Your OpenAI API key | Yes |

### Scraping Parameters

Edit these in `run.py`:

- `max_posts`: Maximum number of pages to scrape (default: 3)
- `min_words`: Minimum word count to save a document (default: 400)
- `base_url`: Starting URL for crawling

### LLM Configuration

The LLM model can be changed in `run.py` (line ~24):
```python
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
```

## Dependencies

- **firecrawl**: Web scraping and crawling
- **langchain[openai]**: LLM integration and document handling
- **langchain-community**: Community integrations (FireCrawlLoader)
- **langgraph**: Workflow orchestration
- **python-dotenv**: Environment variable management

## Logging

The project generates two log files:

- **`logs/langgraph.log`**: Detailed LangGraph workflow execution, including:
  - Node start/end events
  - LLM prompts and full responses
  - Routing decisions
  - State transitions

- **`logs/scrape.log`**: General scraping operations and errors

## Quality Control

Content is scored on a 0-10 scale:
- **8-10**: Real article content, substantial text, informative
- **5-7**: Some content but may be partial or mixed with navigation
- **0-4**: Navigation, ads, paywall, or very little content

Documents with scores below the threshold or word counts below `min_words` are filtered out.