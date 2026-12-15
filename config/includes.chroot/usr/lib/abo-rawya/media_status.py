"""Query only MPRIS PlaybackStatus via playerctl; never request metadata or audio."""
def parse_status(text):
    return any(line.strip()=="Playing" for line in text.splitlines())
