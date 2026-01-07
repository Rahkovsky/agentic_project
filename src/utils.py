from urllib.parse import urlparse

def _clean_site_name(url: str) -> str:
    """Extract and clean domain name for use in filenames."""
    domain = urlparse(url).netloc.lower()
    if domain.startswith('www.'):
        domain = domain[4:]
    return domain.replace('.', '_').replace('-', '_')