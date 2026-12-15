"""Discover public evaluation links; never submit registration forms."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from urllib.request import urlopen

PAGE = "https://www.microsoft.com/en-us/evalcenter/download-windows-11-enterprise"

def official(url):
    p = urlsplit(url)
    return p.scheme == "https" and bool(p.hostname) and (p.hostname == "microsoft.com" or p.hostname.endswith(".microsoft.com")) and not p.username and not p.password

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href", "")
            url = urljoin(PAGE, href)
            if official(url):
                self.links.append(url)

def discover(html):
    parser = Links()
    parser.feed(html)
    return sorted(set(parser.links))

if __name__ == "__main__":
    with urlopen(PAGE, timeout=60) as response:
        if not official(response.geturl()):
            raise ValueError("Unexpected source")
        links = discover(response.read().decode("utf-8", errors="replace"))
    for link in links:
        if "fwlink" in link.lower() or ".iso" in link.lower() or "hash" in link.lower():
            print(link)
