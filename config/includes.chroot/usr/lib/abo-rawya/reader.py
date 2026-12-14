from pathlib import Path
MAX_BYTES=1024*1024
SUPPORTED={".txt",".md",".csv",".log",".json"}
def read_document(path):
    file=Path(path)
    if file.suffix.lower() not in SUPPORTED: raise ValueError("Unsupported file type")
    if not file.is_file(): raise ValueError("Choose a regular file")
    with file.open("rb") as stream: data=stream.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES: raise ValueError("File exceeds 1 MiB preview limit")
    if b"\x00" in data: raise ValueError("Binary document is not supported")
    return data.decode("utf-8-sig",errors="replace")
def preview(text,limit=700):
    return text[:limit]+("…" if len(text)>limit else "")
