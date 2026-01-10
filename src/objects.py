from typing import TypedDict, List, Set, Dict, Any
from langchain_core.documents import Document


class ScrapeState(TypedDict):
    base_url: str  # website url
    queue: List[str] # urls to be scraped
    seen: Set[str] # urls that have been scraped
    urls_path: str # path to save the URLs JSON file
    out_path: str # path to save the scraped data
    max_posts: int # maximum number of posts to scrape
    min_words: int # minimum number of words in a post
    errors: List[Dict[str, Any]] # list of errors
    done: bool # whether the scraping is done
    scraped_documents: List[Document]  # Documents from FireCrawl