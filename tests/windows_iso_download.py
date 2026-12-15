"""Follow only official HTTPS redirects and stream media to temporary storage."""
import sys
from urllib.request import HTTPRedirectHandler, build_opener
from windows_iso_discovery import official

class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not official(newurl):
            raise ValueError("Non-Microsoft redirect rejected")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def download(url, destination):
    if not official(url):
        raise ValueError("Non-Microsoft source rejected")
    with build_opener(OfficialRedirect()).open(url, timeout=120) as response:
        if not official(response.geturl()):
            raise ValueError("Non-Microsoft final URL")
        if "text/html" in response.headers.get("Content-Type", "").lower():
            raise ValueError("Expected ISO, received HTML")
        print("Official media host:", response.geturl().split("/")[2], flush=True)
        with open(destination, "wb") as out:
            total = 0
            while chunk := response.read(1024*1024):
                total += len(chunk)
                if total > 12*1024**3:
                    raise ValueError("Media exceeds size limit")
                out.write(chunk)
        print("Downloaded bytes:", total, flush=True)

if __name__ == "__main__":
    download(sys.argv[1], sys.argv[2])
